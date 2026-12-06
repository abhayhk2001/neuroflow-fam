import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from .signal import LoadEstimator

BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent
STEW_DIRECTORY = ROOT / "data" / "stew"
STEW_RATE = 128
# Subject 01 has no clean windows in its first minute of rest.
STEW_SUBJECT = 2
# Order consumed by LoadEstimator: two frontal channels, then two temporal channels.
STEW_CHANNELS = (0, 13, 4, 9)
SCRIPT = json.loads((BACKEND / "demo_timeline.json").read_text())


class ScriptedSource:
    def read(self, turn: int) -> float:
        return SCRIPT[min(turn, len(SCRIPT) - 1)]


def read_stew(directory: Path, subject: int, condition: str) -> np.ndarray:
    name = f"sub{subject:02d}_{condition}.txt"
    path = directory / name
    if not path.is_file():
        path = directory / "STEW Dataset" / name
    return np.loadtxt(path, usecols=STEW_CHANNELS, ndmin=2)


@lru_cache(maxsize=1)
def replay_recordings() -> tuple[tuple[float, float], np.ndarray]:
    estimator = LoadEstimator(STEW_RATE)
    rest = read_stew(STEW_DIRECTORY, STEW_SUBJECT, "lo")
    estimator.set_baseline(rest[: 60 * STEW_RATE])
    assert estimator.baseline is not None
    task = read_stew(STEW_DIRECTORY, STEW_SUBJECT, "hi")
    if len(task) < 2 * STEW_RATE or len(task) % STEW_RATE:
        raise ValueError("The replay must contain at least two whole seconds of EEG.")
    return estimator.baseline, task


class StewReplaySource:
    def __init__(self) -> None:
        baseline, self.task = replay_recordings()
        self.estimator = LoadEstimator(STEW_RATE)
        self.estimator.baseline = baseline
        self.previous: np.ndarray | None = None
        self.position = 0

    def read(self, listening: bool) -> float | None:
        if self.position == 0 or not listening:
            self.previous = None
        chunk = self.task[self.position : self.position + STEW_RATE]
        self.position = (self.position + STEW_RATE) % len(self.task)
        if not listening:
            return None
        previous, self.previous = self.previous, chunk
        if previous is None:
            return None
        return self.estimator.observe(np.concatenate((previous, chunk)))
