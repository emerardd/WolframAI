import json
from unittest.mock import Mock

import pytest

from services.decomposer import combine_answers, decompose_question
from services.llm import ModelError
from services.wolfram import Evidence, Pod


def test_deduplicates_trimmed_questions_but_preserves_unit_case():
    model = Mock()
    model.complete.return_value = json.dumps(
        [" convert 1 mW to W ", "convert 1 MW to W", "convert 1 mW to W"]
    )
    assert decompose_question("compare", model) == ["convert 1 mW to W", "convert 1 MW to W"]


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
