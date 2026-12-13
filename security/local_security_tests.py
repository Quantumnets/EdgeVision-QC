"""Defensive checks for an explicitly authorized loopback MQTT lab only."""
from __future__ import annotations

import argparse
import ipaddress
import os
import socket
import threading
import time
from pathlib import Path

from edge.event_publisher import RateLimiter, encode_defect_event

def is_local_target(host: str) -> bool:
    """Allow only localhost names and loopback IPs; reject private LANs too."""
    if host.lower() == "localhost": return True
    try: return ipaddress.ip_address(host).is_loopback
    except ValueError: return False

def require_local_target(host: str) -> None:
    if not is_local_target(host):
        raise ValueError("Refusing security test: target must be localhost, 127.0.0.1, or ::1")

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", required=True, help="Must be localhost/loopback")
    parser.add_argument("--port", type=int, default=1883)
    args = parser.parse_args(); require_local_target(args.host)
    try: import paho.mqtt.client as mqtt
    except ImportError as exc: raise SystemExit("Install requirements.txt first (paho-mqtt missing)") from exc
    socket.create_connection((args.host, args.port), timeout=2).close()
    result: dict[str, object] = {}
    invalid_done = threading.Event()
    invalid = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="security-invalid-credentials")
    invalid.username_pw_set("edgevision-invalid-user", "intentionally-wrong")
    def invalid_connect(client, userdata, flags, reason_code, properties):
        result["invalid_credentials_rejected"] = int(reason_code) != 0; invalid_done.set()
    invalid.on_connect = invalid_connect
    invalid.connect(args.host, args.port, keepalive=10); invalid.loop_start()
    if not invalid_done.wait(4): raise RuntimeError("No MQTT auth response; check the local broker")
    invalid.loop_stop(); invalid.disconnect()

    api_user = os.environ["MQTT_API_USERNAME"]; api_pass = os.environ["MQTT_API_PASSWORD"]
    viewer_user = os.environ["MQTT_VIEWER_USERNAME"]; viewer_pass = os.environ["MQTT_VIEWER_PASSWORD"]
    received = threading.Event(); api_connected = threading.Event()
    reader = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="security-readback")
    reader.username_pw_set(api_user, api_pass)
    reader.on_connect = lambda c, u, f, rc, p: (c.subscribe("factory/defects", qos=1), api_connected.set()) if int(rc) == 0 else None
    reader.on_message = lambda c, u, m: received.set()
    reader.connect(args.host, args.port, keepalive=10); reader.loop_start()
    if not api_connected.wait(4): raise RuntimeError("API reader credentials were not accepted")
    publish_result: dict[str, object] = {}; publish_done = threading.Event()
    viewer = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="security-readonly-publish")
    viewer.username_pw_set(viewer_user, viewer_pass)
    def viewer_connected(c, u, f, rc, p):
        if int(rc) == 0:
            info = c.publish("factory/defects", '{"event_id":"security-test","defect_class":"scratch"}', qos=1)
            publish_result["queued"] = info.rc
    def viewer_published(c, u, mid, reason_code, properties):
        publish_result["reason_code"] = int(reason_code); publish_done.set()
    viewer.on_connect = viewer_connected; viewer.on_publish = viewer_published
    viewer.connect(args.host, args.port, keepalive=10); viewer.loop_start()
    publish_done.wait(3); time.sleep(.5)
    result["unauthorized_publish_blocked"] = (not received.is_set()) and (publish_result.get("reason_code", 135) != 0)
    viewer.loop_stop(); viewer.disconnect(); reader.loop_stop(); reader.disconnect()

    limiter = RateLimiter(50); accepted = sum(limiter.allow(10.0) for _ in range(51))
    result["rate_limit_blocks_51st_event"] = accepted == 50
    try:
        encode_defect_event({"defect_class": "scratch", "thumbnail_b64": "A" * 1_000_001})
        result["oversize_payload_rejected"] = False
    except ValueError:
        result["oversize_payload_rejected"] = True
    for name, passed in result.items(): print(f"{name}: {'PASS' if passed else 'FAIL'}")
    if not all(bool(v) for v in result.values()): raise SystemExit(1)
    print(f"Completed local-only checks against {args.host}:{args.port}; no non-loopback target was contacted.")

if __name__ == "__main__": main()

