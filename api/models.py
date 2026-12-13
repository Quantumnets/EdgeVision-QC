"""SQLAlchemy records and request validation models."""
from __future__ import annotations

from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from pydantic import BaseModel, Field

from api.database import Base

class DefectRecord(Base):
    __tablename__ = "defects"
    __table_args__ = (UniqueConstraint("event_id", name="uq_defect_event_id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    event_id: Mapped[str] = mapped_column(String(64), index=True)
    camera_id: Mapped[str] = mapped_column(String(64), index=True)
    line_id: Mapped[str] = mapped_column(String(64))
    defect_class: Mapped[str] = mapped_column(String(64), index=True)
    confidence: Mapped[float] = mapped_column(Float)
    anomaly_score: Mapped[float] = mapped_column(Float)
    inference_ms: Mapped[float] = mapped_column(Float)
    frame_bytes: Mapped[int] = mapped_column(Integer)
    event_bytes: Mapped[int] = mapped_column(Integer, default=0)
    thumbnail_path: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)

class SummaryRecord(Base):
    __tablename__ = "summaries"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    camera_id: Mapped[str] = mapped_column(String(64), index=True)
    frames_inspected: Mapped[int] = mapped_column(Integer)
    defects_found: Mapped[int] = mapped_column(Integer)
    raw_frame_bytes: Mapped[int] = mapped_column(Integer)
    event_payload_bytes: Mapped[int] = mapped_column(Integer)
    average_latency_ms: Mapped[float] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True)

class DefectIn(BaseModel):
    event_id: str = Field(min_length=1, max_length=64)
    camera_id: str = Field(min_length=1, max_length=64)
    line_id: str = Field(min_length=1, max_length=64)
    defect_class: str = Field(min_length=1, max_length=64)
    confidence: float = Field(ge=0, le=1)
    anomaly_score: float = Field(ge=0)
    inference_ms: float = Field(ge=0)
    frame_bytes: int = Field(ge=0)
    timestamp: datetime
    thumbnail_b64: str = Field(min_length=1, max_length=2_000_000)

class SummaryIn(BaseModel):
    camera_id: str = Field(min_length=1, max_length=64)
    frames_inspected: int = Field(ge=0)
    defects_found: int = Field(ge=0)
    raw_frame_bytes: int = Field(ge=0)
    event_payload_bytes: int = Field(ge=0)
    average_latency_ms: float = Field(ge=0)
    created_at: datetime | None = None

