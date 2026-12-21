from __future__ import annotations

import json
import re
import subprocess
import time
from pathlib import Path
from typing import Any

import httpx
from fastapi import Depends, HTTPException


def register(app, require_token):
    settings = app.state.settings

    def _ensure_opencode() -> str:
        base = settings.opencode_base.rstrip("/")
        try:
            with httpx.Client(timeout=2.0) as client:
                r = client.get(f"{base}/global/health")
                if r.status_code == 200:
                    return base
        except Exception:
            pass

        if not settings.chat_autostart:
            raise HTTPException(
                status_code=503,
                detail=(
                    "chat indisponível: opencode não está acessível. "
                    "Inicie manualmente com 'opencode serve --port 4097 --hostname 127.0.0.1' "
                    "ou habilite HARNESS_CHAT_AUTOSTART=1."
                ),
            )

        # auto-start local opencode serve only when explicitly enabled
        port = base.rsplit(":", 1)[-1]
        if not port.isdigit():
            port = "4097"
        subprocess.Popen(
            ["opencode", "serve", "--port", port, "--hostname", "127.0.0.1"],
            cwd=str(Path.cwd()),
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
        deadline = time.time() + 15
        while time.time() < deadline:
            time.sleep(0.5)
            try:
                with httpx.Client(timeout=2.0) as client:
                    r = client.get(f"{base}/global/health")
                    if r.status_code == 200:
                        return base
            except Exception:
                pass
        raise HTTPException(
            status_code=503,
            detail="chat indisponível: falha ao iniciar opencode (autostart habilitado).",
        )

    def _opencode_chat(prompt: str, model: str, thread: str = "geral") -> str:
        base = _ensure_opencode()
        # model format: "providerID/modelID" (modelID may contain slashes)
        if "/" in model:
            provider_id, model_id = model.split("/", 1)
        else:
            provider_id, model_id = "opencode-free", model

        thread = re.sub(r"[^A-Za-z0-9_@:-]", "_", (thread or "geral"))[:64] or "geral"
        # OCR analyses are one-shot: reuse would grow context and answer from old frames
        ephemeral = thread == "ocr"
        sessions = getattr(app.state, "chat_sessions", None)
        if sessions is None:
            sessions = {}
            app.state.chat_sessions = sessions

        def _delete_session(c: httpx.Client, sid: str) -> None:
            try:
                c.delete(f"{base}/session/{sid}")
            except Exception:
                pass

        before_ids: set[str] = set()
        with httpx.Client(timeout=float(settings.chat_timeout or 20.0)) as client:
            session_id = None if ephemeral else sessions.get(thread)
            if session_id:
                chk = client.get(f"{base}/session/{session_id}")
                if chk.status_code != 200:
                    session_id = None
            if not session_id:
                r = client.post(
                    f"{base}/session",
                    json={"title": f"albion-harness:{thread}"},
                )
                r.raise_for_status()
                session_id = r.json()["id"]
                if not ephemeral:
                    sessions[thread] = session_id
            else:
                mr = client.get(f"{base}/session/{session_id}/message")
                if mr.status_code == 200 and isinstance(mr.json(), list):
                    before_ids = {
                        str(m.get("info", {}).get("id"))
                        for m in mr.json()
                        if isinstance(m, dict)
                    }

            body: dict[str, Any] = {
                "model": {"providerID": provider_id, "modelID": model_id},
                "parts": [{"type": "text", "text": prompt}],
            }
            agent = (settings.chat_agent or "").strip()
            if agent:
                body["agent"] = agent
            try:
                r = client.post(f"{base}/session/{session_id}/prompt_async", json=body)
                if r.status_code == 404:
                    # fallback endpoint name
                    r = client.post(f"{base}/session/{session_id}/message", json=body)
                    r.raise_for_status()
                    return _extract_assistant_text(r.json())
                r.raise_for_status()
            except Exception:
                if ephemeral:
                    _delete_session(client, session_id)
                raise

            deadline = time.time() + 90
            last_text = ""
            result = ""
            try:
                while time.time() < deadline:
                    time.sleep(1.0)
                    mr = client.get(f"{base}/session/{session_id}/message")
                    if mr.status_code != 200:
                        continue
                    msgs = mr.json()
                    if isinstance(msgs, dict) and "data" in msgs:
                        msgs = msgs["data"]
                    if not isinstance(msgs, list):
                        continue
                    for msg in reversed(msgs):
                        info = msg.get("info", {})
                        if info.get("role") != "assistant":
                            continue
                        if str(info.get("id") or "") in before_ids:
                            continue
                        text = _parts_text(msg.get("parts", []))
                        if text:
                            last_text = text
                        err = info.get("error")
                        if err:
                            raise RuntimeError(str(err.get("message") or err))
                        if text and info.get("time", {}).get("completed"):
                            result = text
                            break
                    if result:
                        break
                if not result:
                    if last_text:
                        result = last_text
                    else:
                        raise RuntimeError("timeout aguardando resposta do modelo")
            finally:
                if ephemeral:
                    _delete_session(client, session_id)
            return result

    def _parts_text(parts: list[dict[str, Any]]) -> str:
        out = []
        for p in parts or []:
            if p.get("type") == "text":
                t = str(p.get("text") or "").strip()
                if t:
                    out.append(t)
        return "\n".join(out).strip()

    def _extract_assistant_text(data: dict[str, Any]) -> str:
        # response from sync /message endpoint
        if isinstance(data, dict):
            parts = data.get("parts") or []
            text = _parts_text(parts)
            if text:
                return text
            info = data.get("info") or {}
            if info.get("error"):
                raise RuntimeError(str(info["error"]))
        return ""


    def _chat_call(prompt: str, model: str, thread: str = "ocr") -> str:
        fn = getattr(app.state, "chat_fn", None)
        if fn is not None:
            return fn(prompt, model, thread)
        return _opencode_chat(prompt, model, thread)


    # expose for other modules
    app.state.chat_call = _chat_call
    app.state.opencode_chat = _opencode_chat

    @app.post("/api/chat", dependencies=[Depends(require_token)])
    def chat(payload: dict[str, Any]) -> dict[str, Any]:
        if not settings.chat_enabled:
            raise HTTPException(
                status_code=503, detail="chat desabilitado (HARNESS_CHAT_ENABLED=0)"
            )
        message = str(payload.get("message") or "").strip()
        if not message:
            raise HTTPException(status_code=422, detail="mensagem vazia")
        if len(message) > 800:
            raise HTTPException(status_code=422, detail="mensagem muito longa")

        thread = str(payload.get("thread") or "geral").strip() or "geral"
        context = payload.get("context") or {}
        ctx = {
            "selected_item": context.get("selected_item"),
            "city": context.get("city"),
            "tax": context.get("tax"),
            "qty": context.get("qty"),
            "prices": context.get("prices"),
            "flip": context.get("flip"),
            "history_summary": context.get("history_summary"),
        }
        focus = str(ctx.get("focus") or "geral")
        extra = ""
        if focus == "venda":
            extra = "Foco: VENDA (onde vender, preço sugerido, líquido)."
        elif focus == "flip":
            extra = "Foco: FLIP/ARBITRAGEM (compra->venda, lucro/un, ROI, risco)."
        elif focus == "item":
            extra = "Foco: ITEM (resumo do mercado, spread, melhor ação)."
        knowledge = (
            "CONHECIMENTO DO PRODUTO (Albion Free Market / Harness): "
            "Mercado: ask=menor venda, bid=maior compra, spread=bid-ask por cidade (AODP). "
            "Flip: comprar barato e vender caro noutra cidade; considerar taxa/setup e volume. "
            "Black Market (Caerleon): compara preço de cidade vs BM. "
            "Crafting: custo=materiais+taxa+retorno; lucro=venda-custo-impostos. "
            "Refining: refino com bônus de cidade/retorno. "
            "Transmutação: trocar tier/recurso; conferir spread. "
            "Transporte: mover entre cidades; considerar peso, risco e lucro por viagem. "
            "Farming: seeds em ilha/farm plot; lucro depende de seed, tempo, foco e preço. "
            "Island/farm: foco rega seeds e nutre animais. "
            "Item Power/specs: tier, encantamento, qualidade, mastery/spec. "
            "Repair/premium/destiny board/watchlist: considerar no custo e planejamento. "
            "Seja concreto e use números do contexto."
        )
        system = (
            "Você é o assistente do Albion Harness, terminal de mercado do Albion Online (West). "
            "Responda em português, curto e prático. "
            "Use contexto AODP (preços/rotas/cidade) e o conhecimento do produto. "
            "Não invente preços. Se faltar dado, diga claramente. "
            "Dê recomendação objetiva: onde comprar/vender, lucro líquido, spread e riscos "
            "(dado velho/sem ordem). Formate valores em prata (s). " + extra + " " + knowledge
        )
        prompt = (
            system
            + "\n\nCONTEXTO (JSON):\n"
            + json.dumps(ctx, ensure_ascii=False)[:12000]
            + "\n\nPERGUNTA DO USUÁRIO:\n"
            + message
        )
        model = settings.chat_model
        try:
            out = _opencode_chat(prompt, model, thread=thread)
        except HTTPException:
            raise
        except Exception as exc:  # noqa: BLE001
            raise HTTPException(
                status_code=503,
                detail="falha ao chamar opencode: serviço indisponível ou timeout",
            ) from exc

        out = (out or "").strip()
        if not out:
            raise HTTPException(status_code=502, detail="opencode retornou resposta vazia")
        if len(out) > 4000:
            out = out[:4000] + "\n…"
        return {
            "ok": True,
            "model": model,
            "agent": settings.chat_agent,
            "thread": thread,
            "reply": out,
        }

