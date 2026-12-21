from __future__ import annotations

import re
import subprocess
import time
from typing import Any, Protocol

import httpx
from fastapi import HTTPException


class ChatProvider(Protocol):
    def chat(self, prompt: str, model: str, thread: str = "geral") -> str: ...


class OpenCodeChatProvider:
    def __init__(self, settings, state: Any):
        self.settings = settings
        self.state = state

    def _ensure_ready(self) -> str:
        base = self.settings.opencode_base.rstrip("/")
        try:
            with httpx.Client(timeout=2.0) as client:
                r = client.get(f"{base}/global/health")
                if r.status_code == 200:
                    return base
        except Exception:
            pass

        if not self.settings.chat_autostart:
            raise HTTPException(
                status_code=503,
                detail=(
                    "chat indisponível: opencode não está acessível. "
                    "Inicie manualmente com 'opencode serve --port 4097 --hostname 127.0.0.1' "
                    "ou habilite HARNESS_CHAT_AUTOSTART=1."
                ),
            )

        port = base.rsplit(":", 1)[-1]
        if not port.isdigit():
            port = "4097"
        subprocess.Popen(
            ["opencode", "serve", "--port", port, "--hostname", "127.0.0.1"],
            cwd=str(getattr(self.settings, "workdir", ".") or "."),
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

    def chat(self, prompt: str, model: str, thread: str = "geral") -> str:
        base = self._ensure_ready()
        if "/" in model:
            provider_id, model_id = model.split("/", 1)
        else:
            provider_id, model_id = "opencode-free", model

        thread = re.sub(r"[^A-Za-z0-9_@:-]", "_", (thread or "geral"))[:64] or "geral"
        ephemeral = thread == "ocr"
        sessions = getattr(self.state, "chat_sessions", None)
        if sessions is None:
            sessions = {}
            self.state.chat_sessions = sessions

        def _delete_session(c: httpx.Client, sid: str) -> None:
            try:
                c.delete(f"{base}/session/{sid}")
            except Exception:
                pass

        before_ids: set[str] = set()
        with httpx.Client(timeout=float(self.settings.chat_timeout or 20.0)) as client:
            session_id = None if ephemeral else sessions.get(thread)
            if session_id:
                chk = client.get(f"{base}/session/{session_id}")
                if chk.status_code != 200:
                    session_id = None
                    sessions.pop(thread, None)
            if not session_id:
                before = client.get(f"{base}/session")
                if before.status_code == 200:
                    try:
                        before_ids = {
                            str(it.get("id") or "")
                            for it in (before.json() or [])
                            if isinstance(it, dict)
                        }
                    except Exception:
                        before_ids = set()
                body = {"title": f"Albion Harness - {thread}"}
                agent = (self.settings.chat_agent or "").strip()
                if agent:
                    body["agent"] = agent
                created = client.post(f"{base}/session", json=body)
                if created.status_code >= 400:
                    raise RuntimeError(
                        f"session_create {created.status_code}: {created.text[:300]}"
                    )
                data = created.json()
                session_id = (
                    data.get("id")
                    or data.get("sessionID")
                    or data.get("session", {}).get("id")
                )
                if not session_id:
                    raise RuntimeError(f"session_create sem id: {data}")
                if not ephemeral:
                    sessions[thread] = session_id

            payload = {
                "parts": [{"type": "text", "text": prompt}],
                "model": {"providerID": provider_id, "modelID": model_id},
            }
            if self.settings.chat_agent:
                payload["agent"] = self.settings.chat_agent
            r = client.post(f"{base}/session/{session_id}/message", json=payload)
            if r.status_code >= 400:
                try:
                    client.delete(f"{base}/session/{session_id}")
                except Exception:
                    pass
                sessions.pop(thread, None)
                r2 = client.post(
                    f"{base}/session",
                    json={"title": f"Albion Harness - {thread} (retry)"},
                )
                if r2.status_code >= 400:
                    raise RuntimeError(f"session_retry_create {r2.status_code}: {r2.text[:300]}")
                d2 = r2.json()
                session_id = d2.get("id") or d2.get("sessionID") or d2.get("session", {}).get("id")
                if not session_id:
                    raise RuntimeError(f"session_retry sem id: {d2}")
                if not ephemeral:
                    sessions[thread] = session_id
                r = client.post(f"{base}/session/{session_id}/message", json=payload)
                if r.status_code >= 400:
                    raise RuntimeError(f"message {r.status_code}: {r.text[:400]}")

            try:
                data = r.json()
            except Exception:
                raise RuntimeError("resposta não-JSON do opencode: " + r.text[:300])
            parts = (data.get("parts") or []) if isinstance(data, dict) else []
            text = ""
            for p in parts:
                if isinstance(p, dict) and p.get("type") == "text":
                    text = p.get("text") or text
            if not text and isinstance(data, dict):
                info = data.get("info") or {}
                if isinstance(info, dict) and info.get("error"):
                    raise RuntimeError("opencode error: " + json_dumps_safe(info.get("error")))
            if not text:
                raise RuntimeError("resposta vazia do opencode: " + json_dumps_safe(data)[:400])

            if ephemeral and session_id:
                _delete_session(client, session_id)
                try:
                    after = client.get(f"{base}/session")
                    if after.status_code == 200:
                        for it in (after.json() or []):
                            if not isinstance(it, dict):
                                continue
                            sid = str(it.get("id") or "")
                            title = str(it.get("title") or "")
                            is_ours = title.startswith("Albion Harness - ")
                            if sid and sid not in before_ids and is_ours:
                                _delete_session(client, sid)
                except Exception:
                    pass
            return text


def json_dumps_safe(value: Any) -> str:
    import json

    try:
        return json.dumps(value, ensure_ascii=False)
    except Exception:
        return str(value)


def build_chat_provider(name: str, settings, state: Any) -> ChatProvider:
    key = (name or "opencode").strip().lower()
    if key in {"opencode", "open-code", "default"}:
        return OpenCodeChatProvider(settings, state)
    raise ValueError(f"unknown chat provider: {name}")
