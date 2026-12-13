"""Background subscriber that persists defect-only MQTT events and thumbnails."""
from __future__ import annotations

import base64
import binascii
import json
import logging
import os
import threading
from datetime import datetime, timezone
from pathlib import Path

try: import paho.mqtt.client as mqtt
except ImportError: mqtt = None
from sqlalchemy import select

from api.database import SessionLocal
from api.models import DefectIn, DefectRecord, SummaryIn, SummaryRecord

class DefectConsumer:
    def __init__(self) -> None:
        if mqtt is None: raise RuntimeError("Install paho-mqtt to use the MQTT consumer")
        self.connected = threading.Event()
        self.client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="edgevision-api")
        self.client.username_pw_set(os.environ["MQTT_API_USERNAME"], os.environ["MQTT_API_PASSWORD"])
        self.client.on_connect = self._on_connect; self.client.on_disconnect = self._on_disconnect; self.client.on_message = self._on_message
        self.host = os.getenv("MQTT_HOST", "localhost"); self.port = int(os.getenv("MQTT_PORT", "1883"))

    def start(self) -> None:
        self.client.connect(self.host, self.port, keepalive=30); self.client.loop_start()

    def _on_connect(self, client, userdata, flags, reason_code, properties) -> None:
        if int(reason_code) == 0:
            client.subscribe("factory/#", qos=1); self.connected.set()

    def _on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties) -> None:
        self.connected.clear()

    def _on_message(self, client, userdata, message) -> None:
        session = SessionLocal()
        try:
            payload = json.loads(message.payload)
            if message.topic == "factory/summary":
                item = SummaryIn.model_validate(payload)
                session.add(SummaryRecord(camera_id=item.camera_id, frames_inspected=item.frames_inspected,
                    defects_found=item.defects_found, raw_frame_bytes=item.raw_frame_bytes,
                    event_payload_bytes=item.event_payload_bytes, average_latency_ms=item.average_latency_ms,
                    created_at=item.created_at or datetime.now(timezone.utc)))
                session.commit()
                return
            if message.topic != "factory/defects": raise ValueError("unexpected MQTT topic")
            item = DefectIn.model_validate(payload)
            payload = item.model_dump()
            if payload.get("defect_class") == "normal": return
            exists = session.scalar(select(DefectRecord).where(DefectRecord.event_id == payload["event_id"]))
            if exists: return
            raw = base64.b64decode(payload["thumbnail_b64"], validate=True)
            if len(raw) > 1_000_000: raise ValueError("thumbnail exceeds 1 MB limit")
            name = f"{payload['event_id']}.jpg"
            root = Path(os.getenv("DATA_DIR", "data")) / "thumbnails"; root.mkdir(parents=True, exist_ok=True)
            (root / name).write_bytes(raw)
            payload_bytes = len(message.payload)
            row = DefectRecord(event_id=payload["event_id"], camera_id=payload["camera_id"], line_id=payload["line_id"],
                defect_class=payload["defect_class"], confidence=payload["confidence"], anomaly_score=payload["anomaly_score"],
                inference_ms=payload["inference_ms"], frame_bytes=payload["frame_bytes"], event_bytes=payload_bytes,
                thumbnail_path=name, created_at=payload["timestamp"])
            session.add(row); session.commit()
        except Exception as exc:
            logging.getLogger(__name__).warning("Dropped invalid MQTT message: %s", exc)
            session.rollback()
        finally: session.close()

    def close(self) -> None:
        self.client.loop_stop(); self.client.disconnect()

