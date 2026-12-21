from __future__ import annotations

import json
import logging
import os
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from fastapi import HTTPException

MAX_LIST_ITEMS = 2000
MAX_TEXT_LEN = 2000
MAX_ITEM_ID_LEN = 64

log = logging.getLogger(__name__)

_quarantine_count = 0


def quarantine_count() -> int:
    return _quarantine_count


def _inc_quarantine() -> None:
    global _quarantine_count
    _quarantine_count += 1


class StoreError(ValueError):
    pass


@contextmanager
def _locked(lock_path: Path) -> Iterator[None]:
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fd = os.open(str(lock_path), os.O_CREAT | os.O_RDWR, 0o666)
    try:
        try:
            import fcntl  # type: ignore

            fcntl.flock(fd, fcntl.LOCK_EX)
        except Exception:
            # Best-effort fallback (e.g. non-posix); still safe within single process.
            pass
        yield
    finally:
        try:
            import fcntl  # type: ignore

            fcntl.flock(fd, fcntl.LOCK_UN)
        except Exception:
            pass
        os.close(fd)


def _store_path(data_dir: Path, name: str) -> Path:
    p = data_dir / f"{name}.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def load_json_list(data_dir: Path, name: str) -> list[dict[str, Any]]:
    p = _store_path(data_dir, name)
    lock = p.with_suffix(".lock")
    with _locked(lock):
        if not p.exists():
            return []
        try:
            raw = p.read_text(encoding="utf-8")
        except Exception:
            return _quarantine_corrupt(p, "unreadable")
        try:
            data = json.loads(raw)
        except Exception:
            return _quarantine_corrupt(p, "invalid-json")
    if not isinstance(data, list):
        return _quarantine_corrupt(p, "non-list")
    out: list[dict[str, Any]] = []
    for item in data:
        if isinstance(item, dict):
            out.append(item)
    return out


def _quarantine_corrupt(path: Path, reason: str) -> list[dict[str, Any]]:
    _inc_quarantine()
    ts = time.strftime("%Y%m%dT%H%M%S", time.gmtime())
    backup = path.with_name(f"{path.stem}.corrupt-{ts}{path.suffix}")
    try:
        if path.exists():
            os.replace(path, backup)
    except Exception:
        # If we can't move it, do not crash the API; return empty as safe fallback.
        try:
            path.unlink(missing_ok=True)  # type: ignore[arg-type]
        except Exception:
            pass
    log.warning(
        "quarantined corrupt store file name=%s reason=%s backup=%s",
        path.name,
        reason,
        backup.name,
    )
    return []


def save_json_list(data_dir: Path, name: str, items: list[dict[str, Any]]) -> None:
    if not isinstance(items, list):
        raise StoreError("payload deve ser uma lista")
    if len(items) > MAX_LIST_ITEMS:
        raise StoreError(f"limite de {MAX_LIST_ITEMS} itens excedido")
    p = _store_path(data_dir, name)
    lock = p.with_suffix(".lock")
    tmp = p.with_name(f".{p.name}.tmp-{os.getpid()}-{time.time_ns()}")
    body = json.dumps(items, ensure_ascii=False, indent=2)
    with _locked(lock):
        tmp.write_text(body, encoding="utf-8")
        os.replace(tmp, p)


def _is_str(v: Any) -> bool:
    return isinstance(v, str)


def _is_int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _clean_text(v: Any, max_len: int = MAX_TEXT_LEN, *, field: str) -> str:
    if not _is_str(v):
        raise HTTPException(status_code=422, detail=f"{field} deve ser texto")
    s = v.strip()
    if len(s) > max_len:
        raise HTTPException(status_code=422, detail=f"{field} excede {max_len} caracteres")
    return s


def _clean_int(
    v: Any, *, field: str, min_value: int | None = None, max_value: int | None = None
) -> int:
    if not _is_int(v):
        # accept numeric strings only when they are plain ints
        if isinstance(v, str) and v.strip().lstrip("-").isdigit():
            n = int(v.strip())
        else:
            raise HTTPException(status_code=422, detail=f"{field} deve ser inteiro")
    else:
        n = int(v)
    if min_value is not None and n < min_value:
        raise HTTPException(status_code=422, detail=f"{field} deve ser >= {min_value}")
    if max_value is not None and n > max_value:
        raise HTTPException(status_code=422, detail=f"{field} deve ser <= {max_value}")
    return n


def validate_watchlist_entry(payload: dict[str, Any], *, item_re) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise HTTPException(status_code=422, detail="payload inválido")
    item = _clean_text(payload.get("item") or "", max_len=MAX_ITEM_ID_LEN, field="item").upper()
    if not item_re.match(item):
        raise HTTPException(status_code=422, detail="item inválido")
    # normalize enchant suffix shape
    if "@" in item:
        base, ench = item.rsplit("@", 1)
        if not base or not ench.isdigit() or int(ench) < 0 or int(ench) > 4:
            raise HTTPException(status_code=422, detail="item inválido")
    city = _clean_text(payload.get("city") or "", max_len=64, field="city")
    kind = _clean_text(payload.get("kind") or "sell_below", max_len=32, field="kind")
    if kind not in {"sell_below", "buy_above"}:
        raise HTTPException(status_code=422, detail="kind inválido (use sell_below ou buy_above)")
    threshold = _clean_int(
        payload.get("threshold") or 0, field="threshold", min_value=0, max_value=10**12
    )
    quality = _clean_int(payload.get("quality") or 1, field="quality", min_value=1, max_value=5)
    return {"item": item, "city": city, "kind": kind, "threshold": threshold, "quality": quality}


def validate_build_entry(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise HTTPException(status_code=422, detail="payload inválido")
    name = _clean_text(payload.get("name") or "", max_len=80, field="name")
    if not name:
        raise HTTPException(status_code=422, detail="name obrigatório")
    return {
        "id": _clean_text(payload.get("id") or "", max_len=64, field="id") or None,
        "name": name,
        "role": _clean_text(payload.get("role") or "", max_len=40, field="role"),
        "weapon": _clean_text(payload.get("weapon") or "", max_len=60, field="weapon"),
        "armor": _clean_text(payload.get("armor") or "", max_len=60, field="armor"),
        "notes": _clean_text(payload.get("notes") or "", max_len=500, field="notes"),
    }


def validate_spec_entry(payload: dict[str, Any]) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise HTTPException(status_code=422, detail="payload inválido")
    name = _clean_text(payload.get("name") or "", max_len=80, field="name")
    if not name:
        raise HTTPException(status_code=422, detail="name obrigatório")
    mastery = _clean_int(
        payload.get("mastery") or 0, field="mastery", min_value=0, max_value=100000
    )
    spec = _clean_int(payload.get("spec") or 0, field="spec", min_value=0, max_value=100000)
    return {
        "id": _clean_text(payload.get("id") or "", max_len=64, field="id") or None,
        "name": name,
        "mastery": mastery,
        "spec": spec,
    }


def validate_portfolio_entry(payload: dict[str, Any], *, item_re) -> dict[str, Any]:
    if not isinstance(payload, dict):
        raise HTTPException(status_code=422, detail="payload inválido")
    item = _clean_text(payload.get("item") or "", max_len=MAX_ITEM_ID_LEN, field="item").upper()
    if not item_re.match(item):
        raise HTTPException(status_code=422, detail="item inválido")
    city = _clean_text(payload.get("city") or "", max_len=64, field="city")
    qty = _clean_int(payload.get("qty") or 0, field="qty", min_value=0, max_value=10**9)
    buy_price = _clean_int(
        payload.get("buy_price") or 0, field="buy_price", min_value=0, max_value=10**12
    )
    return {
        "id": _clean_text(payload.get("id") or "", max_len=64, field="id") or None,
        "item": item,
        "city": city,
        "qty": qty,
        "buy_price": buy_price,
    }
