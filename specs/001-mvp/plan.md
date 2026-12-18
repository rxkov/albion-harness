# Implementation Plan: Albion Harness MVP — Web Dashboard

**Branch**: `001-mvp` | **Date**: 2026-12-17 | **Spec**: [spec.md](spec.md)  
**Input**: Feature specification from `specs/001-mvp/spec.md`

## Summary

Build a small FastAPI app that serves a PT-BR dashboard and JSON API from the Mac on
`0.0.0.0:8765`, readable from the Mac and the Windows browser. The app searches items (Gameinfo,
PT-BR names), fetches market prices (AODP West, gzip, cached in SQLite) and computes flip routes
deterministically. No third-party code is copied; dependencies are MIT/BSD/Apache and the code is
ours. TDD throughout.

## Technical Context

- **Language/Version**: Python >=3.11 (local 3.14.3), managed by `uv`.
- **Dependencies**: `fastapi`, `uvicorn`, `httpx`, `pydantic`, `typer` (all MIT/BSD/Apache).
  No JS framework; inline HTML + vanilla JS. No `ao-bin-dumps` (no license).
- **Storage**: SQLite (`data/harness.db`) for catalog and price cache; files gitignored.
- **Testing**: `pytest` + `httpx` ASGI transport; upstream HTTP faked in tests.
- **Platform**: macOS host + Windows browser on LAN; also runnable on Windows later.
- **Constraints**: zero third-party code; token-gated; deterministic math; no invented data.
- **Scale**: single operator, single process, ~8 cities, low request volume.

## Constitution Check

| Gate | Status | Notes |
|---|---|---|
| I. Zero Third-Party Code | PASS | Own code; MIT/BSD/Apache deps only; no dumps client |
| II. Test-First | PASS | Tests per module before implementation |
| III. Local-First, LAN-First | PASS | Bind 0.0.0.0:8765, token, no telemetry |
| IV. Deterministic Core | PASS | `flip.py` pure functions; missing data explicit |
| V. Minimal, Observable | PASS | Small modules, JSON API, ruff clean |

## Project Structure

```text
pyproject.toml
specs/constitution.md
specs/001-mvp/{spec,plan,research,data-model,tasks,quickstart}.md
specs/001-mvp/contracts/openapi.yaml
src/albion_harness/
  __init__.py        # __version__
  config.py          # Settings from env (HARNESS_TOKEN, PORT, TTL, AODP base)
  cache.py           # SQLite cache: get/set/get_json, TTL
  items.py           # Item catalog: load/refresh from Gameinfo, search (PT-BR/EN/ID)
  aodp.py            # AODP West client: gzip, rate limit, normalize prices
  flip.py            # Pure flip math: routes, tax, extra cost, ranking
  api.py             # FastAPI app + routes + token gate + HTML dashboard
  cli.py             # Typer: serve, catalog sync, set-token? (serve)
  web/index.html     # PT-BR dashboard (vanilla JS)
tests/
  test_cache.py test_items.py test_aodp.py test_flip.py test_api.py
data/                # gitignored
```

## Contracts

`contracts/openapi.yaml` defines `/api/health`, `/api/items`, `/api/prices`, `/api/flip`, `/`.

## Risks

- macOS firewall may block 8765 → allow inbound for LAN (verified with `curl` from Windows).
- Laptop sleep → `caffeinate -s` while serving (documented in quickstart).
- AODP empty prices for sparse items → `has_data=false` and UI shows "sem dados".
- Gameinfo catalog endpoint shape → research confirms `/items/{id}/data`; bulk list built by
  probing a curated starter set and persisting discovered items, extended on demand.
