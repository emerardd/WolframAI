"""UI-independent query orchestration with typed results and explicit fallback."""

from dataclasses import asdict, dataclass, field
from typing import Callable

from config import Settings
from services.decomposer import combine_answers, decompose_question, direct_answer, optimize_answer
from services.llm import LanguageModel, ModelError
from services.translation import translate_to_chinese, translate_to_english
from services.validator import validate_query
from services.wolfram import Evidence, WolframClient


@dataclass
class QueryResult:
    question: str
    answer: str = ""
    source: str = "无结果"
    translated_query: str = ""
    evidence: list[Evidence] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    def evidence_text(self) -> str:
        sections = []
        number = 0
        for item in self.evidence:
            if item.status == "ok":
                number += 1
                label = f"[{number}]"
            else:
                label = f"[{item.status}]"
            pods = "\n\n".join(f"{pod.title}\n{pod.text}" for pod in item.pods)
            sections.append(f"{label} {item.query}\n{pods or item.message}")
        return "\n\n---\n\n".join(sections)


class QueryEngine:
    def __init__(self, wolfram: WolframClient, model: LanguageModel, settings: Settings):
        self.wolfram = wolfram
        self.model = model
        self.settings = settings

    def query(
        self,
        question: str,
        mode: str = "raw",
        enable_translation: bool = True,
        allow_ai_fallback: bool = False,
        progress: Callable | None = None,
    ) -> QueryResult:
        question = validate_query(question)
        if mode not in {"raw", "enhanced"}:
            raise ValueError("未知查询模式")
        result = QueryResult(question)
        language = "Simplified Chinese" if enable_translation else "English"
        notify = progress or (lambda *_: None)
        notify(0.1, "正在处理问题语言")
        try:
            query = translate_to_english(question, self.model) if enable_translation else question
        except ModelError as exc:
            result.answer = str(exc)
            result.source = "翻译失败"
            return result
        result.translated_query = query
        notify(0.25, "正在查询 Wolfram Alpha")
        direct = self.wolfram.query(query)
        result.evidence.append(direct)
        if direct.status == "error":
            result.answer = direct.message
            result.source = "查询失败"
            return result
        if direct.status == "ok":
            result.source = "Wolfram Alpha"
            result.answer = direct.answer
            if mode == "enhanced" and self.model.available:
                notify(0.85, "正在解释计算结果")
                try:
                    result.answer = optimize_answer(direct.answer, self.model, language)
                    result.source = "Wolfram Alpha · AI 解释"
                except ModelError as exc:
                    result.warnings.append(f"解释失败，保留原始结果：{exc}")
                    self._translate(result, enable_translation)
            else:
                self._translate(result, enable_translation)
            notify(1.0, "查询完成")
            return result

        result.answer = direct.message
        if mode == "raw":
            return result
        if not self.model.available:
            result.warnings.append("增强查询需要 DEEPSEEK_API_KEY；已保留 Wolfram 查询记录。")
            return result
        notify(0.4, "正在拆解为独立子问题")
        try:
            questions = decompose_question(query, self.model, self.settings.max_subquestions)
        except ModelError as exc:
            result.warnings.append(f"拆解失败：{exc}")
            questions = []
        successful = []
        for i, subquery in enumerate(questions):
            notify(
                0.45 + 0.3 * (i + 1) / len(questions), f"正在查询子问题 {i + 1}/{len(questions)}"
            )
            item = self.wolfram.query(subquery)
            result.evidence.append(item)
            if item.status == "ok":
                successful.append(item)
            else:
                result.warnings.append(f"子问题 {i + 1} 未获得答案：{item.message}")
        if successful:
            notify(0.85, "正在整合有来源的结果")
            try:
                result.answer = combine_answers(question, successful, self.model, language)
                result.source = "Wolfram Alpha 子问题 · AI 整合"
            except ModelError as exc:
                result.answer = "\n\n".join(
                    f"[{i}] {item.query}\n{item.answer}" for i, item in enumerate(successful, 1)
                )
                result.source = "Wolfram Alpha 子问题"
                result.warnings.append(f"整合失败，保留子问题结果：{exc}")
            if len(successful) < len(questions):
                result.warnings.append("只获得了部分子问题的结果，综合回答可能不完整。")
        elif allow_ai_fallback:
            try:
                result.answer = direct_answer(question, self.model, language)
                result.source = "AI 直接回答 · 未经 Wolfram 验证"
                result.warnings.append("本回答来自语言模型，未获得 Wolfram 计算或检索结果。")
            except ModelError as exc:
                result.warnings.append(f"AI 回答失败：{exc}")
        notify(1.0, "查询完成")
        return result

    def _translate(self, result: QueryResult, enabled: bool):
        if not enabled:
            return
        if not self.model.available:
            result.warnings.append("未配置 DeepSeek，保留英文原始结果。")
            return
        try:
            result.answer = translate_to_chinese(result.answer, self.model)
        except ModelError as exc:
            result.warnings.append(f"答案翻译失败，保留原始结果：{exc}")
