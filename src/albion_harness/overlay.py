from __future__ import annotations

import re
from typing import Any


def detect_city(lines: list[dict[str, Any]]) -> str:
    text = "\n".join(str(line.get("text", "")) for line in lines)
    cities = [
        "Fort Sterling",
        "Bridgewatch",
        "Lymhurst",
        "Martlock",
        "Thetford",
        "Caerleon",
        "Brecilien",
        "Black Market",
    ]
    for c in cities:
        if re.search(re.escape(c), text, re.IGNORECASE):
            return c
    if re.search(r"Fort\s+Sterling", text, re.IGNORECASE):
        return "Fort Sterling"
    return ""


def _bounds(items: list[dict[str, Any]]) -> dict[str, int] | None:
    if not items:
        return None
    x1 = min(int(i["x"]) for i in items)
    y1 = min(int(i["y"]) for i in items)
    x2 = max(int(i["x"]) + int(i.get("w", 0)) for i in items)
    y2 = max(int(i["y"]) + int(i.get("h", 0)) for i in items)
    return {"x": x1, "y": y1, "w": max(0, x2 - x1), "h": max(0, y2 - y1)}


def detect_chat(lines: list[dict[str, Any]], W: int, H: int) -> dict[str, int] | None:
    chat = []
    for line in lines:
        t = str(line.get("text", ""))
        x = int(line.get("x", 0))
        y = int(line.get("y", 0))
        ts = bool(re.search(r"\[\d{1,2}:\d{2}\]", t))
        chan = bool(
            re.search(
                r"\b(Global|Party|Guild|Local|Alliance|Faction|Recruit|Whisper|Say|System)\b",
                t,
                re.IGNORECASE,
            )
        )
        msg = ":" in t and x < W * 0.45 and y > H * 0.45
        if (ts or chan or msg) and x < W * 0.55 and y > H * 0.30:
            chat.append(line)
    if len(chat) < 2:
        return None
    b = _bounds(chat)
    if not b:
        return None
    # pad
    b["x"] = max(0, b["x"] - 10)
    b["y"] = max(0, b["y"] - 10)
    b["w"] = b["w"] + 20
    b["h"] = b["h"] + 20
    if b["w"] < 120 or b["h"] < 30:
        return None
    if b["y"] < H * 0.30:
        return None
    return b


def build_annotations(
    lines: list[dict[str, Any]],
    W: int,
    H: int,
    *,
    translation: str = "",
    advice: str = "",
    city: str = "",
    item: str = "",
) -> list[dict[str, Any]]:
    anns: list[dict[str, Any]] = []
    chat = detect_chat(lines, W, H)
    if chat and translation:
        anns.append(
            {
                "kind": "chat",
                "title": "CHAT",
                "body": "TR: " + (translation[:80]),
                "rect": chat,
            }
        )
    # no other annotations by default (avoid wrong random boxes)
    return anns
