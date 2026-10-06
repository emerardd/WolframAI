from unittest.mock import Mock

import pytest

from services.llm import ModelError
from services.translation import contains_chinese, translate_to_chinese, translate_to_english


@pytest.mark.parametrize("query", ["2 + 2", "x^2", "12345", "What is gravity?"])
def test_formulas_and_english_skip_translation(query):
    model = Mock()
    assert translate_to_english(query, model) == query
    model.complete.assert_not_called()


def test_mixed_query_is_translated_even_when_english_dominates():
    model = Mock(available=True)
    model.complete.return_value = "China GDP in 2020"
    assert translate_to_english("China GDP in 2020 是多少", model) == "China GDP in 2020"
    model.complete.assert_called_once()


def test_missing_key_for_chinese_is_explicit():
    with pytest.raises(ModelError, match="DEEPSEEK_API_KEY"):
        translate_to_english("太阳质量", Mock(available=False))


def test_short_english_units_are_translated():
    model = Mock()
    model.complete.return_value = "100 千克"
    assert translate_to_chinese("100 kg", model) == "100 千克"


def test_chinese_detection():
    assert contains_chinese("GDP 是多少")
    assert not contains_chinese("GDP 2020")
