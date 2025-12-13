"""
翻译服务模块
提供中英文互译功能
"""

import re
import logging
from config import Settings, get_deepseek_client

logger = logging.getLogger(__name__)


def is_english_text(text: str) -> bool:
    """检测文本是否为英文"""
    if not text:
        return False
    english_char_ratio = len(re.findall(r'[a-zA-Z]', text)) / len(text)
    return english_char_ratio > Settings.ENGLISH_RATIO_THRESHOLD


def translate_to_english(text: str) -> str:
    """将中文翻译为英文"""
    # 检测是否已经是英文
    if is_english_text(text):
        logger.info("检测到输入已经是英文，跳过翻译")
        return text
    
    client = get_deepseek_client()
    if client is None:
        logger.warning("未找到 DEEPSEEK_API_KEY，将不进行翻译")
        return text
    
    try:
        logger.info(f"翻译中文到英文: {text[:30] if text else ''}...")
        response = client.chat.completions.create(
            model=Settings.DEEPSEEK_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "You are a translation assistant. Translate the Chinese text to English. Return only the translation without any additional text or explanation. No introduction or conclusion."
                },
                {"role": "user", "content": text}
            ],
            temperature=Settings.TRANSLATION_TEMPERATURE,
            max_tokens=Settings.TRANSLATION_MAX_TOKENS_EN
        )
        result = response.choices[0].message.content.strip()
        logger.info(f"翻译结果: {result[:30] if result else ''}...")
        return result
    except Exception as e:
        logger.error(f"翻译到英文失败: {str(e)}")
        return text


def translate_to_chinese(text: str, show_original: bool = True) -> str:
    """将英文翻译为中文
    
    Args:
        text: 英文文本
        show_original: 是否在翻译结果后附加英文原文
    
    Returns:
        翻译后的中文文本
    """
    # 检测是否已经是中文（低英文比例表示是中文）
    if not is_english_text(text):
        logger.info("检测到输入已经是中文，跳过翻译")
        return text
    
    client = get_deepseek_client()
    if client is None:
        return text
    
    try:
        response = client.chat.completions.create(
            model=Settings.DEEPSEEK_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "You are a translation assistant. Translate the English text to Chinese. Return only the translation without any additional text or explanation. No introduction or conclusion."
                },
                {"role": "user", "content": text}
            ],
            temperature=Settings.TRANSLATION_TEMPERATURE,
            max_tokens=Settings.TRANSLATION_MAX_TOKENS_ZH
        )
        translated = response.choices[0].message.content.strip()
        
        # 根据开关决定是否附加英文原文
        if show_original:
            result = f"{translated}\n\n📝 英文原文: {text}"
        else:
            result = translated
        return result
    except Exception as e:
        logger.error(f"翻译到中文失败: {str(e)}")
        return text
