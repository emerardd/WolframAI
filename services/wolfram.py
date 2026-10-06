"""A single Full Results API adapter shared by both query modes."""

from dataclasses import dataclass, field
from typing import Literal

import httpx

from config import Settings


@dataclass(frozen=True)
class Pod:
    title: str
    text: str
    primary: bool = False


@dataclass(frozen=True)
class Evidence:
    query: str
    status: Literal["ok", "no_result", "error"]
    pods: tuple[Pod, ...] = field(default_factory=tuple)
    message: str = ""

    @property
    def answer(self) -> str:
        primary = [pod for pod in self.pods if pod.primary]
        return "\n\n".join(f"{pod.title}\n{pod.text}" for pod in (primary or self.pods))


def parse_result(query: str, payload: dict) -> Evidence:
    result = payload["queryresult"]
    if result.get("error"):
        return Evidence(query, "error", message="Wolfram 拒绝了查询，请检查 AppID 和 API 配额。")
    pods = []
    for pod in result.get("pods", []):
        if pod.get("id") == "Input" or pod.get("error"):
            continue
        text = "\n".join(
            sub["plaintext"].strip()
            for sub in pod.get("subpods", [])
            if isinstance(sub.get("plaintext"), str) and sub["plaintext"].strip()
        )
        if text:
            pods.append(Pod(pod.get("title", "Result"), text, pod.get("primary") in (True, "true")))
    if not pods:
        return Evidence(query, "no_result", message="未找到可用的文本结果，请尝试重新表述问题。")
    return Evidence(query, "ok", tuple(pods))


class WolframClient:
    def __init__(self, settings: Settings, client: httpx.Client):
        self.settings = settings
        self.client = client

    def query(self, query: str) -> Evidence:
        if not self.settings.wolfram_app_id:
            return Evidence(query, "error", message="请在 .env 配置 WOLFRAM_ALPHA_APPID。")
        try:
            response = self.client.get(
                "https://api.wolframalpha.com/v2/query",
                params={
                    "appid": self.settings.wolfram_app_id,
                    "input": query,
                    "output": "json",
                    "format": "plaintext",
                },
                timeout=self.settings.api_timeout,
            )
            response.raise_for_status()
            return parse_result(query, response.json())
        except httpx.TimeoutException:
            return Evidence(query, "error", message="Wolfram 查询超时，请稍后重试。")
        except httpx.HTTPError:
            return Evidence(
                query, "error", message="Wolfram 服务请求失败，请检查网络、AppID 和配额。"
            )
        except (ValueError, KeyError, TypeError, AttributeError):
            return Evidence(query, "error", message="Wolfram 返回了无法解析的数据。")
