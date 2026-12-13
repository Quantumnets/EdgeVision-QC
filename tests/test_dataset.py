from pathlib import Path
from PIL import Image
import pandas as pd

def test_dataset_generator_contract(tmp_path):
    from dataset.generate_dataset import generate
    counts = {name: 4 for name in ("normal", "scratch", "stain", "crack", "missing_component")}
    generate(tmp_path, counts=counts, seed=13)
    frame = pd.read_csv(Path(tmp_path) / "manifest.csv")
    assert len(frame) == 20
    assert set(frame.label) == {"normal", "scratch", "stain", "crack", "missing_component"}
    assert Image.open(Path(tmp_path) / frame.iloc[0].path).size == (128, 128)
