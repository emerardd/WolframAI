"""
问题拆解服务单元测试
"""

import pytest
from unittest.mock import patch, MagicMock
from services.decomposer import (
    decompose_question,
    combine_answers,
    direct_answer,
    optimize_answer
)


class TestDecomposeQuestion:
    """decompose_question 函数测试"""
    
    @patch('services.decomposer.get_deepseek_client')
    def test_no_api_key_returns_empty_list(self, mock_get_client):
        """测试无 API Key 时返回空列表"""
        mock_get_client.return_value = None
        
        result = decompose_question("复杂问题")
        
        assert result == []
    
    @patch('services.decomposer.get_deepseek_client')
    def test_decompose_returns_sub_questions(self, mock_get_client):
        """测试正确拆解问题为子问题列表"""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = """
1. What is the GDP of USA?
2. What is the population of USA?
3. What is the GDP growth rate?
"""
        mock_client.chat.completions.create.return_value = mock_response
        mock_get_client.return_value = mock_client
        
        result = decompose_question("Compare GDP and population")
        
        assert len(result) == 3
        assert "What is the GDP of USA?" in result
    
    @patch('services.decomposer.get_deepseek_client')
    def test_decompose_handles_api_error(self, mock_get_client):
        """测试 API 错误处理"""
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = Exception("API Error")
        mock_get_client.return_value = mock_client
        
        result = decompose_question("问题")
        
        assert result == []


class TestCombineAnswers:
    """combine_answers 函数测试"""
    
    @patch('services.decomposer.get_deepseek_client')
    def test_no_api_key_returns_joined_answers(self, mock_get_client):
        """测试无 API Key 时返回简单拼接的答案"""
        mock_get_client.return_value = None
        
        sub_answers = ["问题 1: Q1\n回答: A1", "问题 2: Q2\n回答: A2"]
        result = combine_answers("原始问题", sub_answers)
        
        assert "问题 1: Q1" in result
        assert "问题 2: Q2" in result
    
    @patch('services.decomposer.get_deepseek_client')
    def test_combine_returns_integrated_answer(self, mock_get_client):
        """测试正确整合答案"""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "整合后的综合答案"
        mock_client.chat.completions.create.return_value = mock_response
        mock_get_client.return_value = mock_client
        
        result = combine_answers("问题", ["答案1", "答案2"])
        
        assert result == "整合后的综合答案"


class TestDirectAnswer:
    """direct_answer 函数测试"""
    
    @patch('services.decomposer.get_deepseek_client')
    def test_no_api_key_returns_error_message(self, mock_get_client):
        """测试无 API Key 时返回错误信息"""
        mock_get_client.return_value = None
        
        result = direct_answer("问题")
        
        assert "DEEPSEEK_API_KEY" in result
    
    @patch('services.decomposer.get_deepseek_client')
    def test_returns_ai_answer(self, mock_get_client):
        """测试返回 AI 回答"""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "AI 的直接回答"
        mock_client.chat.completions.create.return_value = mock_response
        mock_get_client.return_value = mock_client
        
        result = direct_answer("问题")
        
        assert result == "AI 的直接回答"


class TestOptimizeAnswer:
    """optimize_answer 函数测试"""
    
    @patch('services.decomposer.get_deepseek_client')
    def test_no_api_key_returns_original(self, mock_get_client):
        """测试无 API Key 时返回原文"""
        mock_get_client.return_value = None
        
        result = optimize_answer("原始答案")
        
        assert result == "原始答案"
    
    @patch('services.decomposer.get_deepseek_client')
    def test_returns_optimized_answer(self, mock_get_client):
        """测试返回优化后的答案"""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.choices = [MagicMock()]
        mock_response.choices[0].message.content = "优化后的答案"
        mock_client.chat.completions.create.return_value = mock_response
        mock_get_client.return_value = mock_client
        
        result = optimize_answer("原始答案")
        
        assert result == "优化后的答案"
    
    @patch('services.decomposer.get_deepseek_client')
    def test_handles_api_error(self, mock_get_client):
        """测试 API 错误时返回原文"""
        mock_client = MagicMock()
        mock_client.chat.completions.create.side_effect = Exception("API Error")
        mock_get_client.return_value = mock_client
        
        result = optimize_answer("原始答案")
        
        assert result == "原始答案"
