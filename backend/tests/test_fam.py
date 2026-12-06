import numpy as np
import pytest

from app.fam import AssociationMatrix, scripted_scenario, sentences
from app.modes import Mode, ModeScorer


def test_scripted_acceptance_fixture():
    result = scripted_scenario()
    assert result["trained_weight"] == pytest.approx(0.29, abs=0.01)
    assert result["weights"][2][2] == pytest.approx(0.27, abs=0.01)
    assert result["on"]["mode"] == Mode.B
    assert result["off"]["mode"] == Mode.A


def test_short_turns_do_not_train_even_when_scoring_pools():
    fam = AssociationMatrix()
    fam.weights[2, 2] = 0.2
    previous = fam.weights.copy()
    scorer = ModeScorer(Mode.C)
    for scores in ([1], [], [0.5]):
        fam.update(np.ones(5), scores)
        scorer.finish(scores, 0)
    assert scorer.mode == Mode.A
    np.testing.assert_array_equal(fam.weights, previous)


def test_features_remember_concepts_and_count_terminal_punctuation():
    fam = AssociationMatrix()
    text = 'Sodium ions enter at 1.5 ms. Which ions enter?'
    assert len(sentences(text)) == 2
    glossary = ["ion", "sodium"]
    assert fam.features(text, 3, glossary)[-1] == 1
    assert fam.features(text, 3, glossary)[-1] == 0
