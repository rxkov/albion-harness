from __future__ import annotations

import re
import secrets
from pathlib import Path
from typing import Any

from fastapi import HTTPException, Request

ITEM_RE = re.compile(r"^[A-Za-z0-9_@]{1,64}$")
WEB_DIR = Path(__file__).resolve().parent.parent / "web"


def normalize_market_item(item_id: str, quality: int = 1) -> dict[str, Any]:
    """Normalize market item identifiers/quality into a single contract."""
    raw = (item_id or "").strip().upper()
    if not raw or not ITEM_RE.match(raw):
        raise HTTPException(status_code=422, detail="item inválido")

    base, enchant = raw, 0
    if "@" in raw:
        base_part, enchant_part = raw.rsplit("@", 1)
        if not base_part or not enchant_part.isdigit():
            raise HTTPException(status_code=422, detail="item inválido")
        enchant = int(enchant_part)
        if enchant < 0 or enchant > 4:
            raise HTTPException(status_code=422, detail="encantamento inválido (0-4)")
        base = base_part

    if not isinstance(quality, int) or isinstance(quality, bool) or quality < 1 or quality > 5:
        raise HTTPException(status_code=422, detail="quality inválida (1-5)")

    tier = None
    m = re.match(r"^T([1-8])_", base)
    if m:
        tier = int(m.group(1))

    return {
        "item_id": raw,
        "base_item_id": base,
        "quality": quality,
        "enchant": enchant,
        "tier": tier,
    }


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
