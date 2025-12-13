"""
Wolfram Alpha 服务模块
提供知识查询功能
"""

import logging
from langchain_community.utilities import WolframAlphaAPIWrapper
from config import Settings, get_wolfram_client
from services.translation import translate_to_english, translate_to_chinese

logger = logging.getLogger(__name__)


def raw_query(query: str, enable_translation: bool = True, show_original: bool = True) -> str:
    """
    原始查询：直接调用 Wolfram Alpha 返回结果
    
    Args:
        query: 用户查询文本
        enable_translation: 是否启用翻译
        show_original: 是否在翻译结果中显示英文原文
    
    Returns:
        查询结果文本
    """
    logger.info(f"接收原始查询: {query}, 翻译开关: {enable_translation}")
    
    try:
        # 根据开关决定是否翻译
        if enable_translation:
            query_en = translate_to_english(query)
            logger.info(f"翻译后的查询: {query_en}")
        else:
            query_en = query
            logger.info(f"不进行翻译，直接使用原始查询: {query_en}")
        
        client = get_wolfram_client()
        res = client.query(query_en)
        
        # 尝试多种方式获取结果
        result = None
        
        # 方式1：使用 results 属性
        try:
            first_result = next(res.results, None)
            if first_result is not None:
                result = first_result.text
        except (AttributeError, StopIteration):
            pass
        
        # 方式2：遍历 pods 获取结果
        if result is None:
            try:
                for pod in res.pods:
                    if pod.title and 'result' in pod.title.lower():
                        for sub in pod.subpods:
                            if hasattr(sub, 'plaintext') and sub.plaintext:
                                result = sub.plaintext
                                break
                    if result:
                        break
                # 如果没找到 result pod，取第二个 pod（通常第一个是输入解释）
                if result is None and hasattr(res, 'pods'):
                    pods_list = list(res.pods)
                    if len(pods_list) > 1:
                        for sub in pods_list[1].subpods:
                            if hasattr(sub, 'plaintext') and sub.plaintext:
                                result = sub.plaintext
                                break
            except (AttributeError, TypeError):
                pass
        
        if result is None:
            return "未找到结果，请尝试重新表述问题"
        
        logger.info(f"Wolfram Alpha原始结果: {result[:50] if result else ''}...")
        
        # 根据开关决定是否将结果翻译回中文
        if enable_translation:
            translated = translate_to_chinese(result, show_original=show_original)
            logger.info(f"翻译回中文后的结果: {translated[:50] if translated else ''}...")
            return translated
        else:
            logger.info(f"不进行翻译，直接返回原始结果")
            return result
            
    except StopIteration:
        error_msg = "未找到结果，请尝试重新表述问题"
        logger.warning(error_msg)
        return error_msg
    except Exception as e:
        error_msg = f"查询失败: {str(e)}"
        logger.error(error_msg)
        return error_msg


def get_wolfram_wrapper() -> WolframAlphaAPIWrapper:
    """获取 LangChain 的 Wolfram Alpha 封装器"""
    app_id = Settings.WOLFRAM_ALPHA_APPID
    if not app_id:
        raise ValueError("错误：未找到 WOLFRAM_ALPHA_APPID 环境变量")
    
    logger.info("初始化 WolframAlphaAPIWrapper")
    return WolframAlphaAPIWrapper(wolfram_alpha_appid=app_id)


# Wolfram Alpha 无法回答问题时的短语
NO_ANSWER_PHRASES = [
    "wasn't able to answer",  # 最常见的响应
    "wasn't able to understand",
    "no result found",
]


def check_wolfram_failed(result: str) -> bool:
    """检查 Wolfram Alpha 是否无法回答问题"""
    result_lower = result.lower()
    return any(phrase in result_lower for phrase in NO_ANSWER_PHRASES)

