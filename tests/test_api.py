import os
os.environ["DATABASE_URL"] = "sqlite://"
from api.main import health, metrics, create_defect
from api.database import SessionLocal
from api.models import DefectIn
from fastapi import HTTPException

def test_api_health_metrics_and_validation():
    assert health()["status"] == "healthy"
    with SessionLocal() as db:
        result = metrics(db)
        assert result["frames_inspected"] == 0
        assert result["defect_rate"] is None
        item = DefectIn(event_id="e1", camera_id="c1", line_id="l1", defect_class="normal",
            confidence=.99, anomaly_score=.01, inference_ms=1, frame_bytes=1,
            timestamp="2026-01-01T00:00:00Z", thumbnail_b64="eA==")
        try:
            create_defect(item, db)
            assert False, "normal frames must be rejected"
        except HTTPException as exc:
            assert exc.status_code == 422
