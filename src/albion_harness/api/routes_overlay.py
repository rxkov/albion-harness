from __future__ import annotations

import json
import re
import time
from typing import Any

from fastapi import Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from albion_harness.api.common import ITEM_RE
from albion_harness.api.player_scan import player_scan_impl
from albion_harness.flip import routes as flip_routes
from albion_harness.intel import danger_score
from albion_harness.overlay import build_annotations, detect_city

OVERLAY_STATE_VERSION = 1


class OverlayHudRequest(BaseModel):
    model_config = ConfigDict(extra="allow")

    city: str = ""
    item: str = ""
    player: str = ""


class OverlayOcrAnalyzeRequest(BaseModel):
    model_config = ConfigDict(extra="allow")

    lines: list[Any] | None = None
    text: str = ""
    image: dict[str, Any] | None = None
    city: str = ""
    zone: str = ""
    mode: str = "zone"


class OverlayStateResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    ok: bool = True
    version: int = OVERLAY_STATE_VERSION
    ts: float = 0
    age: float | None = None
    status: str = "idle"
    city: str = ""
    item: str = ""
    player: str = ""
    ui: str = ""
    open_ui: str = ""
    lines: list[Any] = Field(default_factory=list)
    anns: list[Any] = Field(default_factory=list)
    meta: dict[str, Any] = Field(default_factory=dict)


class OverlayPostResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    ok: bool = True
    state: OverlayStateResponse


class OverlayHudResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    ok: bool = True
    city: str = ""
    item: str = ""
    gold: int = 0
    prices: list[Any] = Field(default_factory=list)
    best_sell: dict[str, Any] | None = None
    best_buy: dict[str, Any] | None = None
    flips: list[Any] = Field(default_factory=list)
    player: dict[str, Any] | None = None
    danger: dict[str, Any] | None = None
    advice: str = ""


class OverlayOcrAnalyzeResponse(BaseModel):
    model_config = ConfigDict(extra="allow")
    ok: bool = True
    model: str = ""
    agent: str = ""
    result: dict[str, Any] = Field(default_factory=dict)
    meta: dict[str, Any] = Field(default_factory=dict)
    translation: str = ""
    anns: list[Any] = Field(default_factory=list)
    image: dict[str, Any] = Field(default_factory=dict)


class OverlayStatePayload(BaseModel):
    model_config = ConfigDict(extra="allow")

    version: int = OVERLAY_STATE_VERSION
    status: str = "idle"
    city: str = ""
    item: str = ""
    player: str = ""
    ui: str = ""
    open_ui: str = ""
    lines: list[Any] = Field(default_factory=list)
    anns: list[Any] = Field(default_factory=list)
    meta: dict[str, Any] = Field(default_factory=dict)

    @field_validator("version")
    @classmethod
    def _version_ok(cls, v: int) -> int:
        if isinstance(v, bool) or v < 1:
            raise ValueError("version deve ser inteiro >= 1")
        return v

    @field_validator("status", "city", "item", "player", "ui", "open_ui", mode="before")
    @classmethod
    def _textish(cls, v: Any) -> str:
        if v is None:
            return ""
        if not isinstance(v, (str, int, float, bool)):
            raise ValueError("deve ser texto")
        return str(v).strip()

    @field_validator("lines", mode="before")
    @classmethod
    def _lines(cls, v: Any) -> list[Any]:
        if v is None:
            return []
        if not isinstance(v, list):
            raise ValueError("lines deve ser uma lista")
        return v[:300]

    @field_validator("anns", mode="before")
    @classmethod
    def _anns(cls, v: Any) -> list[Any]:
        if v is None:
            return []
        if not isinstance(v, list):
            raise ValueError("anns deve ser uma lista")
        return v[:20]

    @field_validator("meta", mode="before")
    @classmethod
    def _meta(cls, v: Any) -> dict[str, Any]:
        if v is None:
            return {}
        if not isinstance(v, dict):
            raise ValueError("meta deve ser um objeto")
        return v

    @model_validator(mode="after")
    def _normalize(self) -> OverlayStatePayload:
        self.status = (self.status or "idle")[:40]
        self.city = self.city[:80]
        self.item = self.item[:80].upper()
        self.player = self.player[:120]
        ui = (self.ui or self.open_ui)[:80]
        self.ui = ui
        self.open_ui = ui
        return self


def _normalize_overlay_state(payload: Any) -> dict[str, Any]:
    if payload is None:
        payload = {}
    if not isinstance(payload, dict):
        raise HTTPException(status_code=422, detail="payload deve ser um objeto JSON")
    try:
        model = OverlayStatePayload.model_validate(payload)
    except Exception as exc:
        msg = str(exc)
        if "lines deve ser uma lista" in msg:
            detail = "lines deve ser uma lista"
        elif "anns deve ser uma lista" in msg:
            detail = "anns deve ser uma lista"
        elif "meta deve ser um objeto" in msg:
            detail = "meta deve ser um objeto"
        elif "version deve ser inteiro >= 1" in msg:
            detail = "version deve ser inteiro >= 1"
        elif "deve ser texto" in msg:
            detail = "campo texto inválido"
            for k in ("status", "city", "item", "player", "ui", "open_ui"):
                if k in msg:
                    detail = f"{k} deve ser texto"
                    break
        else:
            detail = "payload inválido"
        raise HTTPException(status_code=422, detail=detail) from exc

    state = model.model_dump()
    state["ok"] = True
    state["ts"] = time.time()
    return state


def register(app, require_token):
    settings = app.state.settings
    aodp = app.state.aodp

    @app.post("/api/overlay/state", response_model=OverlayPostResponse)
    def overlay_state_set(payload: dict[str, Any] | None = None) -> dict[str, Any]:
        # no auth required from local overlay; keeps last snapshot for /live view
        state = _normalize_overlay_state(payload or {})
        app.state.overlay_state = state
        return {"ok": True, "state": state}

    @app.get("/api/overlay/state", response_model=OverlayStateResponse)
    def overlay_state_get() -> dict[str, Any]:
        state = dict(getattr(app.state, "overlay_state", {}) or {})
        normalized = _normalize_overlay_state(state) if state else _normalize_overlay_state({})
        normalized["age"] = max(0.0, time.time() - float(normalized.get("ts") or 0))
        # preserve original ts/age semantics
        if state.get("ts"):
            normalized["ts"] = state["ts"]
            normalized["age"] = max(0.0, time.time() - float(state.get("ts") or 0))
        return normalized

    @app.post(
        "/api/overlay/hud",
        dependencies=[Depends(require_token)],
        response_model=OverlayHudResponse,
    )
    def overlay_hud(payload: OverlayHudRequest) -> dict[str, Any]:
        city = str(payload.city or "").strip()
        item = str(payload.item or "").strip().upper()
        player = str(payload.player or "").strip()
        out: dict[str, Any] = {
            "ok": True,
            "city": city,
            "item": item,
            "gold": 0,
            "prices": [],
            "best_sell": None,
            "best_buy": None,
            "flips": [],
            "player": None,
            "danger": None,
            "advice": "",
        }
        try:
            cached = aodp.cache.get("gold:all")
            if cached is not None:
                latest = (cached[0] or {}).get("latest") or {}
                out["gold"] = int(latest.get("price") or 0)
        except Exception:  # noqa: BLE001
            pass
        if item and ITEM_RE.match(item):
            try:
                data = aodp.fetch_prices(item)
                rows = [r for r in (data.get("cities") or []) if r.get("has_data")]
                shown = [r for r in rows if not city or r.get("city") == city]
                out["prices"] = (shown or rows)[:8]
                sells = [r for r in rows if int(r.get("sell_price_min") or 0) > 0]
                buys = [r for r in rows if int(r.get("buy_price_max") or 0) > 0]
                if sells:
                    out["best_sell"] = min(sells, key=lambda r: int(r["sell_price_min"]))
                if buys:
                    out["best_buy"] = max(buys, key=lambda r: int(r["buy_price_max"]))
                out["flips"] = flip_routes(data.get("cities", []))[:3]
                if out["flips"]:
                    f0 = out["flips"][0]
                    out["advice"] = (
                        f"flip: comprar em {f0.get('buy_city')} ({f0.get('buy_price')}) "
                        f"e vender em {f0.get('sell_city')} ({f0.get('sell_price')}) "
                        f"lucro {float(f0.get('profit') or 0):.0f}"
                    )
                elif out["best_sell"]:
                    bs0 = out["best_sell"]
                    out["advice"] = f"menor ask: {bs0.get('sell_price_min')} em {bs0.get('city')}"
                    if out["best_buy"]:
                        bb0 = out["best_buy"]
                        out["advice"] += (
                            f" · maior bid: {bb0.get('buy_price_max')} em {bb0.get('city')}"
                        )
            except Exception:  # noqa: BLE001
                pass
        if player:
            try:
                scan = player_scan_impl(settings, aodp, player, city)
                if scan.get("found"):
                    out["player"] = {
                        "name": scan.get("name"),
                        "guild": scan.get("guild"),
                        "killFame": scan.get("killFame"),
                        "avgIp": scan.get("avgIp"),
                        "totalValue": scan.get("totalValue"),
                    }
                    out["danger"] = danger_score(scan)
            except Exception:  # noqa: BLE001
                pass
        return out

    def _parse_ocr_lines(raw_lines: Any) -> list[dict[str, Any]]:
        lines: list[dict[str, Any]] = []
        if not isinstance(raw_lines, list):
            return lines
        for ln in raw_lines[:400]:
            if not isinstance(ln, dict):
                continue
            t = str(ln.get("text") or "").strip()
            if not t:
                continue
            try:
                x = int(ln.get("x") or 0)
                y = int(ln.get("y") or 0)
                w = int(ln.get("w") or 0)
                h = int(ln.get("h") or 0)
            except (TypeError, ValueError):
                x = y = w = h = 0
            lines.append({"text": t[:400], "x": x, "y": y, "w": w, "h": h})
        return lines

    def _chat_call(prompt: str, model: str, thread: str = "ocr") -> str:
        fn = getattr(app.state, "chat_call", None)
        if fn is not None:
            return fn(prompt, model, thread)
        fn = getattr(app.state, "chat_fn", None)
        if fn is not None:
            return fn(prompt, model, thread)
        raise RuntimeError("chat_call not configured")

    @app.post(
        "/api/ocr-analyze",
        dependencies=[Depends(require_token)],
        response_model=OverlayOcrAnalyzeResponse,
    )
    def ocr_analyze(payload: OverlayOcrAnalyzeRequest) -> dict[str, Any]:
        lines = _parse_ocr_lines(payload.lines)
        text = str(payload.text or "").strip()
        if not text and lines:
            text = "\n".join(line["text"] for line in lines)
        if not text:
            raise HTTPException(status_code=422, detail="texto OCR vazio")
        if len(text) > 12000:
            text = text[:12000]
        image = payload.image if isinstance(payload.image, dict) else {}
        try:
            img_w = int(image.get("w") or 0) or 1024
            img_h = int(image.get("h") or 0) or 768
        except (TypeError, ValueError):
            img_w, img_h = 1024, 768
        img_w = max(64, min(img_w, 16384))
        img_h = max(64, min(img_h, 16384))
        city = str(payload.city or "").strip() or detect_city(lines)
        system = (
            "Você analisa OCR da tela do Albion Online. "
            "Responda SOMENTE JSON válido, sem markdown. "
            'Formato: {"player":"nick se visível","map":"mapa/local se visível",'
            '"open_ui":"inventory|bank|market|map|chest|craft|none",'
            '"hovered_item":"item sob mouse/tooltip se visível",'
            '"item_query":"nome buscável pt-br (ex: madeira t4)",'
            '"item_id":"T?_... ou vazio","city":"cidade mercado se visível",'
            '"action":"buy|sell|flip|check","prices_seen":[],'
            '"chat":[{"nick":"","msg":""}],'
            '"translation":"tradução pt-br de chat/msg estrangeiro",'
            '"advice":"frase curta pt-br do que fazer"}. '
            "Chat espanhol/inglês -> translation. Campo desconhecido = vazio/[]."
        )
        prompt = (
            system
            + "\n\nCIDADE_DO_USUARIO: "
            + (city or "?")
            + "\n\nTEXTO_OCR:\n"
            + text
            + "\n\nJSON:"
        )
        model = settings.chat_model
        try:
            out = _chat_call(prompt, model, "ocr")
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(status_code=502, detail=f"falha ao analisar OCR: {exc}") from exc
        out = (out or "").strip()
        m = re.search(r"\{.*\}", out, re.S)
        obj: dict[str, Any] = {}
        if m:
            try:
                obj = json.loads(m.group(0))
            except Exception:
                obj = {}
        if not obj:
            obj = {
                "item_query": "",
                "item_id": "",
                "city": city,
                "action": "check",
                "prices_seen": [],
                "translation": "",
                "advice": out[:300],
            }
        meta = {
            "player": str(obj.get("player") or ""),
            "map": str(obj.get("map") or ""),
            "open_ui": str(obj.get("open_ui") or "none"),
            "city": str(obj.get("city") or city),
            "item_query": str(obj.get("item_query") or ""),
            "item_id": str(obj.get("item_id") or ""),
            "hovered_item": str(obj.get("hovered_item") or ""),
            "action": str(obj.get("action") or "check"),
            "advice": str(obj.get("advice") or ""),
            "chat": obj.get("chat") if isinstance(obj.get("chat"), list) else [],
        }
        translation = str(obj.get("translation") or "")
        anns = build_annotations(
            lines,
            img_w,
            img_h,
            translation=translation,
            advice=meta["advice"],
            city=meta["city"],
            item=meta["item_id"],
        )
        return {
            "ok": True,
            "model": model,
            "agent": settings.chat_agent,
            "result": obj,
            "meta": meta,
            "translation": translation,
            "anns": anns,
            "image": {"w": img_w, "h": img_h},
        }
