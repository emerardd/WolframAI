import json
from unittest.mock import Mock

import pytest

from services.decomposer import combine_answers, decompose_question
from services.llm import ModelError
from services.wolfram import Evidence, Pod


def test_deduplicates_and_trims_questions():
    model = Mock()
    model.complete.return_value = '[" mass of Earth ", "Mass of Earth", "mass of Mars"]'
    assert decompose_question("compare", model) == ["mass of Earth", "mass of Mars"]


@pytest.mark.parametrize(
    "text",
    [
        "not json",
        "{}",
        "[]",
        "[null]",
        "[42]",
        '[""]',
        json.dumps(["x"] * 6),
        json.dumps(["x" * 1001]),
    ],
)
def test_rejects_invalid_or_unbounded_decomposition(text):
    model = Mock()
    model.complete.return_value = text
    with pytest.raises(ModelError):
        decompose_question("x", model)


def test_combination_assigns_reference_ids_and_language():
    model = Mock()
    combine_answers("mass", [Evidence("sun", "ok", (Pod("Result", "10 kg"),))], model, "English")
    system, text = model.complete.call_args.args
    assert "English" in system and "ONLY" in system
    assert json.loads(text)["evidence"][0]["id"] == 1
