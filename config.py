"""Explicit configuration; imports never load credentials or create clients."""

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import ClassVar

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Settings:
    wolfram_app_id: str = field(default="", repr=False)
    deepseek_api_key: str = field(default="", repr=False)
    deepseek_base_url: str = "https://api.deepseek.com/v1"
    deepseek_model: str = "deepseek-flash"
    api_timeout: float = 30.0
    max_subquestions: int = 5
    server_host: str = "127.0.0.1"
    server_port: int = 7860
    share_gradio: bool = False
    MAX_QUERY_LENGTH: ClassVar[int] = 1000
    MIN_QUERY_LENGTH: ClassVar[int] = 1

    def __post_init__(self):
        if not 1 <= self.server_port <= 65535:
            raise ValueError("SERVER_PORT 必须在 1 到 65535 之间")
        if not 0 < self.api_timeout <= 300:
            raise ValueError("API_TIMEOUT 必须在 0 到 300 秒之间")
        if not 1 <= self.max_subquestions <= 5:
            raise ValueError("MAX_SUBQUESTIONS 必须在 1 到 5 之间")

    @classmethod
    def from_env(cls, env_file: Path | None = None):
        load_dotenv(env_file or PROJECT_ROOT / ".env", override=False)
        try:
            return cls(
                wolfram_app_id=os.getenv("WOLFRAM_ALPHA_APPID", "").strip(),
                deepseek_api_key=os.getenv("DEEPSEEK_API_KEY", "").strip(),
                deepseek_base_url=os.getenv("DEEPSEEK_BASE_URL", cls.deepseek_base_url).rstrip("/"),
                deepseek_model=os.getenv("DEEPSEEK_MODEL", cls.deepseek_model),
                api_timeout=float(os.getenv("API_TIMEOUT", "30")),
                max_subquestions=int(os.getenv("MAX_SUBQUESTIONS", "5")),
                server_host=os.getenv("SERVER_HOST", cls.server_host),
                server_port=int(os.getenv("SERVER_PORT", "7860")),
                share_gradio=os.getenv("SHARE_GRADIO", "false").lower() == "true",
            )
        except ValueError as exc:
            raise ValueError(f"配置无效：{exc}") from exc
