import json
import os
from pathlib import Path
from statistics import median

from .fam import sentences
from .modes import Mode
from .sources import ROOT

RESULTS = ROOT / "results"


def reply_log() -> Path:
    return Path(os.environ.get("NEUROFLOW_REPLY_LOG", RESULTS / "replies.jsonl"))


def save_reply(reply: dict) -> None:
    path = reply_log()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as output:
        output.write(json.dumps(reply, ensure_ascii=False) + "\n")


def summarize(path: Path) -> dict:
    log = [json.loads(line) for line in path.read_text().splitlines() if line.strip()] if path.is_file() else []
    measurements = {}
    for mode in (Mode.B, Mode.C):
        trials = [reply for reply in log if reply["mode"] == mode and reply["text"]][:10]
        counts = [sentences(reply["text"]) for reply in trials]
        if mode == Mode.B:
            passed = sum(1 <= len(parts) <= 2 for parts in counts)
        else:
            passed = sum(
                len(parts) == 2
                and "?" not in parts[0]
                and parts[1].rstrip("\"'”’)").endswith("?")
                for parts in counts
            )
        measurements[mode] = {"trials": len(trials), "passed": passed, "target": 8, "planned": 10}

    latencies = [reply["latency_ms"] for reply in log if reply["latency_ms"] is not None]
    comparisons: dict[str, dict] = {}
    for reply in log:
        if reply["text"] and reply["mode"] in (Mode.A, Mode.C):
            comparisons.setdefault(reply["segment"], {})[reply["mode"]] = reply["text"]
    comparison = next(
        ({"segment": segment, **examples} for segment, examples in comparisons.items() if len(examples) == 2),
        None,
    )
    return {
        "compliance": measurements,
        "latency": {
            "trials": len(latencies),
            "median": median(latencies) if latencies else None,
            "min": min(latencies) if latencies else None,
            "max": max(latencies) if latencies else None,
            "target": 500,
        },
        "comparison": comparison,
    }
