import math
import re
from dataclasses import dataclass, field

import numpy as np

FEATURES = ("high_rate", "long_turn", "dense_jargon", "low_pause", "new_concept")
STATES = ("stable", "mild_strain", "overload")

# Ignore decimal points and sentence punctuation inside common abbreviations.
SENTENCE_END = re.compile(r"(?<!\b[eE]\.g)(?<!\b[iI]\.e)(?<!\bvs)(?<!\bDr)(?<!\bMr)(?<!\bMs)([.!?]+)[\"'”’)]*(?=\s|$)")


def sentences(text: str) -> list[str]:
    result = []
    start = 0
    for match in SENTENCE_END.finditer(text):
        if text[start:match.start()].strip():
            result.append(text[start:match.end()].strip())
        start = match.end()
    if tail := text[start:].strip():
        result.append(tail)
    return result


@dataclass
class AssociationMatrix:
    weights: np.ndarray = field(default_factory=lambda: np.zeros((5, 3)))
    seen: set[str] = field(default_factory=set)

    def features(self, transcript: str, duration: float, glossary: list[str]) -> np.ndarray:
        words = len(re.findall(r"\b[\w]+(?:['’-][\w]+)*\b", transcript))
        if not words:
            return np.zeros(5)
        matches = {
            term: len(re.findall(r"\b" + re.escape(term) + r"(?:s|es)?\b", transcript, re.I))
            for term in glossary
        }
        used = {term for term, count in matches.items() if count}
        novel = bool(used - self.seen)
        self.seen.update(used)
        return np.clip([
            (60 * words / max(duration, 0.01) - 120) / 80,
            words / 80,
            (sum(matches.values()) / words) / 0.15,
            1 - len(re.findall(r"[,;:—.!?]+", transcript)) / (2 * len(sentences(transcript))),
            float(novel),
        ], 0, 1)

    def update(self, features: np.ndarray, scores: list[float]) -> None:
        if len(scores) < 3:
            return
        k = len(scores) // 3
        delta = np.mean(scores[-k:]) - np.mean(scores[:k])
        mean = np.mean(scores)
        column = 0 if mean < 0.8 else 1 if mean < 1.5 else 2
        self.weights *= 0.98
        self.weights[:, column] += 0.15 * features * delta
        np.clip(self.weights, -1, 1, out=self.weights)

    def offset(self, planned: list[float]) -> float:
        return float(np.clip(self.weights[:, 2] @ planned, 0, 0.5))


def scripted_scenario() -> dict:
    from .modes import ModeScorer

    fam = AssociationMatrix()
    scorers = [ModeScorer(), ModeScorer()]
    jargon = [0, 0, 1, 0, 0]
    zeros = [0] * 5

    def turn(scores: list[float], spoken: list[float], planned: list[float]) -> None:
        fam.update(np.array(spoken), scores)
        scorers[0].finish(scores, 0)
        scorers[1].finish(scores, fam.offset(planned))

    for _ in range(3):
        turn([1.27, 1.37, 1.47, 1.60, 1.70, 1.80, 1.93, 2.03, 2.13], jargon, zeros)
    trained_weight = float(fam.weights[2, 2])
    for _ in range(2):
        turn([0.1] * 9, zeros, zeros)
    turn([0.6] * 9, zeros, jargon)
    return {
        "load": 0.6,
        "trained_weight": trained_weight,
        "weights": fam.weights.tolist(),
        "off": {"mode": scorers[0].mode, "threshold": 0.8},
        "on": {"mode": scorers[1].mode, "threshold": 0.8 - fam.offset(jargon)},
    }
