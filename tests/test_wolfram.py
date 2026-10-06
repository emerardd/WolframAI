import httpx
import pytest

from config import Settings
from services.wolfram import WolframClient, parse_result


def pod(title, text, **kwargs):
    return {"title": title, "subpods": [{"plaintext": text}], **kwargs}


def test_all_primary_subpods_and_context_are_retained():
    payload = {
        "queryresult": {
            "pods": [
                pod("Input interpretation", "mass of sun", id="Input"),
                {
                    "title": "Result",
                    "primary": True,
                    "subpods": [{"plaintext": "10 kg"}, {"plaintext": "22 lb"}],
                },
                pod("Comparison", "context"),
            ]
        }
    }
    evidence = parse_result("mass", payload)
    assert evidence.status == "ok"
    assert evidence.answer == "Result\n10 kg\n22 lb"
    assert evidence.pods[1].text == "context"


@pytest.mark.parametrize(
    "pods",
    [[], [pod("Input", "x", id="Input")], [pod("Result", "")], [pod("Result", "4", error=True)]],
)
def test_input_echo_or_empty_data_is_not_an_answer(pods):
    assert parse_result("x", {"queryresult": {"pods": pods}}).status == "no_result"


def test_api_error_is_not_no_result():
    assert parse_result("x", {"queryresult": {"error": {"msg": "invalid appid"}}}).status == "error"


def test_request_has_query_format_and_timeout():
    def handler(request):
        assert request.url.params["input"] == "2 + 2"
        assert request.url.params["output"] == "json"
        assert request.url.params["format"] == "plaintext"
        assert request.extensions["timeout"]["read"] == 3
        return httpx.Response(200, json={"queryresult": {"pods": [pod("Result", "4")]}})

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = WolframClient(Settings(wolfram_app_id="test", api_timeout=3), client).query(
            "2 + 2"
        )
    assert result.answer == "Result\n4"


@pytest.mark.parametrize(
    "response",
    [httpx.Response(401), httpx.Response(200, text="bad json"), httpx.Response(200, json={})],
)
def test_bad_response_is_a_safe_error(response):
    with httpx.Client(transport=httpx.MockTransport(lambda _: response)) as client:
        result = WolframClient(Settings(wolfram_app_id="secret"), client).query("x")
    assert result.status == "error"
    assert "secret" not in result.message


def test_timeout_is_error():
    def handler(request):
        raise httpx.ReadTimeout("private URL", request=request)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        result = WolframClient(Settings(wolfram_app_id="test"), client).query("x")
    assert result.status == "error"
    assert "超时" in result.message


def test_missing_key_does_not_send_request():
    def handler(_):
        pytest.fail("unexpected network request")

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert WolframClient(Settings(), client).query("x").status == "error"
