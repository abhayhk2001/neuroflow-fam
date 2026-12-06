import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from .signal import ARTIFACT_LIMIT, LoadEstimator

BACKEND = Path(__file__).resolve().parents[1]
ROOT = BACKEND.parent
STEW_DIRECTORY = ROOT / "data" / "stew"
STEW_RATE = 128
SCRIPTED_EEG_SECONDS = 8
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
def replay_recordings() -> tuple[tuple[float, float], np.ndarray, int]:
    estimator = LoadEstimator(STEW_RATE)
    rest = read_stew(STEW_DIRECTORY, STEW_SUBJECT, "lo")
    estimator.set_baseline(rest[: 60 * STEW_RATE])
    assert estimator.baseline is not None
    task = read_stew(STEW_DIRECTORY, STEW_SUBJECT, "hi")
    if len(task) < 2 * STEW_RATE or len(task) % STEW_RATE:
        raise ValueError("The replay must contain at least two whole seconds of EEG.")

    # Start at a clean stretch so the first trace is visible during the demo.
    clean_run = 0
    first_clean = None
    for start in range(0, len(task) - estimator.window_size + 1, STEW_RATE):
        if estimator.raw_load(task[start : start + estimator.window_size]) is None:
            clean_run = 0
            continue
        if first_clean is None:
            first_clean = start
        clean_run += 1
        if clean_run == 3:
            return estimator.baseline, task, start - 2 * STEW_RATE
    return estimator.baseline, task, first_clean or 0


@lru_cache(maxsize=1)
def scripted_eeg_clips() -> list[dict]:
    (mean, deviation), task, _ = replay_recordings()
    estimator = LoadEstimator(STEW_RATE)
    view_size = min(SCRIPTED_EEG_SECONDS * STEW_RATE, len(task))
    candidates = []
    for start in range(0, len(task) - estimator.window_size + 1, STEW_RATE):
        window = task[start : start + estimator.window_size]
        if (load := estimator.raw_load(window)) is not None:
            candidates.append(((load - mean) / deviation, start))
    if not candidates:
        raise ValueError("The STEW task recording contains no clean EEG windows.")

    clips = []
    for target in dict.fromkeys(SCRIPT):
        load, match = min(candidates, key=lambda candidate: abs(candidate[0] - target))
        start = min(max(0, match - (view_size - estimator.window_size) // 2), len(task) - view_size)
        filtered = estimator.filter_window(task[start : start + view_size])
        samples = np.where(np.abs(filtered) <= ARTIFACT_LIMIT, filtered, None)
        clips.append({
            "target": target,
            "score": load,
            "match_start": match - start,
            "match_end": match - start + estimator.window_size,
            "samples": samples.tolist(),
        })
    return clips


class StewReplaySource:
    def __init__(self) -> None:
        baseline, self.task, self.position = replay_recordings()
        self.estimator = LoadEstimator(STEW_RATE)
        self.estimator.baseline = baseline
        # Keep continuous display smoothing independent of playback-gated scoring.
        self.trace_estimator = LoadEstimator(STEW_RATE)
        self.trace_estimator.baseline = baseline
        self.previous_end: int | None = None

    def read(self) -> np.ndarray | None:
        start = self.position
        end = start + STEW_RATE
        previous_end, self.previous_end = self.previous_end, end
        self.position = end % len(self.task)
        if previous_end != start:
            return None
        return self.task[end - 2 * STEW_RATE : end]
