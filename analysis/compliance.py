"""Summarize mode compliance and Next-to-first-audio latency from the reply log."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.results import reply_log, summarize

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", nargs="?", type=Path, default=reply_log())
    args = parser.parse_args()
    print(json.dumps(summarize(args.log), indent=2))
