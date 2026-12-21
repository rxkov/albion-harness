from __future__ import annotations

import json
import re
import secrets
from pathlib import Path
from typing import Any

from fastapi import HTTPException, Request

ITEM_RE = re.compile(r"^[A-Za-z0-9_@]{1,64}$")
WEB_DIR = Path(__file__).resolve().parent.parent / "web"


def validate_item_id(item_id: str) -> str:
    if not ITEM_RE.match(item_id):
        raise HTTPException(status_code=422, detail="item inválido")
    return item_id


def index_html() -> str:
    dist_index = WEB_DIR / "dist" / "index.html"
    if dist_index.exists():
        return dist_index.read_text(encoding="utf-8")
    return (WEB_DIR / "index.html").read_text(encoding="utf-8")


def require_token_factory(settings):
    def require_token(request: Request) -> None:
        if not settings.token:
            return
        token = request.headers.get("X-Harness-Token") or request.cookies.get("harness_token")
        if not token or not secrets.compare_digest(token, settings.token):
            raise HTTPException(status_code=401, detail="token inválido")

    return require_token


def json_store(data_dir: Path, name: str) -> Path:
    p = data_dir / f"{name}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def json_read(data_dir: Path, name: str) -> list[dict[str, Any]]:
    p = json_store(data_dir, name)
    if not p.exists():
        return []
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def json_write(data_dir: Path, name: str, items: list[dict[str, Any]]) -> None:
    body = json.dumps(items, ensure_ascii=False, indent=2)
    json_store(data_dir, name).write_text(body, encoding="utf-8")
