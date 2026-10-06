from services.demo import DemoEngine


def test_demo_is_labeled_and_has_original_record():
    result = DemoEngine().query("太阳的质量")
    assert result.source == "固定演示数据"
    assert "示例值" in result.answer
    assert result.evidence


def test_demo_does_not_answer_arbitrary_questions():
    assert not DemoEngine().query("unknown question").evidence
