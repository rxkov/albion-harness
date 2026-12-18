# Albion Harness

Harness local de mercado para **Albion Online (West)** com dashboard web (React + Vite + Tailwind), API FastAPI e overlay Windows para leitura/OCR do cliente do jogo.

> Projeto local/experimental. Não usa código de terceiros copiado; integra apenas APIs/dados públicos (AODP/Gameinfo) e ferramentas do próprio ambiente.

## O que tem

- **Dashboard web (SPA)**: catálogo/mercado, busca, página de item com gráfico multi-cidade, livro por cidade (ask/bid/spread).
- **Gráfico de preço**: linhas por cidade, volume, tooltip, eixo de tempo/preço, linha de último preço, janelas 1D/7D/14D/30D.
- **Ferramentas**: calculadora de flip, ouro (AODP), top de mercado, watchlist/alertas, export CSV, intel de jogador, chat assistente.
- **Live overlay**: página `/live` mostra estado em tempo real enviado pelo overlay Windows (`/api/overlay/state`).
- **Overlay Windows (WinForms/.NET)**: captura OCR da tela do Albion, detecta cidade/item/UI, calcula HUD local e posta estado no harness.
- **API local**: preços/histórico/flip/catálogo/watchlist/alerts/player/chat/overlay.

## Arquitetura

```mermaid
flowchart LR
  subgraph Clients["Clientes"]
    BMac["Browser Mac/Windows\n(SPA React)"]
    BWin["Browser Windows\n(SPA /live)"]
    OV["Overlay Windows\nAlbionOverlay.exe (.NET WinForms)"]
  end

  subgraph Host["Mac host (LAN) 192.168.15.4:8765"]
    API["FastAPI\nsrc/albion_harness/api.py"]
    SPA["SPA estática\nwebapp/dist servido por FastAPI"]
    AODP["Cliente AODP\nsrc/albion_harness/aodp.py"]
    ITEMS["Catálogo/itens\nsrc/albion_harness/items.py"]
    FLIP["Cálculo flip\nsrc/albion_harness/flip.py"]
    CACHE[("SQLite cache\ndata/harness.db")]
    W["watchlist.json\ndata/"]
  end

  subgraph External["Fontes externas (públicas)"]
    AODPAPI["Albion Online Data Project\nwest.albion-online-data.com"]
    GAMEINFO["Albion Gameinfo/items render"]
    OPENCODE["opencode local\n(modelo configurado)"]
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
  AODP -->|preços/histórico/ouro| AODPAPI
  ITEMS -->|nomes/ícones| GAMEINFO
  API -->|/api/chat| OPENCODE
```

## Fluxo do overlay (Windows)

```mermaid
sequenceDiagram
  autonumber
  participant G as Albion Online (Unity)
  participant O as AlbionOverlay.exe
  participant OCR as Tesseract/ocr_json.ps1
  participant H as Harness API (Mac:8765)
  participant UI as Web /live (SPA)

  loop a cada tick
    O->>G: encontra janela + captura tela
    O->>OCR: extrai linhas/texto
    OCR-->>O: linhas OCR
    O->>O: detecta cidade/item/UI/chat
    O->>H: POST /api/overlay/state (status, city, item, lines, ...)
    O->>H: GET /api/overlay/hud (opcional)
    H-->>O: HUD/prices/advice
    O->>O: renderiza overlay (topmost)
  end

  UI->>H: GET /api/overlay/state (poll)
  H-->>UI: estado atual
```

## Fluxo de preço/histórico

```mermaid
flowchart TD
  U["Usuário abre item"] --> P["GET /api/prices?item=..."]
  U --> H["GET /api/history?item=...&time_scale=..."]
  P --> C{"Cache TTL válido?"}
  H --> C2{"Cache TTL válido?"}
  C -- sim --> R1["Retorna cache"]
  C -- não --> A1["AODP /api/v2/stats/prices"]
  C2 -- sim --> R2["Retorna cache"]
  C2 -- não --> A2["AODP /api/v2/stats/history"]
  A1 --> N["Normaliza por cidade/qualidade"]
  A2 --> N2["Normaliza séries por cidade"]
  N --> S[("SQLite cache")]
  N2 --> S
  S --> R1
  S --> R2
```

## Estrutura

```text
src/albion_harness/
  api.py          # FastAPI + rotas + serving da SPA
  aodp.py         # client AODP (prices/history/gold) + cache
  items.py        # catálogo/busca de itens
  flip.py         # cálculo de rotas de flip
  intel.py        # heurística de perigo de jogador
  web/dist/       # build da SPA (gerado)
  web/overlay.html# overlay HTML legado
webapp/           # React + Vite + Tailwind (fonte da SPA)
windows/          # AlbionOverlay.cs + build.ps1 + ocr_json.ps1
tests/            # pytest
specs/001-mvp/    # spec/plan/tasks/research
```

## Rodando (Mac host)

```bash
uv sync
uv run albion-harness serve --host 0.0.0.0 --port 8765
# abrir http://127.0.0.1:8765
```

Para rebuild da SPA:

```bash
cd webapp
npm install
npm run build
```

## Overlay Windows

No Windows (PowerShell), copiar `windows/` e executar:

```powershell
powershell -ExecutionPolicy Bypass -File .\windows\build.ps1 -Base http://192.168.15.4:8765
```

O script compila com `csc.exe` (.NET Framework), copia para `C:\Users\Public\albion-overlay\` e cria/roda a task `AlbionHarnessOverlay`.

## Endpoints principais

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

## Qualidade

```bash
uv run ruff check src tests
uv run pytest -q
```

## Status / gaps conhecidos

- [x] SPA React no layout dark trading (home/market/item/tools/live).
- [x] Gráfico multi-cidade com volume/tooltip/janelas de tempo.
- [x] Intel + chat + watchlist/alerts na UI.
- [x] Overlay Windows compila/deploya e envia estado para `/live`.
- [ ] **Paridade completa "Data Client" do Albion Free Market** (ingest/UX dedicada) ainda não implementada.
- [ ] Validação visual final no browser do usuário (hard refresh) e confirmação de z-order do overlay sobre o jogo em sessão interativa.
- [ ] Chat depende do `opencode`/modelo local responder (UI/endpoint prontos).

## Licença

Uso interno/experimental. Verifique termos das fontes de dados (AODP/Gameinfo/Albion Online) antes de redistribuir/publicar comercialmente.
