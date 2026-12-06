import numpy as np
import pytest

from app.modes import Mode
from app.session import Session
from app.signal import LoadEstimator
from app.sources import STEW_RATE, StewReplaySource, replay_recordings


@pytest.fixture
def replay_session(monkeypatch):
    waveform = np.repeat(np.arange(8, dtype=float), STEW_RATE)[:, None].repeat(4, axis=1)
    monkeypatch.setattr("app.sources.replay_recordings", lambda: ((0.0, 1.0), waveform, 0))
    monkeypatch.setattr(LoadEstimator, "raw_load", lambda self, window: 1.0)
    replay = StewReplaySource()
    calls = []
    monkeypatch.setattr(
        replay.estimator, "observe", lambda window: calls.append(tuple(window[::STEW_RATE, 0])) or 0.4
    )
    session = Session()
    session.reset(0, replay)
    return session, calls


def test_replay_starts_at_clean_stretch_and_never_joins_windows_across_the_loop(monkeypatch):
    waveform = np.repeat(np.arange(8, dtype=float), STEW_RATE)[:, None].repeat(4, axis=1)
    monkeypatch.setattr("app.sources.read_stew", lambda *args: waveform)
    monkeypatch.setattr(LoadEstimator, "set_baseline", lambda self, samples: setattr(self, "baseline", (0.0, 1.0)))
    monkeypatch.setattr(LoadEstimator, "raw_load", lambda self, window: 1.0 if window[0, 0] >= 4 else None)
    replay_recordings.cache_clear()
    try:
        replay = StewReplaySource()
        assert replay.read() is None
        assert [tuple(replay.read()[::STEW_RATE, 0]) for _ in range(3)] == [(4, 5), (5, 6), (6, 7)]
        assert replay.read() is None
        assert tuple(replay.read()[::STEW_RATE, 0]) == (0, 1)
    finally:
        replay_recordings.cache_clear()


def test_replay_trace_updates_without_voice_and_pauses_with_signal(replay_session, monkeypatch):
    session, calls = replay_session
    assert not session.tick(1)
    assert session.tick(2)
    assert session.tick(3)
    assert [point["load"] for point in session.trace] == pytest.approx([0.4, 0.64])
    assert not calls and session.scorer.mode == Mode.A and session.scorer.pending == 0

    session.stopped = True
    session.discard_replay()
    assert not session.tick(4)
    assert len(session.trace) == 2

    session.stopped = False
    assert session.tick(5)
    assert session.trace[-1]["second"] == 5
    monkeypatch.setattr(session.source.trace_estimator, "raw_load", lambda window: None)
    assert session.tick(6)
    assert session.trace[-1]["load"] is None


def test_replay_gate_excludes_partial_chunks_and_pauses(replay_session):
    session, calls = replay_session
    turn = session.turn_id
    session.begin(turn, 0)
    session.mark_playback(turn, True, 0, 0)
    for now in (1, 2, 3):
        session.tick(now)
    assert not calls
    session.mark_playback(turn, False, 2.6, 3.1)
    session.mark_playback(turn, True, 2.9, 3.1)
    session.tick(4)
    session.tick(5)
    session.mark_playback(turn, False, 5.1, 5.1)
    session.finish(turn, "", 5.1, None, 5.8)
    session.tick(6)
    assert calls == [(0.0, 1.0), (3.0, 4.0)]
    assert [point["second"] for point in session.trace] == [2, 3, 4, 5, 6]


@pytest.mark.parametrize("failure", ["disconnect", "interruption", "missing_markers"])
def test_unverified_replay_is_discarded(replay_session, failure):
    session, calls = replay_session
    turn = session.turn_id
    session.begin(turn, 0)
    session.mark_playback(turn, True, 0, 0)
    session.tick(1)
    session.tick(2)
    session.mark_playback(turn, False, 2.6, 2.6)
    if failure == "disconnect":
        session.discard_replay()
    elif failure == "interruption":
        session.cancel(turn)
    session.finish(turn, "", 2.6, None, 3.3, replay_valid=failure != "missing_markers")
    assert not calls and session.scorer.pending == 0
    assert [point["second"] for point in session.trace] == [2]


def test_signal_loss_is_independent_of_gate_and_recoverable():
    session = Session()
    session.reset(0)
    session.scorer.mode = Mode.C
    session.stopped = True
    session.tick(9.9)
    assert not session.signal_lost
    session.tick(10)
    assert session.signal_lost and session.scorer.mode == Mode.A
    session.stopped = False
    session.tick(11)
    assert not session.signal_lost


def test_known_theta_amplitude_and_artifact():
    estimator = LoadEstimator(STEW_RATE)
    time = np.arange(2 * STEW_RATE) / STEW_RATE
    theta = np.sin(2 * np.pi * 6 * time)
    alpha = np.sin(2 * np.pi * 10 * time)
    normal = np.column_stack((theta, theta, alpha, alpha))
    higher = normal.copy()
    higher[:, :2] *= 2
    assert abs(estimator.raw_load(normal)) < 0.08
    assert abs(estimator.raw_load(higher) - np.log(4)) < 0.08
    assert estimator.raw_load(normal * 200) is None
