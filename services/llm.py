"""Minimal DeepSeek adapter; errors never become answer text."""

import httpx

from config import Settings


class ModelError(Exception):
    pass


class LanguageModel:
    def __init__(self, settings: Settings, client: httpx.Client):
        self.settings = settings
        self.client = client

    @property
    def available(self) -> bool:
        return bool(self.settings.deepseek_api_key)

    def complete(self, system: str, text: str, max_tokens: int = 1024) -> str:
        if not self.available:
            raise ModelError("未配置 DEEPSEEK_API_KEY。")
        try:
            response = self.client.post(
                f"{self.settings.deepseek_base_url}/chat/completions",
                headers={"Authorization": f"Bearer {self.settings.deepseek_api_key}"},
                json={
                    "model": self.settings.deepseek_model,
                    "messages": [
                        {"role": "system", "content": system},
                        {"role": "user", "content": text},
                    ],
                    "temperature": 0.1,
                    "max_tokens": max_tokens,
                    "thinking": {"type": "disabled"},
                },
                timeout=self.settings.api_timeout,
            )
            response.raise_for_status()
            choice = response.json()["choices"][0]
            content = choice["message"]["content"]
            if choice.get("finish_reason") == "length":
                raise ModelError("DeepSeek 输出被截断，请缩短问题。")
            if not isinstance(content, str) or not content.strip():
                raise ModelError("DeepSeek 返回了空答案。")
            return content.strip()
        except httpx.TimeoutException as exc:
            raise ModelError("DeepSeek 请求超时。") from exc
        except httpx.HTTPError as exc:
            raise ModelError("DeepSeek 请求失败，请检查网络、密钥和配额。") from exc
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ModelError("DeepSeek 返回了无法解析的数据。") from exc
