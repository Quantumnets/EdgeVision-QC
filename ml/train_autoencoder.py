"""Train the reconstruction model exclusively on normal training images."""
from __future__ import annotations

import json
import os
import random
from pathlib import Path

import torch
from torch import nn
from torch.utils.data import DataLoader

from ml.data import PartDataset
from ml.models import ConvAutoencoder

def reconstruction_errors(model: nn.Module, loader: DataLoader) -> list[float]:
    model.eval(); values: list[float] = []
    with torch.no_grad():
        for x, _ in loader:
            err = (model(x) - x).pow(2).mean(dim=(1, 2, 3))
            values.extend(float(v) for v in err)
    return values

def main() -> None:
    seed = int(os.getenv("SEED", "2026")); random.seed(seed); torch.manual_seed(seed)
    data_dir = Path(os.getenv("DATA_DIR", "data")) / "generated"
    model_dir = Path(os.getenv("MODEL_DIR", "models")); model_dir.mkdir(parents=True, exist_ok=True)
    train = PartDataset(data_dir, "train", only_normal=True); val = PartDataset(data_dir, "val", only_normal=True)
    train_loader = DataLoader(train, batch_size=32, shuffle=True, num_workers=0)
    val_loader = DataLoader(val, batch_size=64, shuffle=False, num_workers=0)
    model = ConvAutoencoder(); opt = torch.optim.AdamW(model.parameters(), lr=8e-4, weight_decay=1e-5)
    loss_fn = nn.MSELoss(); best = float("inf"); epochs = int(os.getenv("AUTOENCODER_EPOCHS", "5"))
    for epoch in range(epochs):
        model.train(); losses = []
        for x, _ in train_loader:
            opt.zero_grad(set_to_none=True); loss = loss_fn(model(x), x); loss.backward(); opt.step(); losses.append(float(loss.item()))
        val_error = sum(reconstruction_errors(model, val_loader)) / len(val)
        print(f"epoch={epoch+1}/{epochs} train_mse={sum(losses)/max(len(losses),1):.6f} val_mse={val_error:.6f}")
        if val_error < best:
            best = val_error; torch.save({"state_dict": model.state_dict(), "seed": seed}, model_dir / "autoencoder.pt")
    model.load_state_dict(torch.load(model_dir / "autoencoder.pt", map_location="cpu", weights_only=True))
    errors = reconstruction_errors(model, val_loader)
    calibration = {"threshold": float(torch.quantile(torch.tensor(errors), .95)), "method": "95th percentile of normal-only validation reconstruction MSE", "normal_validation_samples": len(errors)}
    (model_dir / "autoencoder_calibration.json").write_text(json.dumps(calibration, indent=2), encoding="utf-8")
    print(json.dumps(calibration))

if __name__ == "__main__": main()

