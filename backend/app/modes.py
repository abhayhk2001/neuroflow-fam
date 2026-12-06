from dataclasses import dataclass
from enum import StrEnum


class Mode(StrEnum):
    A = "MODE_A"
    B = "MODE_B"
    C = "MODE_C"


RULES = {
    Mode.A: "Give a standard explanation in 3–4 complete sentences.",
    Mode.B: "Use at most two short sentences, plain words and punctuation for pauses.",
    Mode.C: "Give exactly one explanatory sentence, followed by one short comprehension question.",
}


def thresholds(offset: float) -> dict[str, float]:
    return {
        "enter_b": 0.8 - offset,
        "enter_c": 1.5 - offset,
        "exit_b": 0.6 - offset,
        "exit_c": 1.2 - offset,
    }


def next_mode(mode: Mode, score: float, offset: float = 0) -> Mode:
    limits = thresholds(offset)
    if score >= limits["exit_c" if mode == Mode.C else "enter_c"]:
        return Mode.C
    return Mode.B if score >= limits["enter_b" if mode == Mode.A else "exit_b"] else Mode.A


@dataclass
class ModeScorer:
    mode: Mode = Mode.A
    pending: int = 0
    unscored: int = 0

    def clear(self) -> None:
        self.mode = Mode.A
        self.pending = self.unscored = 0

    def finish(self, scores: list[float], offset: float) -> Mode:
        self.pending += len(scores)
        if self.pending >= 3:
            self.mode = next_mode(self.mode, scores[-1], offset)
            self.pending = self.unscored = 0
        else:
            self.unscored += 1
            if self.unscored == 3:
                self.clear()
        return self.mode
