"""
输入验证服务单元测试
"""

import pytest
from services.validator import validate_query, safe_query, ValidationError
from config import Settings


class TestValidateQuery:
    """validate_query 函数测试"""
    
    def test_valid_query(self):
        """测试有效查询"""
        result = validate_query("太阳的质量是多少？")
        assert result == "太阳的质量是多少？"
    
    def test_strips_whitespace(self):
        """测试去除首尾空白"""
        result = validate_query("  地球的半径  ")
        assert result == "地球的半径"
    
    def test_empty_string_raises_error(self):
        """测试空字符串抛出错误"""
        with pytest.raises(ValidationError, match="请输入你的问题"):
            validate_query("")
    
    def test_whitespace_only_raises_error(self):
        """测试仅空白字符抛出错误"""
        with pytest.raises(ValidationError, match="请输入你的问题"):
            validate_query("   ")
    
    def test_none_raises_error(self):
        """测试 None 抛出错误"""
        with pytest.raises(ValidationError, match="查询不能为空"):
            validate_query(None)
    
    def test_too_long_query_raises_error(self):
        """测试过长查询抛出错误"""
        long_query = "a" * (Settings.MAX_QUERY_LENGTH + 1)
        with pytest.raises(ValidationError, match="查询过长"):
            validate_query(long_query)
    
    def test_max_length_query_passes(self):
        """测试最大长度查询通过"""
        max_query = "a" * Settings.MAX_QUERY_LENGTH
        result = validate_query(max_query)
        assert len(result) == Settings.MAX_QUERY_LENGTH


class TestSafeQuery:
    """safe_query 函数测试"""
    
    def test_valid_query_returns_true(self):
        """测试有效查询返回 True"""
        is_valid, result = safe_query("什么是光速？")
        assert is_valid is True
        assert result == "什么是光速？"
    
    def test_invalid_query_returns_false(self):
        """测试无效查询返回 False"""
        is_valid, result = safe_query("")
        assert is_valid is False
        assert "请输入你的问题" in result
    
    def test_none_returns_false(self):
        """测试 None 返回 False"""
        is_valid, result = safe_query(None)
        assert is_valid is False
        assert "查询不能为空" in result
