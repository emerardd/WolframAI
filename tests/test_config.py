import pytest

from config import Settings


def test_credentials_are_excluded_from_repr():
    assert "secret" not in repr(Settings(wolfram_app_id="secret", deepseek_api_key="secret"))


@pytest.mark.parametrize(
    "kwargs", [{"server_port": 0}, {"api_timeout": 0}, {"max_subquestions": 6}]
)
def test_invalid_limits_rejected(kwargs):
    with pytest.raises(ValueError):
        Settings(**kwargs)


def test_env_file_and_environment_override(tmp_path, monkeypatch):
    path = tmp_path / ".env"
    path.write_text("SERVER_PORT=8080\nDEEPSEEK_MODEL=custom\n", encoding="utf-8")
    monkeypatch.setenv("SERVER_PORT", "9000")
    monkeypatch.delenv("DEEPSEEK_MODEL", raising=False)
    settings = Settings.from_env(path)
    assert settings.server_port == 9000
    assert settings.deepseek_model == "custom"
    monkeypatch.delenv("DEEPSEEK_MODEL", raising=False)
