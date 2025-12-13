"""
问题拆解服务模块
提供复杂问题拆解和答案整合功能
"""

import re
import logging
from config import Settings, get_deepseek_client

logger = logging.getLogger(__name__)

# 问题拆解的系统提示词
DECOMPOSE_SYSTEM_PROMPT = """你是一个问题分析专家。你的任务是将复杂问题拆解为Wolfram Alpha能回答的简单子问题。Wolfram Alpha擅长回答数学计算、科学事实、地理信息、日期和时间等具体问题。

请将用户问题拆解为2-5个独立的子问题，以便于Wolfram Alpha回答。每个子问题应该是清晰、具体、独立的。

输出格式要求：
1. 子问题一
2. 子问题二
...

只需要输出子问题列表，不要有任何其他说明或解释。"""

# 答案整合的系统提示词
COMBINE_SYSTEM_PROMPT = "你是一个信息整合专家。你的任务是根据提供的子问题和答案，生成一个综合性的、有条理的回答。你的回答应该完整解答用户的问题，并保持逻辑清晰、内容准确。"

# 直接回答的系统提示词
DIRECT_ANSWER_SYSTEM_PROMPT = "You are a helpful assistant that provides factual information. Answer the user's question with accurate information. If you don't know the answer, clearly state that you don't know."

# 答案优化的系统提示词
OPTIMIZE_SYSTEM_PROMPT = "You are a helpful assistant that explains complex information clearly."


def decompose_question(query: str) -> list[str]:
    """
    将复杂问题拆解为子问题列表
    
    Args:
        query: 用户查询（英文）
    
    Returns:
        子问题列表
    """
    client = get_deepseek_client()
    if client is None:
        return []
    
    try:
        logger.info("使用 DeepSeek 拆解问题")
        response = client.chat.completions.create(
            model=Settings.DEEPSEEK_MODEL,
            messages=[
                {"role": "system", "content": DECOMPOSE_SYSTEM_PROMPT},
                {"role": "user", "content": query}
            ],
            temperature=Settings.DECOMPOSE_TEMPERATURE,
            max_tokens=Settings.DECOMPOSE_MAX_TOKENS
        )
        
        sub_questions_text = response.choices[0].message.content.strip()
        logger.info(f"子问题列表: {sub_questions_text[:100] if sub_questions_text else ''}...")
        
        # 提取子问题列表
        sub_questions = []
        for line in sub_questions_text.split('\n'):
            line = line.strip()
            if re.match(r'^\d+\.', line):  # 匹配"1."，"2."等开头的行
                question = re.sub(r'^\d+\.\s*', '', line)  # 移除行首的序号
                if question:
                    sub_questions.append(question)
        
        if not sub_questions:
            # 可能 DeepSeek 没有按照预期格式输出，尝试直接分割文本
            sub_questions = [q.strip() for q in sub_questions_text.split('\n') if q.strip()]
        
        logger.info(f"提取的子问题数量: {len(sub_questions)}")
        return sub_questions
        
    except Exception as e:
        logger.error(f"问题拆解失败: {str(e)}")
        return []


def combine_answers(original_query: str, sub_answers: list[str]) -> str:
    """
    整合子问题的回答
    
    Args:
        original_query: 原始问题
        sub_answers: 子问题答案列表（格式：["问题 1: xxx\n回答: yyy", ...]）
    
    Returns:
        整合后的完整回答
    """
    client = get_deepseek_client()
    if client is None:
        return "\n\n".join(sub_answers)
    
    try:
        logger.info("整合所有子问题的回答")
        all_sub_answers = "\n\n".join(sub_answers)
        
        response = client.chat.completions.create(
            model=Settings.DEEPSEEK_MODEL,
            messages=[
                {"role": "system", "content": COMBINE_SYSTEM_PROMPT},
                {"role": "user", "content": f"原始问题: {original_query}\n\n以下是子问题和它们的回答：\n\n{all_sub_answers}\n\n请整合以上信息，给出原始问题的完整回答。"}
            ],
            temperature=Settings.DECOMPOSE_TEMPERATURE,
            max_tokens=Settings.COMBINE_MAX_TOKENS
        )
        
        combined_answer = response.choices[0].message.content.strip()
        logger.info(f"整合后的最终答案: {combined_answer[:50] if combined_answer else ''}...")
        return combined_answer
        
    except Exception as e:
        logger.error(f"答案整合失败: {str(e)}")
        return "\n\n".join(sub_answers)


def direct_answer(query: str) -> str:
    """
    使用 DeepSeek 直接回答问题（当 Wolfram Alpha 无法回答时的备选）
    
    Args:
        query: 用户查询（英文）
    
    Returns:
        回答文本
    """
    client = get_deepseek_client()
    if client is None:
        return "错误：未找到 DEEPSEEK_API_KEY，无法使用备选回答方式"
    
    try:
        logger.info("使用 DeepSeek 直接回答")
        response = client.chat.completions.create(
            model=Settings.DEEPSEEK_MODEL,
            messages=[
                {"role": "system", "content": DIRECT_ANSWER_SYSTEM_PROMPT},
                {"role": "user", "content": f"Please answer this question as accurately as possible: {query}"}
            ],
            temperature=Settings.DIRECT_ANSWER_TEMPERATURE,
            max_tokens=Settings.DIRECT_ANSWER_MAX_TOKENS
        )
        return response.choices[0].message.content.strip()
        
    except Exception as e:
        logger.error(f"直接回答失败: {str(e)}")
        return f"回答失败: {str(e)}"


def optimize_answer(result: str) -> str:
    """
    优化 Wolfram Alpha 的原始答案，使其更易理解
    
    Args:
        result: Wolfram Alpha 原始答案
    
    Returns:
        优化后的答案
    """
    client = get_deepseek_client()
    if client is None:
        return result
    
    try:
        logger.info("使用 DeepSeek 优化答案")
        response = client.chat.completions.create(
            model=Settings.DEEPSEEK_MODEL,
            messages=[
                {"role": "system", "content": OPTIMIZE_SYSTEM_PROMPT},
                {"role": "user", "content": f"将以下Wolfram Alpha的原始答案转换为更自然、易于理解的语言：\n{result}"}
            ],
            temperature=Settings.DECOMPOSE_TEMPERATURE,
            max_tokens=Settings.DECOMPOSE_MAX_TOKENS
        )
        optimized = response.choices[0].message.content.strip()
        logger.info(f"优化后的结果: {optimized[:50] if optimized else ''}...")
        return optimized
        
    except Exception as e:
        logger.error(f"结果优化失败: {str(e)}")
        return result
