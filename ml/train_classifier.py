"""Train a compact CNN on the generated train split and select by validation accuracy."""
from __future__ import annotations

import json
import os
import random
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader

from ml.data import CLASSES, PartDataset
from ml.models import SmallCNN

def main() -> None:
    seed = int(os.getenv("SEED", "2026")); random.seed(seed); torch.manual_seed(seed)
    data_dir = Path(os.getenv("DATA_DIR", "data")) / "generated"
    model_dir = Path(os.getenv("MODEL_DIR", "models")); model_dir.mkdir(parents=True, exist_ok=True)
    train = PartDataset(data_dir, "train"); val = PartDataset(data_dir, "val")
    train_loader = DataLoader(train, batch_size=32, shuffle=True, num_workers=0)
    val_loader = DataLoader(val, batch_size=64, shuffle=False, num_workers=0)
    label_counts = {name: sum(row["label"] == name for row in train.rows) for name in CLASSES}
    weights = torch.tensor([1 / max(label_counts[c], 1) for c in CLASSES], dtype=torch.float32)
    weights = weights / weights.mean()
    model = SmallCNN(len(CLASSES)); optimizer = torch.optim.AdamW(model.parameters(), lr=1e-3, weight_decay=1e-4)
    loss_fn = nn.CrossEntropyLoss(weight=weights)
    best, epochs = 0.0, int(os.getenv("CLASSIFIER_EPOCHS", "5"))
    for epoch in range(epochs):
        model.train(); loss_sum = 0.0
        for x, y in train_loader:
            optimizer.zero_grad(set_to_none=True); loss = loss_fn(model(x), y); loss.backward(); optimizer.step(); loss_sum += float(loss.item())
        model.eval(); correct = total = 0
        with torch.no_grad():
            for x, y in val_loader:
                pred = model(x).argmax(1); correct += int((pred == y).sum()); total += len(y)
        accuracy = correct / max(total, 1)
        print(f"epoch={epoch+1}/{epochs} loss={loss_sum/max(len(train_loader),1):.4f} val_accuracy={accuracy:.4f}")
        if accuracy >= best:
            best = accuracy
            torch.save({"state_dict": model.state_dict(), "classes": list(CLASSES), "seed": seed}, model_dir / "classifier.pt")
    (model_dir / "classes.json").write_text(json.dumps(list(CLASSES), indent=2), encoding="utf-8")
    print(f"Saved best classifier with validation accuracy {best:.4f}")

if __name__ == "__main__": main()

