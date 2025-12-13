"""
Wolfram Alpha 服务单元测试
"""

import pytest
from unittest.mock import patch, MagicMock
from services.wolfram import raw_query, get_wolfram_wrapper, check_wolfram_failed


class TestCheckWolframFailed:
    """check_wolfram_failed 函数测试"""
    
    def test_able_to_answer_returns_false(self):
        """测试 Wolfram Alpha 能回答时返回 False"""
        result = "The mass of the Sun is approximately 1.989 × 10^30 kg"
        assert check_wolfram_failed(result) is False
    
    def test_unable_to_answer_returns_true(self):
        """测试明确表示无法回答时返回 True"""
        unable_phrases = [
            "Wolfram Alpha wasn't able to answer it",
            "Sorry, Wolfram wasn't able to understand your query",
            "No result found for this query"
        ]
        for phrase in unable_phrases:
            assert check_wolfram_failed(phrase) is True, f"Failed for: {phrase}"
    
    def test_partial_match_returns_true(self):
        """测试部分匹配也返回 True"""
        result = "Sorry, Wolfram Alpha wasn't able to answer it. Try rephrasing."
        assert check_wolfram_failed(result) is True


class TestRawQuery:
    """raw_query 函数测试"""
    
    @patch('services.wolfram.get_wolfram_client')
    @patch('services.wolfram.translate_to_english')
    @patch('services.wolfram.translate_to_chinese')
    def test_query_with_translation(self, mock_to_chinese, mock_to_english, mock_get_client):
        """测试启用翻译的查询流程"""
        # 设置 mock
        mock_to_english.return_value = "mass of sun"
        mock_to_chinese.return_value = "太阳的质量是..."
        
        mock_client = MagicMock()
        mock_result = MagicMock()
        mock_result.results = iter([MagicMock(text="1.989 × 10^30 kg")])
        mock_client.query.return_value = mock_result
        mock_get_client.return_value = mock_client
        
        result = raw_query("太阳的质量", enable_translation=True)
        
        mock_to_english.assert_called_once_with("太阳的质量")
        mock_client.query.assert_called_once_with("mass of sun")
        mock_to_chinese.assert_called_once()
        assert "太阳的质量是..." in result
    
    @patch('services.wolfram.get_wolfram_client')
    def test_query_without_translation(self, mock_get_client):
        """测试禁用翻译的查询流程"""
        mock_client = MagicMock()
        mock_result = MagicMock()
        mock_result.results = iter([MagicMock(text="1.989 × 10^30 kg")])
        mock_client.query.return_value = mock_result
        mock_get_client.return_value = mock_client
        
        result = raw_query("mass of sun", enable_translation=False)
        
        mock_client.query.assert_called_once_with("mass of sun")
        assert "1.989 × 10^30 kg" in result
    
    @patch('services.wolfram.get_wolfram_client')
    def test_query_no_result(self, mock_get_client):
        """测试无结果时的处理"""
        mock_client = MagicMock()
        mock_result = MagicMock()
        mock_result.results = iter([])
        mock_result.pods = iter([])
        mock_client.query.return_value = mock_result
        mock_get_client.return_value = mock_client
        
        result = raw_query("invalid query", enable_translation=False)
        
        assert "未找到结果" in result


class TestGetWolframWrapper:
    """get_wolfram_wrapper 函数测试"""
    
    @patch('services.wolfram.Settings')
    def test_raises_error_without_appid(self, mock_settings):
        """测试无 APPID 时抛出错误"""
        mock_settings.WOLFRAM_ALPHA_APPID = None
        
        with pytest.raises(ValueError, match="WOLFRAM_ALPHA_APPID"):
            get_wolfram_wrapper()
    
    @patch('services.wolfram.Settings')
    @patch('services.wolfram.WolframAlphaAPIWrapper')
    def test_returns_wrapper_with_appid(self, mock_wrapper_class, mock_settings):
        """测试有 APPID 时返回 wrapper"""
        mock_settings.WOLFRAM_ALPHA_APPID = "test_appid"
        mock_wrapper = MagicMock()
        mock_wrapper_class.return_value = mock_wrapper
        
        result = get_wolfram_wrapper()
        
        mock_wrapper_class.assert_called_once_with(wolfram_alpha_appid="test_appid")
        assert result == mock_wrapper
