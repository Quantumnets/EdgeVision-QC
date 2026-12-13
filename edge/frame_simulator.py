"""Continuously write synthetic camera frames to a shared local inbox."""
from __future__ import annotations

import json
import os
import random
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from dataset.defect_synthesis import CLASSES, make_part

DATA_DIR = Path(os.getenv("DATA_DIR", "data")); INBOX = DATA_DIR / "inbox"
CAMERAS = int(os.getenv("CAMERA_COUNT", "4")); INTERVAL = float(os.getenv("FRAME_INTERVAL_SECONDS", "1"))
MIX = ("normal",) * 76 + ("scratch", "stain", "crack", "missing_component")

def emit_frame(camera_id: str, rng: random.Random) -> tuple[Path, Path]:
    """Write image and sidecar atomically so the edge worker never sees partial files."""
    INBOX.mkdir(parents=True, exist_ok=True)
    defect = rng.choice(MIX)
    frame_id = uuid.uuid4().hex
    image_path = INBOX / f"{frame_id}.png"; meta_path = INBOX / f"{frame_id}.json"
    tmp_image = image_path.with_suffix(".tmp.png"); tmp_meta = meta_path.with_suffix(".tmp")
    make_part(defect, rng).save(tmp_image, format="PNG", optimize=True); tmp_image.replace(image_path)
    metadata = {"frame_id": frame_id, "camera_id": camera_id, "line_id": f"line-{(int(camera_id[-1]) % 2) + 1}",
                "timestamp": datetime.now(timezone.utc).isoformat(), "ground_truth": defect}
    tmp_meta.write_text(json.dumps(metadata), encoding="utf-8"); tmp_meta.replace(meta_path)
    return image_path, meta_path

def main() -> None:
    rng = random.Random(int(os.getenv("SEED", "2026")))
    cameras = [f"camera-{i:02d}" for i in range(1, CAMERAS + 1)]
    print(f"Generating synthetic frames from {len(cameras)} cameras at {INTERVAL}s intervals")
    while True:
        started = time.monotonic()
        for camera_id in cameras: emit_frame(camera_id, rng)
        time.sleep(max(0.0, INTERVAL - (time.monotonic() - started)))

if __name__ == "__main__": main()

