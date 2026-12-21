from __future__ import annotations

import re
import time
from typing import Any

from fastapi import Depends, HTTPException

from albion_harness.api.chat_provider import OpenCodeChatProvider


def register(app, require_token):
    settings = app.state.settings
    aodp = app.state.aodp

    def _get_provider():
        provider = getattr(app.state, "chat_provider", None)
        if provider is None:
            provider = OpenCodeChatProvider(settings, app.state)
            app.state.chat_provider = provider
        return provider

    @app.post("/api/chat", dependencies=[Depends(require_token)])
    def chat(payload: dict[str, Any]) -> dict[str, Any]:
        if not settings.chat_enabled:
            raise HTTPException(
                status_code=503, detail="chat desabilitado (HARNESS_CHAT_ENABLED=0)"
            )
        message = str(payload.get("message") or "").strip()
        if not message:
            raise HTTPException(status_code=422, detail="mensagem vazia")
        thread = str(payload.get("thread") or "geral").strip()[:32] or "geral"
        if not re.match(r"^[A-Za-z0-9_@:-]{1,32}$", thread):
            raise HTTPException(status_code=422, detail="thread inválida")
        cooldown = int(payload.get("cooldown_sec") or settings.chat_cooldown_default or 0)
        cooldown = max(0, min(3600, cooldown))
        last = getattr(app.state, "chat_last", None)
        if last is None:
            last = {}
            app.state.chat_last = last
        now = time.time()
        prev = float(last.get(thread) or 0)
        if cooldown and (now - prev) < cooldown:
            wait = int(cooldown - (now - prev))
            return {
                "ok": True,
                "skipped": True,
                "reason": "cooldown",
                "wait_sec": wait,
                "thread": thread,
                "answer": f"Aguardando cooldown ({wait}s) antes de nova análise no OCR.",
            }
        last[thread] = now
        context = payload.get("context") or {}
        item = str(context.get("item") or "").strip()
        city = str(context.get("city") or "").strip()
        question = str(context.get("question") or message).strip()

        market_block = ""
        gold_block = ""
        if item:
            try:
                snap = aodp.fetch_prices(item)
                rows = sorted(
                    [r for r in snap.get("cities", []) if r.get("sell_price_min", 0) > 0],
                    key=lambda r: r["sell_price_min"],
                )[:5]
                if rows:
                    lines = [
                        (
                            f"- {r['city']}: venda_min {r['sell_price_min']} prata "
                            f"(ask age {r.get('sell_price_min_date','?')})"
                        )
                        for r in rows
                    ]
                    market_block = "Dados de mercado (AODP, ao vivo/cache):\n" + "\n".join(lines)
            except Exception:
                market_block = "(não consegui puxar preços agora)"
        try:
            g = aodp.fetch_gold(count=3)
            if g.get("latest"):
                gold_block = f"Ouro (AODP): {g['latest']['price']} prata (t {g['latest']['time']})"
        except Exception:
            pass

        prompt = f"""Você é um especialista em Albion Online.
Temas: mercado, crafting, rotas, black market, PvP, fama, builds, economia.
Responda em português, direto e prático. Use os dados de mercado quando fizer sentido.

Cidade foco: {city or "(não informada)"}
Item foco: {item or "(não informado)"}
{gold_block}
{market_block}

Pergunta do usuário: {question}
"""
        model = str(payload.get("model") or settings.chat_model)
        try:
            out = _get_provider().chat(prompt, model, thread=thread)
        except HTTPException:
            raise
        except Exception:
            raise HTTPException(
                status_code=503,
                detail="falha ao chamar opencode: serviço indisponível ou timeout",
            ) from None

        return {"ok": True, "answer": out, "model": model, "thread": thread}
