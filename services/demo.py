"""Fixed illustrative fixtures, never represented as live API responses."""

from services.engine import QueryResult
from services.validator import validate_query
from services.wolfram import Evidence, Pod

DEMO_QUERIES = {
    "2 + 2": ("4", "4"),
    "derivative of x^2": ("2 x", "2 x"),
    "mass of the sun": (
        "1.9885 × 10^30 kg (illustrative value)",
        "太阳质量约 1.9885 × 10^30 kg（示例值）",
    ),
}
ALIASES = {"太阳的质量": "mass of the sun", "x^2 的导数": "derivative of x^2"}


class DemoEngine:
    def query(
        self,
        question: str,
        mode="raw",
        enable_translation=True,
        allow_ai_fallback=False,
        progress=None,
    ):
        question = validate_query(question)
        key = ALIASES.get(question, question.lower())
        if key not in DEMO_QUERIES:
            return QueryResult(question, "演示模式只支持页面上的示例问题。", "固定演示数据")
        english, chinese = DEMO_QUERIES[key]
        result = QueryResult(
            question,
            chinese if enable_translation else english,
            "固定演示数据",
            key,
            [Evidence(key, "ok", (Pod("Result (demo)", english, True),))],
            ["当前为离线演示，结果不是实时 API 返回；增强模式也使用相同固定数据。"],
        )
        if progress:
            progress(1.0, "演示完成")
        return result
