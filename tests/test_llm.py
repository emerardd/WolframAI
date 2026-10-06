import httpx
import pytest

from config import Settings
from services.llm import LanguageModel, ModelError


def test_completion_protocol_and_response():
    def handler(request):
        import json

        body = json.loads(request.content)
        assert body["messages"][0] == {"role": "system", "content": "translate"}
        assert body["model"] == "test-model"
        assert body["thinking"] == {"type": "disabled"}
        assert request.headers["authorization"] == "Bearer secret"
        return httpx.Response(
            200, json={"choices": [{"message": {"content": " hello "}, "finish_reason": "stop"}]}
        )

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        model = LanguageModel(
            Settings(deepseek_api_key="secret", deepseek_model="test-model"), client
        )
        assert model.complete("translate", "你好") == "hello"


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"choices": []},
        {"choices": [{"message": {"content": None}}]},
        {"choices": [{"message": {"content": "partial"}, "finish_reason": "length"}]},
    ],
)
def test_rejects_empty_malformed_and_truncated_responses(payload):
    with httpx.Client(
        transport=httpx.MockTransport(lambda _: httpx.Response(200, json=payload))
    ) as client:
        with pytest.raises(ModelError):
            LanguageModel(Settings(deepseek_api_key="test"), client).complete("sys", "x")


@pytest.mark.parametrize("code", [401, 429, 500])
def test_safe_http_errors(code):
    with httpx.Client(transport=httpx.MockTransport(lambda _: httpx.Response(code))) as client:
        with pytest.raises(ModelError) as error:
            LanguageModel(Settings(deepseek_api_key="secret"), client).complete("sys", "x")
    assert "secret" not in str(error.value)
