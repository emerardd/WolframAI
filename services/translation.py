"""Translate only when needed; math expressions bypass the model."""

import re

from services.llm import LanguageModel, ModelError


def contains_chinese(text: str) -> bool:
    return bool(re.search(r"[\u3400-\u9fff\U00020000-\U0002ffff]", text))


def translate_to_english(text: str, model: LanguageModel) -> str:
    if not contains_chinese(text):
        return text
    if not model.available:
        raise ModelError("中文查询需要 DEEPSEEK_API_KEY；也可以关闭翻译并用英文或公式提问。")
    return model.complete(
        "Translate the query to English for Wolfram Alpha. Preserve numbers, units, "
        "formulas and constraints. Return only the translation.",
        text,
    )


def translate_to_chinese(text: str, model: LanguageModel) -> str:
    if not re.search(r"[a-zA-Z]", text) or contains_chinese(text):
        return text
    return model.complete(
        "Translate the answer to Simplified Chinese. Preserve every number, unit, "
        "formula and uncertainty. Return only the translation.",
        text,
    )
