"""
Gradio 界面模块
提供 Web 交互界面
"""

import logging
import gradio as gr
from services.wolfram import raw_query, get_wolfram_wrapper, check_wolfram_failed
from services.translation import translate_to_english, translate_to_chinese
from services.decomposer import (
    decompose_question,
    combine_answers,
    direct_answer,
    optimize_answer
)
from services.validator import safe_query
from config import get_deepseek_client

logger = logging.getLogger(__name__)


def create_interface():
    """创建 Gradio 交互界面"""
    
    with gr.Blocks() as demo:
        gr.Markdown("## Wolfram Alpha 知识引擎问答系统")
        
        # 添加翻译设置
        with gr.Row():
            enable_translation = gr.Checkbox(
                label="启用中英文自动翻译",
                value=True,
                info="打开后可使用中文输入问题并获得中文回答，关闭后需使用英文"
            )
            show_original = gr.Checkbox(
                label="显示英文原文",
                value=True,
                info="启用翻译时，在中文回答后附加英文原文"
            )
            translation_status = gr.Markdown("✅ 已启用翻译：可以使用中文提问（显示原文）")
        
        def update_translation_status(enabled, show_orig):
            if enabled:
                orig_status = "显示原文" if show_orig else "不显示原文"
                return f"✅ 已启用翻译：可以使用中文提问（{orig_status}）"
            else:
                return "❗ 已关闭翻译：请使用英文提问，回答将保持英文原文"
        
        enable_translation.change(
            update_translation_status,
            inputs=[enable_translation, show_original],
            outputs=translation_status
        )
        show_original.change(
            update_translation_status,
            inputs=[enable_translation, show_original],
            outputs=translation_status
        )
        
        def raw_query_handler(query: str, enable_trans: bool, show_orig: bool, progress=gr.Progress()) -> str:
            """原始查询处理（带进度显示）"""
            # 输入验证
            is_valid, result = safe_query(query)
            if not is_valid:
                return result
            
            progress(0.2, desc="正在处理查询...")
            result = raw_query(result, enable_trans, show_orig)
            progress(1.0, desc="查询完成")
            return result
        
        def enhanced_query_handler(query: str, enable_trans: bool, show_orig: bool, progress=gr.Progress()) -> str:
            """增强查询处理（带进度显示）"""
            # 输入验证
            is_valid, validated_query = safe_query(query)
            if not is_valid:
                return validated_query
            
            logger.info(f"接收增强查询: {validated_query}, 翻译开关: {enable_trans}, 显示原文: {show_orig}")
            
            try:
                progress(0.1, desc="正在初始化...")
                wolfram = get_wolfram_wrapper()
                
                # 根据开关决定是否翻译
                progress(0.2, desc="正在处理语言...")
                if enable_trans:
                    query_en = translate_to_english(validated_query)
                    logger.info(f"翻译后的查询: {query_en}")
                else:
                    query_en = validated_query
                    logger.info(f"不进行翻译，直接使用原始查询: {query_en}")
                
                # 尝试直接使用 Wolfram Alpha 回答
                progress(0.3, desc="正在查询 Wolfram Alpha...")
                logger.info("发送查询到 Wolfram Alpha")
                direct_result = wolfram.run(query_en)
                logger.info(f"Wolfram Alpha 直接结果: {direct_result[:50]}...")
                
                # 检查 Wolfram Alpha 是否无法回答问题
                wolfram_failed = check_wolfram_failed(direct_result)
                
                # 如果 Wolfram Alpha 能直接回答，就使用其结果
                if not wolfram_failed:
                    logger.info("Wolfram Alpha 能直接回答问题")
                    result = direct_result
                else:
                    # 如果 Wolfram Alpha 无法直接回答，使用问题拆解策略
                    logger.info("Wolfram Alpha 无法直接回答，开始问题拆解策略")
                    
                    if get_deepseek_client() is None:
                        return "错误：Wolfram Alpha 无法回答此问题，且未配置 DeepSeek API，无法使用问题拆解策略。"
                    
                    # 步骤1：拆解问题
                    progress(0.4, desc="正在拆解问题...")
                    sub_questions = decompose_question(query_en)
                    
                    if not sub_questions:
                        # 如果子问题为空，使用备用回答方式
                        progress(0.6, desc="正在使用 AI 回答...")
                        logger.info("未能成功拆解问题，使用 DeepSeek 直接回答")
                        result = f"[DeepSeek直接回答] {direct_answer(query_en)}"
                    else:
                        # 步骤2：逐个向 Wolfram Alpha 提问并收集回答
                        progress(0.5, desc="正在查询子问题...")
                        logger.info("向 Wolfram Alpha 提交子问题")
                        sub_answers = []
                        
                        for i, sub_q in enumerate(sub_questions):
                            progress(0.5 + (0.3 * (i + 1) / len(sub_questions)), 
                                    desc=f"正在处理子问题 {i+1}/{len(sub_questions)}...")
                            logger.info(f"提交子问题 {i+1}/{len(sub_questions)}: {sub_q}")
                            try:
                                sub_answer = wolfram.run(sub_q)
                                sub_answers.append(f"问题 {i+1}: {sub_q}\n回答: {sub_answer}")
                                logger.info(f"得到子问题 {i+1} 的回答: {sub_answer[:50]}...")
                            except Exception as e:
                                error = f"无法回答: {str(e)}"
                                sub_answers.append(f"问题 {i+1}: {sub_q}\n回答: {error}")
                                logger.error(f"子问题 {i+1} 查询失败: {error}")
                        
                        # 步骤3：整合子问题的回答
                        progress(0.85, desc="正在整合答案...")
                        combined_answer = combine_answers(query_en, sub_answers)
                        result = f"[问题拆解回答]\n{combined_answer}"
                
                # 使用 DeepSeek 优化 Wolfram Alpha 的原始答案（仅对英文直接结果）
                is_decomposed = result.startswith('[问题拆解回答]') or result.startswith('[DeepSeek直接回答]')
                
                if not is_decomposed:
                    progress(0.9, desc="正在优化答案...")
                    result = optimize_answer(result)
                
                # 根据开关决定是否将结果翻译回中文
                progress(0.95, desc="正在处理结果...")
                if enable_trans:
                    # 问题拆解和直接回答的结果已经是中文，不需要翻译
                    if is_decomposed:
                        logger.info(f"问题拆解/直接回答结果已是中文，无需翻译")
                        progress(1.0, desc="查询完成")
                        return result
                    else:
                        # 只有 Wolfram 直接结果需要翻译
                        translated = translate_to_chinese(result, show_original=show_orig)
                        logger.info(f"最终返回结果: {translated[:50]}...")
                        progress(1.0, desc="查询完成")
                        return translated
                else:
                    logger.info(f"不进行翻译，直接返回英文结果")
                    progress(1.0, desc="查询完成")
                    return result
                    
            except Exception as e:
                error_msg = f"查询失败: {str(e)}"
                logger.error(error_msg)
                return error_msg
        
        with gr.Tab("原始查询"):
            input1 = gr.Textbox(label="输入问题（如：太阳的质量）", placeholder="在此输入你的问题...")
            output1 = gr.Textbox(label="原始答案")
            btn1 = gr.Button("查询", variant="primary")
            btn1.click(
                fn=raw_query_handler,
                inputs=[input1, enable_translation, show_original],
                outputs=output1
            )
            # 示例区域
            with gr.Accordion("示例问题", open=True):
                gr.Examples(
                    examples=[
                        ["地球到月球的距离"],
                        ["太阳的质量"],
                        ["y = x^2 的导数"],
                        ["法国总统的年龄"]
                    ],
                    inputs=input1,
                    label="中文示例"
                )
                gr.Examples(
                    examples=[
                        ["distance between Earth and Moon"],
                        ["mass of the sun"],
                        ["derivative of y = x^2"],
                        ["age of French president"]
                    ],
                    inputs=input1,
                    label="英文示例"
                )
        
        with gr.Tab("增强查询"):
            input2 = gr.Textbox(label="输入复杂问题（如：比较GDP和人口增长的关系）", placeholder="在此输入你的问题...")
            output2 = gr.Textbox(label="优化后的答案")
            btn2 = gr.Button("增强查询", variant="primary")
            btn2.click(
                fn=enhanced_query_handler,
                inputs=[input2, enable_translation, show_original],
                outputs=output2
            )
            # 示例区域
            with gr.Accordion("示例问题", open=True):
                gr.Examples(
                    examples=[
                        ["比较GDP和人口增长的关系"],
                        ["全球最大的5个国家的面积和人口"],
                        ["比较地球和火星的大小和质量"],
                        ["COVID-19相关的死亡率和传播率"]
                    ],
                    inputs=input2,
                    label="中文示例（复杂问题）"
                )
                gr.Examples(
                    examples=[
                        ["Compare GDP and population growth"],
                        ["Area and population of 5 largest countries"],
                        ["Compare size and mass of Earth and Mars"],
                        ["COVID-19 death rate and transmission rate"]
                    ],
                    inputs=input2,
                    label="英文示例（复杂问题）"
                )
    
    return demo
