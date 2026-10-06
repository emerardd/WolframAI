"""Presentation only: all query decisions live in services.engine."""

import logging

import gradio as gr

from config import Settings
from services.validator import ValidationError

logger = logging.getLogger(__name__)


def create_interface(engine, settings: Settings, demo_mode: bool = False):
    with gr.Blocks(title="WolframAI · 可追溯计算问答", analytics_enabled=False) as app:
        gr.Markdown("# WolframAI\n用自然语言提问，查看计算结果、解释和查询依据。")
        if demo_mode:
            status = "**离线演示** · 使用固定示例数据，不调用 Wolfram 或 DeepSeek。"
        else:
            wolfram_status = "已配置" if settings.wolfram_app_id else "未配置，请填写 .env"
            model_status = (
                "已配置" if settings.deepseek_api_key else "未配置，仅支持英文 / 公式原始查询"
            )
            status = f"Wolfram：{wolfram_status} · DeepSeek：{model_status}"
        gr.Markdown(status)
        with gr.Row():
            with gr.Column(scale=2):
                question = gr.Textbox(
                    label="你的问题", placeholder="例如：x^2 的导数", lines=3, max_lines=8
                )
                mode = gr.Radio(
                    [("原始结果", "raw"), ("增强解释 / 问题拆解", "enhanced")],
                    value="raw",
                    label="查询方式",
                )
                enable_translation = gr.Checkbox(
                    value=demo_mode or bool(settings.deepseek_api_key), label="中文输入与中文回答"
                )
                show_original = gr.Checkbox(value=True, label="显示原始结果与子问题记录")
                fallback = gr.Checkbox(
                    value=False,
                    label="允许无计算结果时由 AI 直接回答",
                    info="仅增强模式生效，结果会标记为未经 Wolfram 验证",
                )
                submit = gr.Button("查询", variant="primary")
                gr.Examples(
                    examples=[
                        [q] for q in ("2 + 2", "derivative of x^2", "mass of the sun", "太阳的质量")
                    ],
                    inputs=question,
                )
            with gr.Column(scale=3):
                source = gr.Markdown("等待查询")
                answer = gr.Textbox(label="回答", lines=10, buttons=["copy"], interactive=False)
                warnings = gr.Textbox(label="处理提示", interactive=False)
                with gr.Accordion("查询依据", open=False):
                    original = gr.Textbox(label="Wolfram 原始结果", lines=10, interactive=False)
                with gr.Accordion("完整查询记录（JSON，可复制）", open=False):
                    record = gr.JSON(label="查询记录")

        def handle(question, mode, translate, show_original, fallback, progress=gr.Progress()):
            try:
                result = engine.query(
                    question,
                    mode,
                    translate,
                    fallback,
                    lambda value, desc: progress(value, desc=desc),
                )
                return (
                    f"**结果来源：{result.source}**",
                    result.answer,
                    "\n".join(result.warnings),
                    result.evidence_text()
                    if show_original
                    else "原始结果已隐藏；完整记录仍保留查询依据。",
                    result.to_dict(),
                )
            except ValidationError as exc:
                return "**输入无效**", str(exc), "", "", {}
            except Exception as exc:
                logger.error("Query handler failed (%s)", type(exc).__name__)
                return "**处理失败**", "查询处理失败，请稍后重试。", "", "", {}

        inputs = [question, mode, enable_translation, show_original, fallback]
        outputs = [source, answer, warnings, original, record]
        submit.click(handle, inputs, outputs, api_name="query", concurrency_id="queries")
        question.submit(handle, inputs, outputs, api_visibility="private", concurrency_id="queries")
        gr.Markdown(
            "AI 解释和整合可能出错，请核对原始数字、单位与日期。完整记录只保留在当前页面，不写入查询历史文件。"
        )
    return app.queue(default_concurrency_limit=2, max_size=20)
