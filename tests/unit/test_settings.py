from app.config.settings import Settings


def test_api_host_defaults_to_loopback(monkeypatch) -> None:
    monkeypatch.delenv("API_HOST", raising=False)

    assert Settings.from_env().api_host == "127.0.0.1"
