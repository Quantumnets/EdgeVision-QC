"""OpenCV preprocessing shared by the edge inference service."""
from __future__ import annotations

import cv2
import numpy as np

def preprocess_bgr(frame: np.ndarray, size: int = 128) -> np.ndarray:
    """Convert an OpenCV BGR frame into a normalized NCHW float32 batch."""
    if frame is None or frame.ndim != 3 or frame.shape[2] != 3:
        raise ValueError("Expected a non-empty three-channel BGR image")
    rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    resized = cv2.resize(rgb, (size, size), interpolation=cv2.INTER_AREA)
    tensor = resized.astype(np.float32) / 255.0
    return np.transpose(tensor, (2, 0, 1))[None, ...].astype(np.float32)

