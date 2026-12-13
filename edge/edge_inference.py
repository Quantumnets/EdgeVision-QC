"""Load ONNX models, score frames, throttle inference, and publish defect events."""
from __future__ import annotations

import base64
import json
import os
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path

import cv2
import numpy as np
import onnxruntime as ort
import requests

from edge.event_publisher import DefectPublisher
from edge.event_filter import EventFilter
from edge.preprocess import preprocess_bgr

CLASSES = json.loads(Path(os.getenv("MODEL_DIR", "models"), "classes.json").read_text(encoding="utf-8"))

class EdgeInspector:
    def __init__(self) -> None:
        model_dir = Path(os.getenv("MODEL_DIR", "models")); self.data_dir = Path(os.getenv("DATA_DIR", "data"))
        self.classifier = ort.InferenceSession(str(model_dir / "classifier.onnx"), providers=["CPUExecutionProvider"])
        self.autoencoder = ort.InferenceSession(str(model_dir / "autoencoder.onnx"), providers=["CPUExecutionProvider"])
        self.anomaly_threshold = float(json.loads((model_dir / "autoencoder_calibration.json").read_text())["threshold"])
        self.confidence_threshold = float(os.getenv("DEFECT_CONFIDENCE_THRESHOLD", ".55"))
        self.publisher = DefectPublisher(); self.last_event: dict[tuple[str, str], float] = defaultdict(float)
        self.event_filter = EventFilter(self.confidence_threshold, self.anomaly_threshold, float(os.getenv("EVENT_COOLDOWN_SECONDS", "5")))
        self.fps = max(0.1, float(os.getenv("MAX_INFERENCE_FPS", "5")))
        self.artificial_delay_ms = max(0.0, float(os.getenv("EDGE_DELAY_MS", "35")))
        self.window = deque(maxlen=100); self.summary = defaultdict(lambda: {"frames": 0, "defects": 0, "raw_bytes": 0, "event_bytes": 0, "latencies": []})
        self.summary_started = time.monotonic()

    def inspect(self, frame_path: Path, metadata: dict) -> dict:
        frame = cv2.imread(str(frame_path), cv2.IMREAD_COLOR)
        if frame is None: raise ValueError(f"OpenCV could not decode frame {frame_path}")
        tensor = preprocess_bgr(frame)
        t0 = time.perf_counter()
        logits = self.classifier.run(["logits"], {"image": tensor})[0][0]
        reconstruction = self.autoencoder.run(["reconstruction"], {"image": tensor})[0]
        latency_ms = (time.perf_counter() - t0) * 1000
        if self.artificial_delay_ms: time.sleep(self.artificial_delay_ms / 1000)
        exp = np.exp(logits - np.max(logits)); probs = exp / exp.sum()
        class_id = int(np.argmax(probs)); confidence = float(probs[class_id]); predicted = CLASSES[class_id]
        anomaly = float(np.mean(np.square(reconstruction - tensor)))
        defect = (predicted != "normal" and confidence >= self.confidence_threshold) or anomaly >= self.anomaly_threshold
        defect_class = predicted if predicted != "normal" else ("unknown_anomaly" if anomaly >= self.anomaly_threshold else "normal")
        return {"defect": defect, "defect_class": defect_class, "predicted_class": predicted,
                "confidence": confidence, "anomaly_score": anomaly, "inference_ms": latency_ms,
                "frame_bytes": frame_path.stat().st_size, "frame": frame}

    def process(self, frame_path: Path, meta_path: Path) -> None:
        try:
            metadata = json.loads(meta_path.read_text(encoding="utf-8")); camera_id = metadata["camera_id"]
            started = time.monotonic(); result = self.inspect(frame_path, metadata)
            bucket = self.summary[camera_id]; bucket["frames"] += 1; bucket["raw_bytes"] += result["frame_bytes"]
            bucket["latencies"].append(result["inference_ms"]); self.window.append(result["inference_ms"])
            if result["defect"]:
                now = time.monotonic()
                if self.event_filter.should_publish(camera_id, result["predicted_class"], result["confidence"], result["anomaly_score"], now):
                    ok, encoded = cv2.imencode(".jpg", result["frame"], [cv2.IMWRITE_JPEG_QUALITY, 72])
                    if not ok: raise RuntimeError("Could not encode defect thumbnail")
                    thumb = encoded.tobytes()
                    event = {"event_id": metadata["frame_id"], "camera_id": camera_id, "line_id": metadata["line_id"],
                        "defect_class": result["defect_class"], "confidence": result["confidence"], "anomaly_score": result["anomaly_score"],
                        "inference_ms": result["inference_ms"], "timestamp": metadata["timestamp"],
                        "frame_bytes": result["frame_bytes"], "thumbnail_b64": base64.b64encode(thumb).decode("ascii")}
                    self.publisher.publish_defect(event)
                    bucket["defects"] += 1; bucket["event_bytes"] += len(json.dumps(event).encode())
            if time.monotonic() - self.summary_started >= 60: self.send_summaries()
            min_period = 1.0 / self.fps
            time.sleep(max(0.0, min_period - (time.monotonic() - started)))
        finally:
            frame_path.unlink(missing_ok=True); meta_path.unlink(missing_ok=True)

    def send_summaries(self) -> None:
        api = os.getenv("API_URL", "http://localhost:8000")
        for camera_id, b in self.summary.items():
            if not b["frames"]: continue
            payload = {"camera_id": camera_id, "frames_inspected": b["frames"], "defects_found": b["defects"],
                "raw_frame_bytes": b["raw_bytes"], "event_payload_bytes": b["event_bytes"],
                "average_latency_ms": sum(b["latencies"]) / len(b["latencies"]),
                "created_at": datetime.now(timezone.utc).isoformat()}
            self.publisher.publish_summary(payload)
        self.summary.clear(); self.summary_started = time.monotonic()

    def close(self) -> None: self.publisher.close()

def main() -> None:
    data_dir = Path(os.getenv("DATA_DIR", "data")); inbox = data_dir / "inbox"; inbox.mkdir(parents=True, exist_ok=True)
    inspector = EdgeInspector(); print("Edge ONNX inference online; only defect events are sent to MQTT")
    try:
        while True:
            images = sorted(inbox.glob("*.png"))
            if not images: time.sleep(.1); continue
            for image_path in images:
                meta_path = image_path.with_suffix(".json")
                if meta_path.exists(): inspector.process(image_path, meta_path)
    except KeyboardInterrupt: pass
    finally: inspector.close()

if __name__ == "__main__": main()

