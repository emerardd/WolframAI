from config import Settings
from services.demo import DemoEngine
from ui.interface import create_interface


def test_ui_builds_with_public_query_api():
    app = create_interface(DemoEngine(), Settings(), demo_mode=True)
    api = app.get_api_info()
    assert "/query" in api["named_endpoints"]
    handler = next(fn.fn for fn in app.fns.values() if fn.api_name == "query")
    source, answer, warnings, original, record = handler("2 + 2", "raw", False, True, False)
    assert "固定演示数据" in source
    assert answer == "4"
    assert "2 + 2" in original
    assert record["evidence"][0]["status"] == "ok"


def test_invalid_input_clears_previous_results():
    app = create_interface(DemoEngine(), Settings(), demo_mode=True)
    handler = next(fn.fn for fn in app.fns.values() if fn.api_name == "query")
    assert handler(" ", "raw", False, True, False)[-1] == {}
