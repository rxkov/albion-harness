from __future__ import annotations

from typing import Any


def danger_score(player: dict[str, Any]) -> dict[str, Any]:
    """Heuristic danger score from public player stats (local-only, best-effort)."""
    fame = int(player.get("killFame") or 0)
    ratio = float(player.get("fameRatio") or 0)
    avg_ip = int(player.get("avgIp") or 0)
    total = int(player.get("totalValue") or 0)
    score = 0
    reasons: list[str] = []
    if fame >= 10_000_000:
        score += 3
        reasons.append("kill fame muito alta")
    elif fame >= 1_000_000:
        score += 2
        reasons.append("kill fame alta")
    elif fame >= 100_000:
        score += 1
        reasons.append("kill fame relevante")
    if ratio >= 5:
        score += 2
        reasons.append("ratio PvP agressivo")
    elif ratio >= 2:
        score += 1
        reasons.append("ratio PvP positivo")
    if avg_ip >= 1400:
        score += 2
        reasons.append("IP médio alto")
    elif avg_ip >= 1100:
        score += 1
        reasons.append("IP médio moderado")
    if total >= 5_000_000:
        score += 2
        reasons.append("loot equipado caro")
    elif total >= 1_000_000:
        score += 1
        reasons.append("loot equipado relevante")
    level = "baixo"
    if score >= 6:
        level = "alto"
    elif score >= 3:
        level = "medio"
    return {"score": score, "level": level, "reasons": reasons}
