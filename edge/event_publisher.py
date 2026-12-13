"""MQTT publisher for confirmed defect events only."""
from __future__ import annotations

import json
import os
import time
from collections import deque
from typing import Any

try: import paho.mqtt.client as mqtt
except ImportError: mqtt = None

def encode_defect_event(event: dict[str, Any], max_bytes: int = 1_000_000) -> str:
    """Validate event-only publishing and bounded payload size before transport."""
    if event.get("defect_class") in (None, "normal"):
        raise ValueError("Normal frames must never be published")
    payload = json.dumps(event, separators=(",", ":"))
    if len(payload.encode("utf-8")) > max_bytes:
        raise ValueError(f"Defect event exceeds the {max_bytes}-byte payload limit")
    return payload

class RateLimiter:
    """Small rolling-window guard for the trusted edge publisher."""
    def __init__(self, max_per_second: int = 50) -> None:
        self.max_per_second = max_per_second; self.recent: deque[float] = deque()

    def allow(self, now: float | None = None) -> bool:
        now = time.monotonic() if now is None else now
        while self.recent and self.recent[0] <= now - 1: self.recent.popleft()
        if len(self.recent) >= self.max_per_second: return False
        self.recent.append(now); return True

class DefectPublisher:
    def __init__(self) -> None:
        if mqtt is None: raise RuntimeError("Install paho-mqtt to use the MQTT edge service")
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="edgevision-edge")
        self.client.username_pw_set(os.environ["MQTT_EDGE_USERNAME"], os.environ["MQTT_EDGE_PASSWORD"])
        self.host = os.getenv("MQTT_HOST", "localhost"); self.port = int(os.getenv("MQTT_PORT", "1883"))
        self.rate_limiter = RateLimiter()
        self.client.connect(self.host, self.port, keepalive=30); self.client.loop_start()
        if not self.client.is_connected():
            deadline = time.monotonic() + 10
            while not self.client.is_connected() and time.monotonic() < deadline: time.sleep(.1)
        if not self.client.is_connected(): raise ConnectionError("Could not connect to the local MQTT broker")

    def publish_defect(self, event: dict[str, Any]) -> int:
        """Publish a single confirmed defect with its compressed thumbnail."""
        payload = encode_defect_event(event)
        if not self.rate_limiter.allow(): raise RuntimeError("Local publisher rate limit exceeded (50 events/s)")
        info = self.client.publish("factory/defects", payload, qos=1)
        info.wait_for_publish(timeout=5)
        if not info.is_published(): raise RuntimeError("MQTT broker did not acknowledge defect event")
        return int(info.rc)

    def publish_summary(self, summary: dict[str, Any]) -> int:
        """Publish a one-minute camera summary; raw frames are never sent."""
        payload = json.dumps(summary, separators=(",", ":"))
        info = self.client.publish("factory/summary", payload, qos=1)
        info.wait_for_publish(timeout=5)
        if not info.is_published(): raise RuntimeError("MQTT broker did not acknowledge camera summary")
        return int(info.rc)

    def close(self) -> None:
        self.client.loop_stop(); self.client.disconnect()

