"""Compare median unnormalized theta/alpha load on all 48 paired STEW recordings."""

import argparse
import json
from pathlib import Path
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.results import RESULTS
from app.signal import LoadEstimator
from app.sources import STEW_DIRECTORY, STEW_RATE, read_stew


def analyze(directory: Path) -> list[dict]:
    estimator = LoadEstimator(STEW_RATE)
    pairs = []
    for subject in range(1, 49):
        conditions = {}
        for condition, label in (("lo", "rest"), ("hi", "task")):
            loads = estimator.recording_loads(read_stew(directory, subject, condition))
            conditions[label] = float(np.median(loads)) if loads else None
            conditions[f"{label}_clean"] = len(loads)
        pairs.append({"subject": subject, **conditions})
    return pairs


def write_results(pairs: list[dict], output: Path) -> None:
    usable = [pair for pair in pairs if pair["rest"] is not None and pair["task"] is not None]
    higher = sum(pair["task"] > pair["rest"] for pair in usable)

    fig, ax = plt.subplots(figsize=(7.6, 4.0), layout="constrained")
    for pair in usable:
        color = "#10977b" if pair["task"] > pair["rest"] else "#9caeb2"
        ax.plot([0, 1], [pair["rest"], pair["task"]], color=color, marker="o", ms=3, alpha=0.68)
    ax.set_xticks([0, 1], ["Rest", "Task"])
    ax.set_xlim(-0.18, 1.18)
    ax.set_ylabel("Median ln(theta / alpha)")
    ax.set_title(f"{higher} of {len(pairs)} higher under load", loc="left", fontweight="bold")
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", color="#e6ecea")
    ax.set_axisbelow(True)

    output.mkdir(parents=True, exist_ok=True)
    fig.savefig(output / "stew.png", dpi=180)
    plt.close(fig)
    summary = {"higher": higher, "total": len(pairs), "usable": len(usable), "pairs": pairs}
    (output / "stew.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(f"{higher} of {len(pairs)} higher under load ({len(usable)} usable pairs)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=STEW_DIRECTORY)
    parser.add_argument("--out", type=Path, default=RESULTS)
    args = parser.parse_args()
    write_results(analyze(args.data), args.out)
