# Feature Specification: Albion Harness MVP — Web Dashboard

**Feature Branch**: `001-mvp`  
**Created**: 2026-12-17  
**Status**: Draft  
**Input**: Operator request: functional MVP where the web server is reachable from the browser on
both Windows and Mac; no third-party code; permissive (MIT/BSD/Apache) dependencies only; SDD + TDD.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Dashboard reachable from Windows and Mac (Priority: P1)

The operator starts the harness on the Mac and opens the dashboard from the Mac browser and from
the Windows browser (same LAN), seeing a PT-BR page with a health indicator and a token prompt.

**Why this priority**: It is the explicit minimum acceptance bar. Without it nothing else is usable.

**Independent Test**: Start the server bound to `0.0.0.0:8765`; `GET /api/health` returns 200 from
localhost; the same URL on `http://192.168.15.4:8765` returns 200 from the Windows host; the
dashboard HTML loads in both browsers after entering the token.

**Acceptance Scenarios**:

1. **Given** the server is running, **When** the operator requests `/api/health`, **Then** it
   returns `{"status":"ok", "version": ...}` with HTTP 200 without authentication.
2. **Given** no valid token, **When** the operator requests `/` or `/api/prices`, **Then** the
   page shows a token prompt / the API returns 401.
3. **Given** a valid token, **When** the operator opens `/`, **Then** the PT-BR dashboard renders
   with search, results and health visible.
4. **Given** the server is running on the Mac, **When** the Windows browser opens
   `http://192.168.15.4:8765/`, **Then** the same dashboard is served.

### User Story 2 — Item search and live prices (Priority: P1)

The operator types an item name (PT-BR or English) or ID, picks an item, and sees current sell/buy
prices across the main cities and the Black Market, with timestamp and a clear "sem dados" state.

**Why this priority**: Prices are the core value; everything else (flips, guides) builds on them.

**Independent Test**: `GET /api/items?q=bolsa` returns matching items with PT-BR names;
`GET /api/prices?item=T4_BAG&cities=Caerleon,Bridgewatch` returns one row per city with prices,
timestamps and `has_data` flags, served from cache on the second call.

**Acceptance Scenarios**:

1. **Given** a query with a PT-BR or ID fragment, **When** `/api/items` is called, **Then** it
   returns matching items (`unique_name`, `name_pt`) and never calls the upstream for an empty query.
2. **Given** a valid item, **When** `/api/prices` is called, **Then** each city has
   `sell_price_min`, `buy_price_max`, timestamps and `has_data=false` when all prices are zero;
   data older than the configured TTL is refreshed.
3. **Given** the AODP upstream is down, **When** cached data exists, **Then** the response is served
   with `stale=true`; without cache the API returns 502 with a clear error.

### User Story 3 — Flip calculator (Priority: P2)

The operator picks an item and sees the best buy-city → sell-city (including Black Market) trades
with market tax, station/transport cost if provided, profit and ROI, sorted by profit per unit.

**Why this priority**: Turns raw prices into a decision; deterministic and easily tested.

**Independent Test**: Unit tests with exact numbers: buy 1000 in Caerleon, sell 1500 in Black Market,
tax 8% (`1500*0.92 - 1000 = 380`), ROI = 38%; sells with zero buy price are excluded.

**Acceptance Scenarios**:

1. **Given** valid prices for at least two cities, **When** `/api/flip?item=T4_BAG` is called,
   **Then** it returns ranked routes with `buy_city`, `sell_city`, `buy_price`, `sell_price`,
   `net_sell`, `profit`, `roi_pct`.
2. **Given** a custom tax rate or extra cost, **When** provided, **Then** the calculation uses them
   exactly; defaults are 8% market tax (4% for Black Market is configurable) and 0 extra cost.
3. **Given** an item with no data, **When** `/api/flip` is called, **Then** it returns an empty
   list with a `reason` instead of fabricating numbers.

### Edge Cases

- Item with only sell or only buy orders in a city → do not fabricate the missing side.
- Empty search query or query shorter than 2 characters → return `[]` without upstream call.
- AODP rate limit hit → back off, serve cache as stale, never loop retries.
- Token missing/wrong → 401 for APIs, prompt on the HTML page.
- Server started on a machine without network → health still 200, price endpoints report upstream error.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Server binds `0.0.0.0` on a configurable port (default 8765) and serves both HTML and JSON.
- **FR-002**: `GET /api/health` is unauthenticated and returns status + version.
- **FR-003**: By default the server is open on the LAN (no token) for zero-friction access. If
  `HARNESS_TOKEN` is set in the environment, `/api/*` except `/api/health` requires it via the
  `X-Harness-Token` header (the page shows a token prompt on 401) or a `harness_token` cookie.
- **FR-004**: `GET /api/items?q=` searches a local item catalog (PT-BR + English names) populated
  from Gameinfo; results are cached and the catalog is refreshable via CLI.
- **FR-005**: `GET /api/prices?item=&cities=` returns per-city prices from AODP West with TTL cache
  (SQLite) and `stale` flag; respects AODP gzip + rate limit.
- **FR-006**: `GET /api/flip?item=&tax=&extra_cost=` computes ranked flip routes deterministically.
- **FR-007**: Dashboard is PT-BR, vanilla JS, same-origin, works in current Chrome/Firefox on
  Windows and Safari/Chrome on macOS; no external CDN.
- **FR-008**: No secrets in repo; data/cache under gitignored `data/`.
- **FR-009**: CLI `albion-harness serve` and `albion-harness catalog sync` exist via Typer.

### Key Entities

- **Item**: `unique_name`, `name_pt`, `name_en`, `tier`, `enchantment`, `category`.
- **Price**: `item_id`, `city`, `quality`, `sell_price_min`, `buy_price_max`, `sell_price_min_date`,
  `buy_price_max_date`, `has_data`.
- **FlipRoute**: `buy_city`, `sell_city`, `buy_price`, `sell_price`, `net_sell`, `profit`, `roi_pct`.
- **CacheEntry**: key, payload JSON, fetched_at, ttl.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- `GET /api/health` returns 200 from Mac and from Windows (`curl` on `192.168.15.4:8765`).
- Dashboard loads in the browser of both machines and shows a live price for a searched item.
- Second call to `/api/prices` for the same item is served from cache (<50 ms, no upstream call).
- Flip math matches hand-computed examples exactly in unit tests.
- `ruff check .` and `pytest` pass with no skipped core tests.

## Assumptions

- Server host is the Mac (`192.168.15.4`) for the MVP; Windows is a client. Host is configurable.
- Windows and Mac share the `192.168.15.0/24` LAN; macOS firewall allows inbound 8765.
- AODP West and Gameinfo are reachable without authentication; no game client is required for MVP.
- Chat/opencode, session telemetry and crafting calculators are out of scope for this feature.
