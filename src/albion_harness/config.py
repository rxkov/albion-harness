from __future__ import annotations

import os
import secrets
from dataclasses import dataclass
from pathlib import Path

DEFAULT_AODP_BASE = "https://west.albion-online-data.com"
DEFAULT_GAMEINFO_BASE = "https://gameinfo.albiononline.com"


def _env_int(name: str, default: int) -> int:
    raw = os.getenv(name)
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    token: str = ""
    port: int = 8765
    price_ttl: int = 300
    item_ttl: int = 86400
    aodp_base: str = DEFAULT_AODP_BASE
    gameinfo_base: str = DEFAULT_GAMEINFO_BASE
    db_path: Path = Path("data/harness.db")
    data_dir: Path = Path("data")
    min_interval: float = 0.75
    chat_model: str = "opencode/iceman-free"
    opencode_base: str = "http://127.0.0.1:4097"
    chat_agent: str = "albion-market"

    @classmethod
    def from_env(
        cls,
        db_path: Path | None = None,
        data_dir: Path | None = None,
    ) -> Settings:
        db = Path(db_path) if db_path else Path(os.getenv("HARNESS_DB", "data/harness.db"))
        data = Path(data_dir) if data_dir else db.parent
        return cls(
            token=os.getenv("HARNESS_TOKEN", ""),
            port=_env_int("HARNESS_PORT", 8765),
            price_ttl=_env_int("PRICE_TTL", 300),
            db_path=db,
            data_dir=data,
            chat_model=os.getenv(
                "HARNESS_CHAT_MODEL",
                "opencode/iceman-free",
            ),
            opencode_base=os.getenv("HARNESS_OPENCODE_BASE", "http://127.0.0.1:4097"),
            chat_agent=os.getenv("HARNESS_CHAT_AGENT", "albion-market"),
        )


def ensure_token(data_dir: Path) -> str:
    env = os.getenv("HARNESS_TOKEN", "").strip()
    if env:
        return env
    data_dir = Path(data_dir)
    data_dir.mkdir(parents=True, exist_ok=True)
    token_file = data_dir / "token"
    if token_file.exists():
        token = token_file.read_text(encoding="utf-8").strip()
        if token:
            return token
    token = secrets.token_urlsafe(18)
    token_file.write_text(token + "\n", encoding="utf-8")
    return token
