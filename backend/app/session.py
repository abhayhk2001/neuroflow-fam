import json
from collections import deque
from dataclasses import dataclass, field
from datetime import UTC, datetime
from time import monotonic

import numpy as np

from .fam import AssociationMatrix, sentences
from .modes import RULES, Mode, ModeScorer, thresholds
from .sources import BACKEND, STEW_SUBJECT, ScriptedSource, StewReplaySource

LESSON = json.loads((BACKEND / "lesson.json").read_text())
SEGMENTS = LESSON["segments"]
SIGNAL_TIMEOUT = 10
MAX_TURN_SECONDS = 600


@dataclass
class Turn:
    started: float
    mode: Mode
    scores: list[float] = field(default_factory=list)
    replay_windows: deque[tuple[float, float, np.ndarray]] = field(
        default_factory=lambda: deque(maxlen=MAX_TURN_SECONDS)
    )
    playback_intervals: list[tuple[float, float]] = field(default_factory=list)
    playback_start: float | None = None
    replay_valid: bool = True


class Session:
    def __init__(self) -> None:
        self.source = ScriptedSource()
        self.fam_enabled = False
        self.turn_id = 0
        self.reset(monotonic())

    def reset(self, now: float, source: ScriptedSource | StewReplaySource | None = None) -> None:
        if source is not None:
            self.source = source
        self.started = self.last_raw = self.last_tick = now
        self.previous_chunk_start: float | None = None
        self.turn_id += 1
        self.index = 0
        self.turn: Turn | None = None
        self.scorer = ModeScorer()
        self.fam = AssociationMatrix()
        self.trace: deque[dict] = deque(maxlen=90)
        self.replies: deque[dict] = deque(maxlen=16)
        self.stopped = self.signal_lost = False

    def begin(self, turn_id: int, now: float) -> None:
        if turn_id != self.turn_id or self.turn is not None:
            return
        self.turn = Turn(now, self.scorer.mode)

    def mark_playback(self, turn_id: int, playing: bool, at: float, now: float) -> None:
        turn = self.turn
        if (turn_id != self.turn_id or turn is None or not turn.replay_valid
                or not isinstance(self.source, StewReplaySource)):
            return
        if not turn.started <= at <= min(now + 0.5, turn.started + MAX_TURN_SECONDS):
            self.discard_replay()
        elif playing:
            if turn.playback_start is not None or (turn.playback_intervals and at < turn.playback_intervals[-1][1]):
                self.discard_replay()
            else:
                turn.playback_start = at
        elif turn.playback_start is not None:
            if at > turn.playback_start:
                if len(turn.playback_intervals) == MAX_TURN_SECONDS:
                    self.discard_replay()
                else:
                    turn.playback_intervals.append((turn.playback_start, at))
            turn.playback_start = None

    def discard_replay(self) -> None:
        self.previous_chunk_start = None
        if self.turn:
            self.turn.replay_valid = False
            self.turn.replay_windows.clear()
            self.turn.playback_intervals.clear()
            self.turn.playback_start = None

    def tick(self, now: float) -> bool:
        previous_tick, self.last_tick = self.last_tick, now
        if self.stopped:
            if not self.signal_lost and now - self.last_raw >= SIGNAL_TIMEOUT:
                self.signal_lost = True
                self.scorer.clear()
                if self.turn:
                    self.turn.scores.clear()
                self.discard_replay()
                return True
            return False

        self.last_raw = now
        recovered, self.signal_lost = self.signal_lost, False
        if isinstance(self.source, StewReplaySource):
            window = self.source.read()
            start, self.previous_chunk_start = self.previous_chunk_start, previous_tick
            if window is None:
                return recovered
            if self.turn and self.turn.replay_valid and start is not None:
                self.turn.replay_windows.append((start, now, window))
            self.add_point(self.source.trace_estimator.observe(window), self.scorer.mode, now)
            return True
        if self.turn is None:
            return recovered
        score = self.source.read(self.index)
        self.turn.scores.append(score)
        self.add_point(score, self.turn.mode, now)
        return True

    def add_point(self, score: float | None, mode: Mode, now: float) -> None:
        self.trace.append({"second": round(now - self.started, 2), "load": score, "mode": mode})

    @property
    def segment(self) -> dict:
        return SEGMENTS[min(self.index, len(SEGMENTS) - 1)]

    @property
    def offset(self) -> float:
        return self.fam.offset(self.segment["x_planned"]) if self.fam_enabled else 0.0

    def finish(
        self, turn_id: int, text: str, duration: float, latency_ms: float | None, now: float,
        *, replay_valid: bool = True,
    ) -> dict | None:
        if turn_id != self.turn_id or self.turn is None:
            return None

        turn, self.turn = self.turn, None
        segment = self.segment
        if isinstance(self.source, StewReplaySource):
            if replay_valid and turn.replay_valid and turn.playback_start is None:
                for start, end, window in turn.replay_windows:
                    if any(left <= start and end <= right for left, right in turn.playback_intervals):
                        if (score := self.source.estimator.observe(window)) is not None:
                            turn.scores.append(score)
        elif not self.stopped:
            # Simulation supplies three equal scores even when a voice reply is too brief.
            level = self.source.read(self.index)
            if not turn.scores:
                self.add_point(level, turn.mode, now)
            turn.scores.extend([level] * max(0, 3 - len(turn.scores)))

        features = self.fam.features(text, duration, LESSON["glossary"])
        if self.fam_enabled:
            self.fam.update(features, turn.scores)
        self.index += 1
        self.turn_id += 1
        if not self.signal_lost:
            self.scorer.finish(turn.scores, self.offset)

        parts = sentences(text)
        reply = {
            "turn": turn_id,
            "timestamp": datetime.now(UTC).isoformat(),
            "segment": segment["title"],
            "mode": turn.mode,
            "text": text,
            "sentences": len(parts),
            "latency_ms": latency_ms,
        }
        if text:
            self.replies.append(reply)
        return reply

    def cancel(self, turn_id: int) -> None:
        if turn_id == self.turn_id:
            self.turn = None

    def snapshot(self) -> dict:
        mode, offset = self.scorer.mode, self.offset
        segment = self.segment
        complete = self.index >= len(SEGMENTS)
        topic = (
            "The outline is complete. Answer questions or briefly summarize the lesson."
            if complete
            else f"Teach only lesson segment {self.index + 1}, {segment['title']}. {segment['topic']}"
        )
        context = (
            f"Use {mode} for the next reply. {RULES[mode]} {topic} "
            "This replaces all previous mode and segment instructions."
        )
        return {
            "type": "state",
            "turn": self.turn_id,
            "playing": self.turn is not None,
            "segment": segment["title"],
            "segment_number": min(self.index + 1, len(SEGMENTS)),
            "segment_count": len(SEGMENTS),
            "complete": complete,
            "mode": mode,
            "source": "stew" if isinstance(self.source, StewReplaySource) else "scripted",
            "replay_subject": STEW_SUBJECT,
            "scripted_load": self.source.read(self.index) if isinstance(self.source, ScriptedSource) else None,
            "stopped": self.stopped,
            "signal_lost": self.signal_lost,
            "fam_enabled": self.fam_enabled,
            "offset": offset,
            "thresholds": thresholds(offset),
            "weights": self.fam.weights.tolist(),
            "trace": list(self.trace),
            "replies": list(self.replies),
            "context": context,
        }
