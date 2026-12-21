# Albion Harness

Local market harness for **Albion Online (West)** with a web dashboard (React + Vite + Tailwind), a FastAPI backend, and a Windows overlay for in-game screen/OCR reading.

> Local/experimental project. No third-party code copied; it integrates public data/tools (AODP/Gameinfo) and local tooling.

## Features

- **Web dashboard (SPA)**: market catalog/search, item page with multi-city price chart, city book (ask/bid/spread).
- **Price chart**: per-city lines, volume bars, tooltip, time/price axes, last-price line, 1D/7D/14D/30D windows.
- **Tools**: flip calculator, gold, market top, watchlist/alerts, CSV export, player intel, chat assistant.
- **Live overlay**: `/live` page shows real-time state sent by the Windows overlay (`/api/overlay/state`).
- **Windows overlay (WinForms/.NET)**: captures Albion screen, OCRs text, detects city/item/UI, posts state and renders HUD.
- **i18n**: English / Portuguese / Spanish UI selector (localStorage).

## Architecture

```mermaid
flowchart LR
  subgraph Clients["Clients"]
    BMac["Mac/Windows Browser\n(React SPA)"]
    BWin["Windows Browser\n(/live)"]
    OV["Windows Overlay\nAlbionOverlay.exe (.NET WinForms)"]
  end

  subgraph Host["Mac host (LAN) 192.168.15.4:8765"]
    API["FastAPI\nsrc/albion_harness/api.py"]
    SPA["Static SPA build\nwebapp/dist served by FastAPI"]
    AODP["AODP client\nsrc/albion_harness/aodp.py"]
    ITEMS["Item catalog/search\nsrc/albion_harness/items.py"]
    FLIP["Flip math\nsrc/albion_harness/flip.py"]
    CACHE[("SQLite cache\ndata/harness.db")]
    W["watchlist.json\ndata/"]
  end

  subgraph External["External public sources"]
    AODPAPI["Albion Online Data Project\nwest.albion-online-data.com"]
    GAMEINFO["Albion Gameinfo / item renders"]
    OPENCODE["Local opencode\n(configured model)"]
  end

  BMac -->|HTTP /#/*| SPA
  BMac -->|/api/*| API
  BWin -->|/live + /api/overlay/state| API
  OV -->|POST /api/overlay/state\nGET /api/overlay/hud / prices / player| API

  API --> SPA
  API --> AODP
  API --> ITEMS
  API --> FLIP
  AODP --> CACHE
  API --> W
  AODP -->|prices/history/gold| AODPAPI
  ITEMS -->|names/icons| GAMEINFO
  API -->|/api/chat| OPENCODE
```

## Overlay flow (Windows)

```mermaid
sequenceDiagram
  autonumber
  participant G as Albion Online (Unity)
  participant O as AlbionOverlay.exe
  participant OCR as Tesseract/ocr_json.ps1
  participant H as Harness API (Mac:8765)
  participant UI as Web /live (SPA)

  loop each tick
    O->>G: find window + capture screen
    O->>OCR: extract OCR lines/text
    OCR-->>O: OCR lines
    O->>O: detect city/item/UI/chat
    O->>H: POST /api/overlay/state (status, city, item, lines, ...)
    O->>H: GET /api/overlay/hud (optional)
    H-->>O: HUD/prices/advice
    O->>O: render topmost overlay
  end

  UI->>H: GET /api/overlay/state (poll)
  H-->>UI: current state
```

## Price/history flow

```mermaid
flowchart TD
  U["User opens item"] --> P["GET /api/prices?item=..."]
  U --> H["GET /api/history?item=...&time_scale=..."]
  P --> C{"Cache TTL valid?"}
  H --> C2{"Cache TTL valid?"}
  C -- yes --> R1["Return cache"]
  C -- no --> A1["AODP /api/v2/stats/prices"]
  C2 -- yes --> R2["Return cache"]
  C2 -- no --> A2["AODP /api/v2/stats/history"]
  A1 --> N["Normalize by city/quality"]
  A2 --> N2["Normalize city series"]
  N --> S[("SQLite cache")]
  N2 --> S
  S --> R1
  S --> R2
```

## Project structure

```text
src/albion_harness/
  api.py            # FastAPI + routes + SPA serving
  aodp.py           # AODP client (prices/history/gold) + cache
  items.py          # item catalog/search
  flip.py           # flip route math
  intel.py          # player danger heuristic
  web/dist/         # SPA build output (generated)
  web/overlay.html  # legacy overlay HTML
webapp/             # React + Vite + Tailwind SPA source
windows/            # AlbionOverlay.cs + build.ps1 + ocr_json.ps1
tests/              # pytest
specs/              # product/tech specs
```

## Run (Mac host)

```bash
uv sync
uv run albion-harness serve --host 0.0.0.0 --port 8765
# open http://127.0.0.1:8765
```

Build SPA:

```bash
cd webapp
npm install
npm run build
```

## Windows overlay

On Windows (PowerShell):

```powershell
powershell -ExecutionPolicy Bypass -File .\windows\build.ps1 -Base http://192.168.15.4:8765
```

The script compiles with .NET Framework `csc.exe`, copies to `C:\Users\Public\albion-overlay\`, and creates/runs the `AlbionHarnessOverlay` scheduled task.

## Main endpoints

- `GET /api/health`
- `GET /api/catalog`
- `GET /api/prices?item=T4_BAG&quality=1`
- `GET /api/history?item=T4_BAG&time_scale=6`
- `GET /api/flip?item=T4_BAG`
- `GET /api/opportunities`
- `GET /api/gold`
- `GET /api/player?name=...`
- `POST /api/chat`
- `GET/POST /api/watchlist`, `GET /api/alerts`
- `GET/POST /api/overlay/state`, `POST /api/overlay/hud`

## Quality

```bash
uv run ruff check src tests
uv run pytest -q
cd webapp && npm ci && npm run build
```

CI (GitHub Actions): `.github/workflows/ci.yml` runs ruff + pytest + webapp build on push/PR to `main`.

## Status / known gaps

- [x] React SPA (dark trading layout) for home/market/item/tools/live.
- [x] Multi-city chart with volume/tooltip/time windows.
- [x] Player intel + chat + watchlist/alerts in UI.
- [x] Windows overlay builds/deploys and posts state to `/live`.
- [x] Basic EN/PT/ES i18n.
- [ ] Full AFM "Data Client" parity (dedicated ingest/client UX).
- [ ] Final visual QA in user browser (hard refresh) and in-game z-order confirmation.
- [ ] Chat response depends on local `opencode`/model availability.

## License

Internal/experimental. Check Albion/AODP/Gameinfo data terms before commercial redistribution.


## Smoke local (API + SPA + overlay state)

Com o servidor rodando (`python -m albion_harness serve --db data/harness.db --port 8765`):

```bash
./scripts/smoke.sh http://127.0.0.1:8765
```

O smoke cobre: `/api/health`, catalog, prices, watchlist CRUD, overlay state (POST/GET) e raiz web.

Notas:
- `SMOKE_CURL_TIMEOUT` (default 15s) controla timeout de cada request.
- `SMOKE_STRICT=1` faz o passo de `/api/prices` falhar se o upstream AODP estiver indisponível (por padrão ele marca `SKIP` com diagnóstico, pois depende de rede externa).
- Para CI/validação sem rede externa, use o smoke pytest: `uv run pytest -q tests/test_api_smoke.py`.

## Observabilidade mínima

- `/api/health` retorna versão, horário, acessibilidade do DB e config de upstream (sem segredos/token).
- Logs estruturados por request de API: método, path, status e `duration_ms`.
## Config (env)

- `HARNESS_TOKEN`: token de acesso da API/UI (quando definido, endpoints protegidos exigem token).
- `HARNESS_CORS_ORIGINS`: lista CSV de origens CORS permitidas. Quando `HARNESS_TOKEN` está definido e a var não é informada, o padrão fica restrito a localhost.
- `HARNESS_CHAT_ENABLED`: `1/0` habilita/desabilita `/api/chat` (default: `1`).
- `HARNESS_CHAT_AUTOSTART`: `1` permite auto-iniciar `opencode serve` localmente; default `0` (sem auto-start implícito).
- `HARNESS_OPENCODE_BASE`: base URL do opencode local (default: `http://127.0.0.1:4097`).
- `HARNESS_CHAT_MODEL`: modelo usado no chat.
- `HARNESS_CHAT_AGENT`: agente opencode (opcional).
- `HARNESS_CHAT_TIMEOUT`: timeout (s) das chamadas ao opencode.
- `HARNESS_CHAT_COOLDOWN`: cooldown padrão (s) em rate limit.
