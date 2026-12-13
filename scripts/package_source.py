"""Create a source-only ZIP, excluding generated data, secrets, and model weights."""
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile
import argparse

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED = {".env", ".git", ".venv", "__pycache__", ".pytest_cache", "data", ".streamlit"}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=ROOT.parent / "edgevision-qc.zip")
    target = parser.parse_args().output.resolve()
    with ZipFile(target, "w", ZIP_DEFLATED) as archive:
        for path in ROOT.rglob("*"):
            if not path.is_file() or any(part in EXCLUDED for part in path.relative_to(ROOT).parts):
                continue
            if path.suffix in {".pyc", ".onnx", ".pt"} or path.name == ".env":
                continue
            archive.write(path, Path("edgevision-qc") / path.relative_to(ROOT))
    print(f"Created {target}")

if __name__ == "__main__": main()
