import numpy as np
import pytest

from app.modes import Mode
from app.session import Session
from app.signal import LoadEstimator
from app.sources import STEW_RATE, StewReplaySource


@pytest.fixture
def replay_session(monkeypatch):
    waveform = np.repeat(np.arange(8, dtype=float), STEW_RATE)[:, None].repeat(4, axis=1)
    monkeypatch.setattr("app.sources.replay_recordings", lambda: ((0.0, 1.0), waveform))
    replay = StewReplaySource()
    calls = []
    monkeypatch.setattr(
        replay.estimator, "observe", lambda window: calls.append(tuple(window[::STEW_RATE, 0])) or 0.4
    )
    session = Session()
    session.reset(0, replay)
    return session, calls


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
    assert [point["second"] for point in session.trace] == [2, 5]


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
    assert not calls and not session.trace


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
