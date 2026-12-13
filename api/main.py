"""FastAPI endpoints for defect events, summaries, metrics, and thumbnails."""
from __future__ import annotations

import base64
import binascii
import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from api.database import Base, SessionLocal, engine, get_db
from api.models import DefectIn, DefectRecord, SummaryIn, SummaryRecord
from api.mqtt_consumer import DefectConsumer

Base.metadata.create_all(bind=engine)
consumer: DefectConsumer | None = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    global consumer
    if os.getenv("MQTT_HOST"):
        try:
            consumer = DefectConsumer(); consumer.start()
        except Exception as exc:
            consumer = None
            print(f"MQTT consumer unavailable: {exc}")
    yield
    if consumer: consumer.close()

app = FastAPI(title="EdgeVision-QC API", version="1.0.0", description="Local cloud-style defect event API; synthetic demo only.", lifespan=lifespan)
data_dir = Path(os.getenv("DATA_DIR", "data")); thumb_dir = data_dir / "thumbnails"; thumb_dir.mkdir(parents=True, exist_ok=True)
app.mount("/thumbnails", StaticFiles(directory=str(thumb_dir)), name="thumbnails")

def _record_defect(item: DefectIn, db: Session) -> DefectRecord:
    existing = db.scalar(select(DefectRecord).where(DefectRecord.event_id == item.event_id))
    if existing: return existing
    try: raw = base64.b64decode(item.thumbnail_b64, validate=True)
    except (ValueError, binascii.Error) as exc: raise HTTPException(400, "thumbnail_b64 is invalid") from exc
    if len(raw) > 1_000_000: raise HTTPException(413, "thumbnail is larger than 1 MB")
    name = f"{uuid.uuid4().hex}.jpg"; (thumb_dir / name).write_bytes(raw)
    row = DefectRecord(event_id=item.event_id, camera_id=item.camera_id, line_id=item.line_id, defect_class=item.defect_class,
        confidence=item.confidence, anomaly_score=item.anomaly_score, inference_ms=item.inference_ms, frame_bytes=item.frame_bytes,
        event_bytes=len(item.model_dump_json()), thumbnail_path=name, created_at=item.timestamp)
    db.add(row); db.commit(); db.refresh(row); return row

@app.get("/health")
def health():
    return {"status": "healthy" if consumer is None or consumer.connected.is_set() else "degraded",
            "mqtt_connected": bool(consumer and consumer.connected.is_set()), "mode": "synthetic-demo"}

@app.get("/defects")
def defects(limit: int = 100, db: Session = Depends(get_db)):
    rows = db.scalars(select(DefectRecord).order_by(DefectRecord.created_at.desc()).limit(min(max(limit, 1), 1000))).all()
    return [{"id": r.id, "event_id": r.event_id, "camera_id": r.camera_id, "line_id": r.line_id,
        "defect_class": r.defect_class, "confidence": r.confidence, "anomaly_score": r.anomaly_score,
        "inference_ms": r.inference_ms, "frame_bytes": r.frame_bytes, "event_bytes": r.event_bytes,
        "thumbnail_url": f"/thumbnails/{r.thumbnail_path}", "created_at": r.created_at} for r in rows]

@app.get("/defects/{event_id}")
def defect(event_id: str, db: Session = Depends(get_db)):
    row = db.scalar(select(DefectRecord).where(DefectRecord.event_id == event_id))
    if not row: raise HTTPException(404, "Defect event not found")
    return {"event_id": row.event_id, "camera_id": row.camera_id, "line_id": row.line_id, "defect_class": row.defect_class,
        "confidence": row.confidence, "anomaly_score": row.anomaly_score, "inference_ms": row.inference_ms,
        "thumbnail_url": f"/thumbnails/{row.thumbnail_path}", "created_at": row.created_at}

@app.get("/summary")
def summary(db: Session = Depends(get_db)):
    rows = db.scalars(select(SummaryRecord).order_by(SummaryRecord.created_at.desc()).limit(1000)).all()
    return [{"camera_id": r.camera_id, "frames_inspected": r.frames_inspected, "defects_found": r.defects_found,
        "raw_frame_bytes": r.raw_frame_bytes, "event_payload_bytes": r.event_payload_bytes,
        "average_latency_ms": r.average_latency_ms, "created_at": r.created_at} for r in rows]

@app.get("/metrics")
def metrics(db: Session = Depends(get_db)):
    frames = db.scalar(select(func.sum(SummaryRecord.frames_inspected))) or 0
    defects_n = db.scalar(select(func.count()).select_from(DefectRecord)) or 0
    raw_bytes = db.scalar(select(func.sum(SummaryRecord.raw_frame_bytes))) or 0
    event_bytes = db.scalar(select(func.sum(SummaryRecord.event_payload_bytes))) or 0
    latency = db.scalar(select(func.avg(SummaryRecord.average_latency_ms))) or 0.0
    return {"frames_inspected": int(frames), "defects_found": int(defects_n), "defect_rate": defects_n / frames if frames else None,
        "bandwidth_saved_percent": 100 * max(0.0, 1 - event_bytes / max(raw_bytes, 1)),
        "average_latency_ms": float(latency), "mqtt_connected": bool(consumer and consumer.connected.is_set())}

@app.post("/defects", status_code=201)
def create_defect(item: DefectIn, db: Session = Depends(get_db)):
    if item.defect_class == "normal": raise HTTPException(422, "Normal frames are not accepted as defect events")
    return {"event_id": _record_defect(item, db).event_id}

@app.post("/summary", status_code=201)
def create_summary(item: SummaryIn, db: Session = Depends(get_db)):
    row = SummaryRecord(camera_id=item.camera_id, frames_inspected=item.frames_inspected, defects_found=item.defects_found,
        raw_frame_bytes=item.raw_frame_bytes, event_payload_bytes=item.event_payload_bytes, average_latency_ms=item.average_latency_ms,
        created_at=item.created_at or datetime.now(timezone.utc))
    db.add(row); db.commit(); db.refresh(row); return {"id": row.id, "camera_id": row.camera_id}

