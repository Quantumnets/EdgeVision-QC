"""Generate seeded synthetic product imagery with leakage-safe splits."""
from __future__ import annotations

import argparse
import csv
import random
from pathlib import Path

from dataset.defect_synthesis import CLASSES, make_part

DEFAULT_COUNTS = {"normal": 1200, "scratch": 200, "stain": 200, "crack": 200, "missing_component": 200}
SPLITS = (("train", .70), ("val", .15), ("test", .15))

def generate(output: Path, counts: dict[str, int] | None = None, seed: int = 2026) -> list[dict[str, str]]:
    """Write PNGs and a CSV manifest; images are independently assigned per class."""
    counts = counts or DEFAULT_COUNTS
    if set(counts) != set(CLASSES) or any(int(v) < 1 for v in counts.values()):
        raise ValueError(f"Counts must define positive counts for {CLASSES}")
    rng = random.Random(seed)
    rows: list[dict[str, str]] = []
    for label in CLASSES:
        ids = list(range(int(counts[label])))
        rng.shuffle(ids)
        n_train = int(len(ids) * .70)
        n_val = int(len(ids) * .15)
        assignments = {i: "train" for i in ids[:n_train]}
        assignments.update({i: "val" for i in ids[n_train:n_train+n_val]})
        assignments.update({i: "test" for i in ids[n_train+n_val:]})
        for index in range(len(ids)):
            split = assignments[index]
            relative = Path(split) / label / f"{index:05d}.png"
            target = output / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            make_part(label, rng).save(target, format="PNG", optimize=True)
            rows.append({"path": relative.as_posix(), "label": label, "split": split})
    output.mkdir(parents=True, exist_ok=True)
    with (output / "manifest.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=("path", "label", "split"))
        writer.writeheader(); writer.writerows(rows)
    return rows

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("data/generated"))
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--images-per-class", type=int, default=None, help="Use the same count for each of the five classes")
    args = parser.parse_args()
    counts = ({name: args.images_per_class for name in CLASSES} if args.images_per_class else None)
    rows = generate(args.output, counts, args.seed)
    print(f"Generated {len(rows)} images across {len(CLASSES)} classes at {args.output}")

if __name__ == "__main__": main()

