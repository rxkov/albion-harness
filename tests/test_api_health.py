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


def test_health_enriched_no_secrets(tmp_path):
    settings = Settings(
        token="secret-token",
        port=8765,
        price_ttl=300,
        db_path=tmp_path / "h.db",
        data_dir=tmp_path,
    )
    app = create_app(settings, catalog=FakeCatalog(), aodp=FakeAodp())
    c = TestClient(app)
    r = c.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert "version" in body
    assert body["db"]["accessible"] is True
    assert body["upstream"]["aodp_base"]
    assert body["config"]["token_configured"] is True
    # must not expose secret token
    assert "secret-token" not in str(body)
    assert "token" not in body["config"] or body["config"].get("token") != "secret-token"
