import json
from unittest.mock import Mock

import pytest

from config import Settings
from services.engine import QueryEngine
from services.llm import ModelError
from services.validator import ValidationError
from services.wolfram import Evidence, Pod


def make_engine(results, available=True, replies=()):
    wolfram = Mock()
    wolfram.query.side_effect = results
    model = Mock(available=available)
    model.complete.side_effect = replies
    return QueryEngine(wolfram, model, Settings())


def success(query="x", value="4"):
    return Evidence(query, "ok", (Pod("Result", value, True),))


def test_raw_query_has_no_unnecessary_model_calls():
    engine = make_engine([success()], replies=[])
    result = engine.query("2 + 2", enable_translation=False)
    assert result.source == "Wolfram Alpha"
    engine.model.complete.assert_not_called()
    assert result.to_dict()["evidence"][0]["status"] == "ok"


def test_input_validation_precedes_network():
    engine = make_engine([])
    with pytest.raises(ValidationError):
        engine.query(" ")
    engine.wolfram.query.assert_not_called()


def test_chinese_translation_failure_stops_query():
    engine = make_engine([], available=False)
    result = engine.query("太阳质量")
    assert result.source == "翻译失败"
    engine.wolfram.query.assert_not_called()


def test_english_only_mode_controls_explanation_language():
    engine = make_engine([success()], replies=["Four"])
    result = engine.query("2 + 2", "enhanced", False)
    assert result.answer == "Four"
    assert "English" in engine.model.complete.call_args.args[0]


def test_explanation_failure_preserves_wolfram_result():
    engine = make_engine([success()], replies=[ModelError("timeout")])
    result = engine.query("x", "enhanced", False)
    assert result.answer == "Result\n4"
    assert result.warnings


def test_transport_error_never_triggers_decomposition_or_fallback():
    engine = make_engine([Evidence("x", "error", message="timeout")])
    result = engine.query("x", "enhanced", False, True)
    assert result.source == "查询失败"
    engine.model.complete.assert_not_called()


def test_only_successful_subanswers_enter_synthesis():
    engine = make_engine(
        [
            Evidence("x", "no_result"),
            success("a"),
            Evidence("b", "error", message="private failure"),
        ],
        replies=['["a", "b"]', "4 [1]"],
    )
    result = engine.query("compare", "enhanced", False)
    data = json.loads(engine.model.complete.call_args.args[1])
    assert len(data["evidence"]) == 1
    assert "private failure" not in engine.model.complete.call_args.args[1]
    assert len(result.evidence) == 3
    assert "[1] a" in result.evidence_text()
    assert any("不完整" in warning for warning in result.warnings)


@pytest.mark.parametrize("allow", [False, True])
def test_unverified_fallback_requires_opt_in(allow):
    engine = make_engine(
        [Evidence("x", "no_result")], replies=[ModelError("invalid JSON"), "AI answer"]
    )
    result = engine.query("x", "enhanced", False, allow)
    if allow:
        assert "未经 Wolfram 验证" in result.source
        assert result.answer == "AI answer"
    else:
        assert result.source == "无结果"
        assert engine.model.complete.call_count == 1


def test_synthesis_failure_keeps_numbered_evidence():
    engine = make_engine(
        [Evidence("x", "no_result"), success("a")], replies=['["a"]', ModelError("timeout")]
    )
    result = engine.query("x", "enhanced", False)
    assert result.source == "Wolfram Alpha 子问题"
    assert "[1] a" in result.answer


def test_answer_translation_failure_preserves_original():
    engine = make_engine([success(value="100 kg")], replies=[ModelError("timeout")])
    result = engine.query("mass", "raw", True)
    assert "100 kg" in result.answer
    assert result.warnings


def test_english_query_works_without_deepseek():
    engine = make_engine([success()], available=False)
    assert engine.query("2 + 2", enable_translation=False).answer == "Result\n4"
