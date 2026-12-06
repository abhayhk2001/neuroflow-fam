from app.modes import Mode, ModeScorer
from app.session import Session


def test_hysteresis():
    scorer = ModeScorer()
    levels = [0.9, 0.7, 0.5, 1.6, 1.3, 1.0, 0.5]
    assert [scorer.finish([level] * 3, 0) for level in levels] == [
        Mode.B, Mode.B, Mode.A, Mode.C, Mode.C, Mode.B, Mode.A,
    ]


def test_pooling_and_short_turn_reset():
    scorer = ModeScorer()
    assert scorer.finish([1.6], 0) == Mode.A
    assert scorer.finish([1.6, 1.6], 0) == Mode.C
    assert scorer.finish([1.6], 0) == Mode.C
    assert scorer.finish([], 0) == Mode.C
    assert scorer.finish([1.6], 0) == Mode.A
    assert scorer.pending == 0


def test_short_turn_scripted_arc_is_independent_of_playback_length():
    session = Session()
    for expected in (Mode.B, Mode.C, Mode.A):
        turn = session.turn_id
        session.begin(turn, 0)
        session.finish(turn, "A brief tutor reply.", 0.5, None, 0.5)
        assert session.scorer.mode == expected
        assert session.finish(turn, "A duplicate.", 0.5, None, 0.5) is None
