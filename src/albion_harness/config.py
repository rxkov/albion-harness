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


def _env_float(name: str, default: float) -> float:
    raw = os.getenv(name)
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


def _env_csv(name: str, default: list[str]) -> list[str]:
    raw = os.getenv(name)
    if raw is None:
        return list(default)
    items = [s.strip() for s in raw.split(",") if s.strip()]
    return items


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
    chat_provider: str = "opencode"
    ocr_min_interval: float = 15.0
    ocr_cache_ttl: float = 120.0
    chat_cooldown_default: int = 300
    chat_enabled: bool = True
    chat_autostart: bool = False
    chat_timeout: float = 90.0
    cors_origins: tuple[str, ...] = ("*",)

    @classmethod
    def from_env(
        cls,
        db_path: Path | None = None,
        data_dir: Path | None = None,
    ) -> Settings:
        db = Path(db_path) if db_path else Path(os.getenv("HARNESS_DB", "data/harness.db"))
        data = Path(data_dir) if data_dir else db.parent
        token = os.getenv("HARNESS_TOKEN", "")
        default_cors = ["http://127.0.0.1:8765", "http://localhost:8765"] if token else ["*"]
        cors_origins = tuple(_env_csv("HARNESS_CORS_ORIGINS", default_cors))
        return cls(
            token=token,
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
            chat_provider=os.getenv("HARNESS_CHAT_PROVIDER", "opencode"),
            ocr_min_interval=_env_float("HARNESS_OCR_MIN_INTERVAL", 15.0),
            ocr_cache_ttl=_env_float("HARNESS_OCR_CACHE_TTL", 120.0),
            chat_cooldown_default=_env_int("HARNESS_CHAT_COOLDOWN", 300),
            chat_enabled=_env_bool("HARNESS_CHAT_ENABLED", True),
            chat_autostart=_env_bool("HARNESS_CHAT_AUTOSTART", False),
            chat_timeout=_env_float("HARNESS_CHAT_TIMEOUT", 90.0),
            cors_origins=cors_origins,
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
