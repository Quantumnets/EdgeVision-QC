"""Defect threshold and duplicate suppression independent of transports."""
from __future__ import annotations

class EventFilter:
    def __init__(self, confidence_threshold: float = .55, anomaly_threshold: float = .08, cooldown_seconds: float = 5.0) -> None:
        if not 0 <= confidence_threshold <= 1: raise ValueError("confidence threshold must be in [0, 1]")
        if anomaly_threshold < 0 or cooldown_seconds < 0: raise ValueError("thresholds and cooldown must be non-negative")
        self.confidence_threshold = confidence_threshold; self.anomaly_threshold = anomaly_threshold
        self.cooldown_seconds = cooldown_seconds; self.last: dict[tuple[str, str], float] = {}

    def should_publish(self, camera_id: str, predicted_class: str, confidence: float,
                       anomaly_score: float, now: float) -> bool:
        """Return true only for a thresholded defect not currently in cooldown."""
        defect_class = predicted_class if predicted_class != "normal" else ("unknown_anomaly" if anomaly_score >= self.anomaly_threshold else "normal")
        defective = (predicted_class != "normal" and confidence >= self.confidence_threshold) or anomaly_score >= self.anomaly_threshold
        if not defective: return False
        key = (camera_id, defect_class)
        if now - self.last.get(key, float("-inf")) < self.cooldown_seconds: return False
        self.last[key] = now
        return True

