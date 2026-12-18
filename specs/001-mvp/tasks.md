# Tasks: Albion Harness MVP — Web Dashboard

**Input**: `specs/001-mvp/{spec,plan,data-model,research}.md` · contracts `contracts/openapi.yaml`  
**Tests**: TDD mandatory (constitution II).

## Phase 1: Setup

- [x] T001 Create `pyproject.toml` (uv, py>=3.11, deps fastapi/uvicorn/httpx/pydantic/typer; dev pytest, ruff; script `albion-harness = albion_harness.cli:app`)
- [x] T002 Create package skeleton `src/albion_harness/__init__.py` (`__version__`), `.gitignore` (data/, .venv, __pycache__), `tests/__init__.py`
- [x] T003 [P] Create `specs/001-mvp/contracts/openapi.yaml`, `quickstart.md`, `checklists/requirements.md`

## Phase 2: Foundational

- [x] T004 [P] `tests/test_cache.py` (red) then `src/albion_harness/cache.py`: SQLite `Cache` with `set(key,payload,ttl)`, `get(key)` → `(payload, fresh: bool)` | None, `init_schema()`
- [x] T005 [P] `tests/test_config.py` (red) then `src/albion_harness/config.py`: `Settings` from env (`HARNESS_TOKEN`, `HARNESS_PORT=8765`, `PRICE_TTL=300`, `AODP_BASE`, `GAMEINFO_BASE`, `DB_PATH`), `ensure_token()` persists generated token in `data/token`

## Phase 3: US1 — Dashboard reachable from Windows and Mac (P1)

- [x] T006 `tests/test_api.py::test_health_no_auth` (red) → `src/albion_harness/api.py` `create_app()` with `/api/health`
- [x] T007 `tests/test_api.py::test_protected_routes_401` (red) → optional token gate (`HARNESS_TOKEN`; cookie `harness_token` or header `X-Harness-Token`), disabled when token empty
- [x] T008 `tests/test_api.py::test_dashboard_html` (red) → `src/albion_harness/web/index.html` PT-BR dashboard (search, prices, flip, token prompt on 401, vanilla JS, no CDN)
- [x] T009 `src/albion_harness/cli.py`: `albion-harness serve --host 0.0.0.0 --port 8765`; `tests/test_cli.py::test_serve_help`
- [x] T010 Verify live: `curl /api/health` on Mac and from `ssh windows` to `http://192.168.15.4:8765/api/health`

## Phase 4: US2 — Item search + prices (P1)

- [x] T011 [P] `tests/test_items.py` (red) → `src/albion_harness/items.py`: seed base IDs, Gameinfo fetch (localizedNames, tier, enchantments), `Catalog.search(q, limit)`, `Catalog.ensure(unique_name)`
- [x] T012 [P] `tests/test_aodp.py` (red) → `src/albion_harness/aodp.py`: `parse_prices`, `has_data` rule, gzip header, throttle >= 0.7s between calls, `fetch_prices(item, cities, quality)` with cache + stale fallback
- [x] T013 `tests/test_api.py::test_items_endpoint`, `::test_prices_endpoint`, `::test_prices_upstream_down_stale` (red) → wire `/api/items`, `/api/prices`
- [x] T014 `cli.py catalog sync` populates catalog from seed list

## Phase 5: US3 — Flip calculator (P2)

- [x] T015 `tests/test_flip.py` (red) → `src/albion_harness/flip.py` pure `routes(prices, tax=0.08, extra_cost=0)`; BM uses `buy_price_max`; ranked by profit desc; empty → `[]`
- [x] T016 `tests/test_api.py::test_flip_endpoint` (red) → wire `/api/flip`

## Phase 6: Polish

- [x] T017 `ruff check .` clean; `pytest` green
- [x] T018 Live smoke: catalog sync, search "bolsa", prices, flip; browser check Mac + Windows
- [x] T019 Update tasks/spec status, quickstart verified

## Phase 7: Token-free LAN access

- [x] T020 Default open access on LAN: `Settings.token` empty → no auth; `HARNESS_TOKEN` env opts back into token gate; `serve` prints access mode
- [x] T021 `tests/test_api.py::test_open_access_when_token_empty` (red) → green; dashboard loads app directly without token prompt
- [x] T022 Align FR-003 in `spec.md` + `quickstart.md`; remove `data/token` runtime file; restart server and re-smoke Mac + Windows

## Phase 8: Teste completo (smoke + E2E)

- [x] T023 API battery (20 casos): health, items (PT-BR/EN/ID/limit/vazio/inexistente/sem q), prices (normal, enchant, desconhecido, sem param), flip (tax 8%/0/20%+custo/desconhecido/tax inválido), /, rota inexistente, docs, favicon
- [x] T024 Carga: 40 requests concorrentes (20 threads) → 40×200 em 1,60s
- [x] T025 Token gate opt-in em instância separada (`HARNESS_TOKEN`): 401 sem token, 200 header/cookie corretos, 401 header errado, health e `/` abertos
- [x] T026 UI E2E no navegador: busca "espada" → T4_MAIN_SWORD → preços 8 cidades → flip Bridgewatch→Caerleon 7.728,08 (120,02%); alterar taxa 0.2 + custo 100 → 5.780,2 (89,77%) ✓; busca inexistente → "nenhum item encontrado"; console sem erros
- [x] T027 Windows battery: health 200/97ms, items 200/14ms, prices 200/12ms, flip 200/16ms; enchant T5_MAIN_SWORD@2 ok (1 cidade, sem rota)
- [x] T028 `catalog sync` idempotente (5,3s, pula existentes, 165 bases / ~633 itens); `catalog search bolsa` ok; 0 erros/500 no log

## Phase 9: Teste de features (uso real no navegador)

- [x] T029 Busca: PT-BR ("elmo", "armadura", "poção"), EN ("sword"), ID ("T4_BAG"), maiúsculas ("BOLSA"), 1 char e vazio
- [x] T030 Preços: item com dados parciais, item só com ordens de compra (T4_BAG@2), enchant, data "Atualizado"
- [x] T031 Flip pela UI: seleção, recálculo com taxa/custo, item sem rota (T4_BAG@2), item com buy-order no BM (T4_2H_AXE)
- [x] T032 Inputs inválidos: taxa > 1 e custo extra < 0 → mensagem legível; XSS no campo de busca não executa
- [x] T033 Bugs achados e corrigidos: (a) 422 mostrava "[object Object]" → agora msg legível; (b) busca <2 chars mantinha resultados antigos → agora "digite ao menos 2 caracteres"; (c) preço 0 aparecia como "0 prata" → agora "—"; (d) resposta atrasada sobrescrevia resultado do recálculo → sequência de request id por bloco
- [x] T034 Re-teste no navegador pós-correção: bugs confirmados corrigidos; fluxo completo T4_BAG (taxa 15% + custo 50 → 674,05 / 26,96%, 4 rotas) ok

## Phase 10: Madeira / recursos

- [x] T035 Busca por sinônimos PT-BR ("madeira"→tronco, "pedra", "minério", "couro", "fibra", "poção", "comida", "montaria") + busca sem acento ("pocao"); testes em `test_items.py`
- [x] T036 Catálogo ganhou recursos encantados `T{t}_{WOOD,ORE,HIDE,FIBER,ROCK}_LEVEL{1,2,3}` (T4–T8, +75 itens, sync 3m28s)
- [x] T037 Teste de uso: buscar "madeira", abrir T4_WOOD, preços Lymhurst 83/74, rotas Bridgewatch→Lymhurst 3,36 (4,6%); AODP sem dados para encantados (gap upstream)
- [ ] T038 (futuro) Calculadora "vender aqui": sobrescrever anúncio / venda imediata por cidade

## Phase 11: Redesign UI/UX do dashboard

- [x] T039 Layout 2 colunas: sidebar com busca + filtros (tiers T2–T8, encantamento) + lista selecionável; main com empty state + atalhos ("Bolsa", "Madeira", ...)
- [x] T040 Item view: cabeçalho com badges, 3 cards de resumo (comprar mais barato, venda imediata, melhor flip)
- [x] T041 "Vender aqui": cidade (persistida) + quantidade + taxa → anúncio mais barato, sugerido (−1 prata), venda imediata, total líquido, melhor cidade fora
- [x] T042 Preços: cidade do usuário destacada, idade relativa ("há 14 h"), tabela ordenada Caerleon→Black Market
- [x] T043 Flips: destaque "sua cidade"/"→ sua cidade", parâmetros taxa/custo, motivo quando vazio
- [x] T044 UX: debounce na busca, `/` foca busca, Esc limpa, Enter busca/recalcula, preferências em localStorage (cidade, último item), health com dot
- [x] T045 Testado no navegador: 170 T4_WOOD em Lymhurst → total líquido 12.824,8; Thetford → 14.858; taxa 20% → 11.152; filtros T6/.1; console 0 erros

## Dependencies

Setup → Foundational → US1 → US2 → US3. T004/T005 and T011/T012 can run in parallel.

## Phase 12 — UI medieval + terminal de mercado
- [x] T046 Tema medieval/fantasy Albion (serif, dourado, moldura dupla, ornamentos ◆, cresta)
- [x] T047 Endpoint `/api/history` + gráfico SVG (linha/área/volume, tooltip, timeframes 1h/6h/1d, fallback de cidade)
- [x] T048 Livro de ofertas (asks/bids/spread), ticker, 6 stats, seleção de cidade no gráfico
- [x] T049 UX: Enter seleciona 1º resultado, scroll ao item, fallback de referência sem dado local, clamp eixo Y >=0
- [x] T050 Redesign "trading terminal": market bar + tape por cidade, painéis dark/grid, preço/volume verde-vermelho, last-price tag, depth bars, spread/ask/bid, labels de mercado

## Phase 13 — SPA React + ferramentas + overlay (2026-12-18)

- [x] T051 Migrar UI para React+Vite+Tailwind (`webapp/` build em `src/albion_harness/web/dist`), FastAPI servindo SPA em `/`, `/app/*`, `/tools`, `/live`; `/overlay` mantém `overlay.html` legado.
- [x] T052 Restaurar ferramentas na SPA: flip/calc, ouro, top mercado, watchlist CRUD, alertas, intel jogador (`/api/player`), chat (`/api/chat`) sem JSON cru.
- [x] T053 Gráfico de preço multi-cidade (linhas por cidade + volume + tooltip + eixo tempo/preço + linha último preço) com janela 1D/7D/14D/30D e foco por cidade.
- [x] T054 Live `/live` mostra estado do overlay (`/api/overlay/state`); overlay Windows envia status/city/lines.
- [x] T055 Overlay Windows: `SetWindowPos(HWND_TOPMOST,...)` no sync/show; build/deploy em `C:\Users\Public\albion-overlay\`; task `AlbionHarnessOverlay` iniciada.
- [x] T056 Remover HTMLs estáticos antigos (`index.html`, `tools.html`, `live.html`); manter `overlay.html`.
- [x] T057 Correção runtime: item page quebrava com `rangeDays is not defined` no bundle servido; rebuild+restart corrigiu (validado com Playwright).
- [ ] T058 "Data client" AFM completo (paridade total de ingest/UX do AFM) — parcial: overlay OCR+HUD+estado e APIs existem; falta cliente/ingest dedicado.
- [ ] T059 Validação visual final no browser do usuário (hard refresh) e confirmação de z-order do overlay sobre o Albion em sessão interativa.

## Status

MVP + SPA React entregues em 2026-12-18: `pytest` 85 passed, `ruff` clean.
Servidor ativo em `0.0.0.0:8765` (bundle SPA atual). Overlay Windows compilado/deployado e processo ativo.
Pendências: paridade "data client" AFM completa e validação visual final Windows/jogo.
