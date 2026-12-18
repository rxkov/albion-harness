from __future__ import annotations

from albion_harness.config import Settings, ensure_token


def test_settings_defaults(monkeypatch, tmp_path):
    for k in ("HARNESS_TOKEN", "HARNESS_PORT", "HARNESS_DB", "PRICE_TTL"):
        monkeypatch.delenv(k, raising=False)
    s = Settings.from_env(db_path=tmp_path / "h.db")
    assert s.port == 8765
    assert s.price_ttl == 300
    assert s.aodp_base == "https://west.albion-online-data.com"


def test_settings_env_overrides(monkeypatch, tmp_path):
    monkeypatch.setenv("HARNESS_TOKEN", "abc123")
    monkeypatch.setenv("HARNESS_PORT", "9999")
    monkeypatch.setenv("PRICE_TTL", "60")
    s = Settings.from_env(db_path=tmp_path / "h.db")
    assert s.token == "abc123"
    assert s.port == 9999
    assert s.price_ttl == 60


def test_ensure_token_generates_and_persists(tmp_path, monkeypatch):
    monkeypatch.delenv("HARNESS_TOKEN", raising=False)
    t1 = ensure_token(tmp_path)
    assert len(t1) >= 16
    assert (tmp_path / "token").read_text().strip() == t1
    assert ensure_token(tmp_path) == t1


def test_ensure_token_env_wins(tmp_path, monkeypatch):
    monkeypatch.setenv("HARNESS_TOKEN", "from-env")
    assert ensure_token(tmp_path) == "from-env"
