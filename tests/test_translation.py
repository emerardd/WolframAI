"""
翻译服务单元测试
"""

import pytest
from unittest.mock import patch, MagicMock
from services.translation import is_english_text, translate_to_english, translate_to_chinese


class TestIsEnglishText:
    """is_english_text 函数测试"""
    
    def test_english_text_returns_true(self):
        """测试纯英文返回 True"""
        assert is_english_text("What is the mass of the sun?") is True
    
    def test_chinese_text_returns_false(self):
        """测试中文返回 False"""
        assert is_english_text("太阳的质量是多少？") is False
    
    def test_mixed_text_english_dominant(self):
        """测试英文占主导的混合文本"""
        # 超过 50% 英文字符
        assert is_english_text("Hello world 你好") is True
    
    def test_mixed_text_chinese_dominant(self):
        """测试中文占主导的混合文本"""
        # 低于 50% 英文字符
        assert is_english_text("你好世界 Hi") is False
    
    def test_empty_string_returns_false(self):
        """测试空字符串返回 False"""
        assert is_english_text("") is False
    
    def test_numbers_only(self):
        """测试纯数字"""
        assert is_english_text("12345") is False


class TestTranslateToEnglish:
    """translate_to_english 函数测试"""
    
    def test_english_text_not_translated(self):
        """测试英文文本跳过翻译"""
        result = translate_to_english("What is gravity?")
        assert result == "What is gravity?"
    
    @patch('services.translation.get_deepseek_client')
    def test_no_api_key_returns_original(self, mock_get_client):
        """测试无 API Key 时返回原文"""
        mock_get_client.return_value = None
        result = translate_to_english("测试文本")
        assert result == "测试文本"


class TestTranslateToChinese:
    """translate_to_chinese 函数测试"""
    
    @patch('services.translation.get_deepseek_client')
    def test_no_api_key_returns_original(self, mock_get_client):
        """测试无 API Key 时返回原文"""
        mock_get_client.return_value = None
        result = translate_to_chinese("Test text")
        assert result == "Test text"
