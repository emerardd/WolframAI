"""
输入验证服务模块
提供用户输入验证功能
"""

import logging

from config import Settings

logger = logging.getLogger(__name__)


class ValidationError(Exception):
    """验证错误"""

    pass


def validate_query(query: str) -> str:
    """
    验证用户查询输入

    Args:
        query: 用户输入的查询文本

    Returns:
        清理后的查询文本

    Raises:
        ValidationError: 当输入不符合要求时
    """
    # 检查空输入
    if query is None:
        raise ValidationError("查询不能为空")
    if not isinstance(query, str):
        raise ValidationError("查询必须是文本")

    # 去除首尾空白
    query = query.strip()

    # 检查长度
    if len(query) < Settings.MIN_QUERY_LENGTH:
        raise ValidationError("请输入你的问题")

    if len(query) > Settings.MAX_QUERY_LENGTH:
        raise ValidationError(f"查询过长，请限制在 {Settings.MAX_QUERY_LENGTH} 个字符以内")

    logger.info(f"输入验证通过，查询长度: {len(query)}")
    return query


def safe_query(query: str) -> tuple[bool, str]:
    """
    安全验证查询（不抛出异常）

    Args:
        query: 用户输入的查询文本

    Returns:
        (是否有效, 清理后的查询或错误消息)
    """
    try:
        validated = validate_query(query)
        return True, validated
    except ValidationError as e:
        return False, str(e)
