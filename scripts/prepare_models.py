"""Generate the dataset and train/export models when they are absent."""
from pathlib import Path
import subprocess, sys

ROOT = Path(__file__).resolve().parents[1]

def run(*args):
    subprocess.run([sys.executable, *args], cwd=ROOT, check=True)

def main():
    if not (ROOT / "data/generated/manifest.csv").exists():
        run("-m", "dataset.generate_dataset", "--output", "data/generated")
    if not (ROOT / "models/classifier.onnx").exists():
        run("-m", "ml.train_classifier")
        run("-m", "ml.train_autoencoder")
        run("-m", "ml.export_onnx")

if __name__ == "__main__": main()
