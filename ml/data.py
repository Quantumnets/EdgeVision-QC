"""Manifest-backed image loading without torchvision dependencies."""
from __future__ import annotations

import csv
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch.utils.data import Dataset

CLASSES = ("normal", "scratch", "stain", "crack", "missing_component")
LABEL_TO_ID = {label: i for i, label in enumerate(CLASSES)}

class PartDataset(Dataset):
    def __init__(self, root: Path, split: str, only_normal: bool = False) -> None:
        self.root = Path(root)
        with (self.root / "manifest.csv").open(newline="", encoding="utf-8") as file:
            rows = list(csv.DictReader(file))
        self.rows = [r for r in rows if r["split"] == split and (not only_normal or r["label"] == "normal")]
        if not self.rows:
            raise ValueError(f"No images found for split={split!r} at {self.root}")

    def __len__(self) -> int: return len(self.rows)

    def __getitem__(self, index: int):
        row = self.rows[index]
        with Image.open(self.root / row["path"]) as source:
            arr = np.asarray(source.convert("RGB"), dtype=np.float32) / 255.0
        tensor = torch.from_numpy(arr.transpose(2, 0, 1).copy())
        return tensor, LABEL_TO_ID[row["label"]]

