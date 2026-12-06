import numpy as np

from app.modes import Mode
from app.session import Session
from app.signal import LoadEstimator
from app.sources import STEW_RATE, StewReplaySource


def test_replay_gate_excludes_partial_chunks_and_gaps(monkeypatch):
    waveform = np.tile(np.arange(STEW_RATE, dtype=float)[:, None], (5, 4))
    monkeypatch.setattr("app.sources.replay_recordings", lambda: ((0.0, 1.0), waveform))
    replay = StewReplaySource()
    calls = []
    monkeypatch.setattr(replay.estimator, "observe", lambda window: calls.append(window) or 0.4)
    session = Session()
    session.reset(0, replay)
    session.tick(1)
    assert not calls
    session.begin(session.turn_id, 1.5)
    session.tick(2)
    session.tick(3)
    assert not calls
    session.tick(4)
    assert len(calls) == 1
    assert len(calls[0]) == 2 * STEW_RATE
    session.finish(session.turn_id, "", 2.5, None, 4.1)
    session.tick(5)
    assert len(calls) == 1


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
