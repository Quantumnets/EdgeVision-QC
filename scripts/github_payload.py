"""Emit a safe source-file chunk as JSON/base64 for GitHub's Git Data API."""
from pathlib import Path
import argparse, base64, json

ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_PARTS = {"data", ".git", ".venv", "__pycache__", ".pytest_cache"}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int, default=10)
    args = parser.parse_args()
    files = sorted(p for p in ROOT.rglob("*") if p.is_file()
        and not (set(p.relative_to(ROOT).parts) & EXCLUDED_PARTS)
        and p.name != ".env"
        and p.suffix not in {".pyc", ".pt", ".onnx"}
        and p.name not in {"README.md"})
    chunk = files[args.offset:args.offset + args.limit]
    print(json.dumps([{"path": p.relative_to(ROOT).as_posix(),
        "content": base64.b64encode(p.read_bytes()).decode("ascii")} for p in chunk]))

if __name__ == "__main__": main()
