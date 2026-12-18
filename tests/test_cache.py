from __future__ import annotations

import time

import pytest

from albion_harness.cache import Cache


def test_cache_set_get_fresh(tmp_path):
    c = Cache(tmp_path / "t.db")
    c.set("k", {"a": 1}, ttl=60)
    got = c.get("k")
    assert got is not None
    payload, fresh = got
    assert payload == {"a": 1}
    assert fresh is True


def test_cache_missing_returns_none(tmp_path):
    c = Cache(tmp_path / "t.db")
    assert c.get("nope") is None


def test_cache_expires(tmp_path):
    c = Cache(tmp_path / "t.db", clock=lambda: 1000.0)
    c.set("k", {"a": 1}, ttl=10)
    c2 = Cache(tmp_path / "t.db", clock=lambda: 1011.0)
    payload, fresh = c2.get("k")
    assert payload == {"a": 1}
    assert fresh is False


def test_cache_overwrite(tmp_path):
    c = Cache(tmp_path / "t.db")
    c.set("k", {"a": 1}, ttl=60)
    c.set("k", {"a": 2}, ttl=60)
    payload, _ = c.get("k")
    assert payload == {"a": 2}


@pytest.fixture(autouse=True)
def _no_sleep(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda _s: None)
