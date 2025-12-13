"""
配置管理模块
集中管理所有配置项和 API 客户端单例
"""

import os
from pathlib import Path
from dotenv import load_dotenv
import openai
import wolframalpha
import logging

# 加载环境变量
load_dotenv()

# 日志配置 - 使用项目根目录作为基准
PROJECT_ROOT = Path(__file__).parent
LOG_FILE_PATH = PROJECT_ROOT / "wolfram_app.log"

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(LOG_FILE_PATH, encoding='utf-8'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)
logger.info("环境变量已加载")

# API 客户端单例
_deepseek_client = None
_wolfram_client = None


class Settings:
    """应用配置"""
    
    # DeepSeek API 配置
    DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
    DEEPSEEK_BASE_URL = "https://api.deepseek.com/v1"
    DEEPSEEK_MODEL = "deepseek-chat"
    
    # Wolfram Alpha API 配置
    WOLFRAM_ALPHA_APPID = os.getenv("WOLFRAM_ALPHA_APPID")
    
    # 翻译配置
    TRANSLATION_TEMPERATURE = 0.1
    TRANSLATION_MAX_TOKENS_EN = 256
    TRANSLATION_MAX_TOKENS_ZH = 512
    SHOW_ORIGINAL_TEXT = True  # 默认显示英文原文
    
    # 问题拆解配置
    DECOMPOSE_TEMPERATURE = 0.3
    DECOMPOSE_MAX_TOKENS = 512
    COMBINE_MAX_TOKENS = 1024
    
    # 直接回答与优化配置
    DIRECT_ANSWER_TEMPERATURE = 0.3
    DIRECT_ANSWER_MAX_TOKENS = 1024
    OPTIMIZE_TEMPERATURE = 0.3
    
    # API 超时配置（秒）
    API_TIMEOUT = 30
    
    # 服务器配置
    SERVER_HOST = os.getenv("SERVER_HOST", "0.0.0.0")
    SERVER_PORT = int(os.getenv("SERVER_PORT", "7860"))
    SHARE_GRADIO = os.getenv("SHARE_GRADIO", "false").lower() == "true"
    
    # 输入验证配置
    MAX_QUERY_LENGTH = 1000
    MIN_QUERY_LENGTH = 1
    
    # 英文字符占比阈值（超过此值认为是英文）
    ENGLISH_RATIO_THRESHOLD = 0.5


def validate_env() -> None:
    """验证必要的环境变量"""
    missing: list[str] = []
    
    if not Settings.WOLFRAM_ALPHA_APPID:
        missing.append("WOLFRAM_ALPHA_APPID")
    
    if missing:
        raise ValueError(f"请在 .env 文件中配置以下环境变量：{', '.join(missing)}")
    
    if not Settings.DEEPSEEK_API_KEY:
        logger.warning("未找到 DEEPSEEK_API_KEY，翻译和问题拆解功能将不可用")
    
    logger.info("环境变量验证通过")


def get_deepseek_client() -> openai.OpenAI | None:
    """获取 DeepSeek 客户端（单例模式）"""
    global _deepseek_client
    
    if not Settings.DEEPSEEK_API_KEY:
        return None
    
    if _deepseek_client is None:
        _deepseek_client = openai.OpenAI(
            api_key=Settings.DEEPSEEK_API_KEY,
            base_url=Settings.DEEPSEEK_BASE_URL,
            timeout=Settings.API_TIMEOUT
        )
        logger.info("DeepSeek 客户端初始化完成")
    
    return _deepseek_client


def get_wolfram_client() -> wolframalpha.Client:
    """获取 Wolfram Alpha 客户端（单例模式）"""
    global _wolfram_client
    
    if not Settings.WOLFRAM_ALPHA_APPID:
        raise ValueError("请将 WOLFRAM_ALPHA_APPID 添加到 .env 文件")
    
    if _wolfram_client is None:
        _wolfram_client = wolframalpha.Client(Settings.WOLFRAM_ALPHA_APPID)
        logger.info("Wolfram Alpha 客户端初始化完成")
    
    return _wolfram_client

