from __future__ import annotations

from fastapi.testclient import TestClient

from albion_harness.api import create_app
from albion_harness.config import Settings


class FakeCatalog:
    def search(self, q, limit=25):
        return []

    def get(self, name):
        return None


class FakeAodp:
    def __init__(self):
        from albion_harness.cache import Cache

        self.cache = Cache(":memory:")


def make_client(tmp_path, **overrides):
    base = dict(
        token="",
        port=8765,
        price_ttl=300,
        db_path=tmp_path / "h.db",
        data_dir=tmp_path,
    )
    base.update(overrides)
    settings = Settings(**base)
    app = create_app(settings, catalog=FakeCatalog(), aodp=FakeAodp())
    return TestClient(app)


def test_chat_disabled_returns_503(tmp_path):
    c = make_client(tmp_path, chat_enabled=False)
    r = c.post("/api/chat", json={"message": "oi"})
    assert r.status_code == 503
    assert "desabilitado" in r.json()["detail"].lower()


def test_chat_unavailable_no_autostart_returns_503(tmp_path):
    c = make_client(
        tmp_path,
        chat_enabled=True,
        chat_autostart=False,
        opencode_base="http://127.0.0.1:59999",
    )
    r = c.post("/api/chat", json={"message": "oi"})
    assert r.status_code == 503
    detail = r.json()["detail"].lower()
    assert "indisponível" in detail or "indisponivel" in detail
    assert "opencode serve" in detail


def test_cors_default_restricted_when_token_set(tmp_path):
    # When token is set and no explicit CORS env, from_env defaults to localhost origins
    import os

    old = os.environ.get("HARNESS_TOKEN")
    old_cors = os.environ.get("HARNESS_CORS_ORIGINS")
    try:
        os.environ["HARNESS_TOKEN"] = "secret"
        os.environ.pop("HARNESS_CORS_ORIGINS", None)
        s2 = Settings.from_env(db_path=tmp_path / "h2.db", data_dir=tmp_path)
        assert "*" not in s2.cors_origins
        assert any("127.0.0.1" in o or "localhost" in o for o in s2.cors_origins)
    finally:
        if old is None:
            os.environ.pop("HARNESS_TOKEN", None)
        else:
            os.environ["HARNESS_TOKEN"] = old
        if old_cors is None:
            os.environ.pop("HARNESS_CORS_ORIGINS", None)
        else:
            os.environ["HARNESS_CORS_ORIGINS"] = old_cors


def test_chat_timeout_configurable(tmp_path):
    s = Settings(
        token="",
        port=8765,
        price_ttl=300,
        db_path=tmp_path / "h.db",
        data_dir=tmp_path,
        chat_timeout=12.5,
    )
    assert s.chat_timeout == 12.5


class FakeProvider:
    def __init__(self):
        self.calls = []

    def chat(self, prompt, model, thread="geral"):
        self.calls.append({"prompt": prompt, "model": model, "thread": thread})
        return "ok-resposta"


def test_chat_uses_injected_provider(tmp_path):
    provider = FakeProvider()
    c = make_client(tmp_path, chat_enabled=True)
    c.app.state.chat_provider = provider
    r = c.post("/api/chat", json={"message": "oi", "thread": "geral"})
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is True
    assert body["answer"] == "ok-resposta"
    assert provider.calls[0]["thread"] == "geral"


def test_chat_provider_registry_default(tmp_path):
    from albion_harness.api.chat_provider import build_chat_provider
    s = Settings(token="", port=8765, price_ttl=300, db_path=tmp_path / "h.db", data_dir=tmp_path)
    p = build_chat_provider("opencode", s, type("S", (), {})())
    assert p.__class__.__name__ == "OpenCodeChatProvider"


def test_chat_provider_registry_unknown(tmp_path):
    from albion_harness.api.chat_provider import build_chat_provider
    s = Settings(token="", port=8765, price_ttl=300, db_path=tmp_path / "h.db", data_dir=tmp_path)
    try:
        build_chat_provider("nope", s, type("S", (), {})())
        assert False, "expected ValueError"
    except ValueError as e:
        assert "unknown chat provider" in str(e)
