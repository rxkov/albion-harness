# 002 - AFM Feature Clone (reimplementação)

## Objetivo
Reimplementar o conjunto de ferramentas do Albion Free Market no harness local, em PT-BR, sem copiar código/assets proprietários. Reusar ao máximo: FastAPI, AODP, gameinfo, ao-bin-dumps, render.albiononline.com, UI existente.

## Fontes de dados
- AODP West `https://west.albion-online-data.com/api/v2`: `/stats/prices`, `/stats/history`, `/stats/gold.json`, `/stats/view/{item}`.
- Gameinfo `https://gameinfo.albiononline.com/api/gameinfo`: `/items/{id}/data` (craft reqs, item power, enchantments), `/search`, `/players/{id}`, `/events`, `/battles`.
- ao-bin-dumps (GitHub raw, cache local): `formatted/items.json`, `formatted/world.json`.
- Ícones: `https://render.albiononline.com/v1/item/{ID}.png?quality={q}`.

## Princípios
- Zero código de terceiros copiado; deps atuais (httpx/fastapi/uvicorn/pydantic) apenas.
- Cálculos puros com TDD (`tests/test_calculators.py`).
- Funciona sem login/assinatura; estado local (localStorage) para favoritos/portfolio/specs.
- Degradação graciosa quando upstream falta (cache/stale).
- PT-BR default.

## Módulos
- `items.py` (expand): catálogo + carga items.json (lazy/download/cache) + metadados (tier, enchant, craftingRequirements).
- `aodp.py` (expand): gold history, view/top.
- `calculators.py` (novo): craft/refine profit, transmute, upgrade/enchant, salvage, RRR, journal, study, repair, item power, transport/teleport, farming.
- `api.py` (expand): endpoints por ferramenta.
- `web/` páginas: index (dashboard/pricecheck), gold, flipper, transport, crafting, refining, transmutation, journals, study, rrr, repair, itempower, farming, destiny, mounts, worldmap, builds(local), specs(local).

## Fases / cobertura
- F0 Dados: items.json loader + cache; gold endpoint; item data endpoint. [impl]
- F1 Mercado: pricecheck (já), gold, top traded, upgrade calc, salvage, awakened (calc local).
- F2 Comércio: flipper (já), EMV flipper, trade routes, transport calc, portfolio local.
- F3 Fabricação: crafting/refining, simple, transmutation, profitable crafts, artifact melding (simplificado), journals, study, RRR.
- F4 Cultivo: farming/breed calc; tracker local manual.
- F5 Mapas: world map (world.json) + pathfind simples, teleport, mounts.
- F6 PvP/Meta: builds local, item power, repair, loot logger local, meta items (por eventos), tier list manual.
- F7 Extras: destiny calc, your specs local, spreadsheet CSV export, articles/changelog estático.

## Fora de escopo (substituto local)
- Login/assinatura/patreon/referral/discord bot/data client AFM privado.
- Flips "privados" multiusuário (local only).
- Auto tracking por data client (import/manual).

## Status
- [x] Spec criada
- [x] Constitution ajustada (local/experimento, pode copiar/reusar código)
- [x] F0 parcial: /api/gold, item data/meta, cache
- [x] F1 parcial: preço/histórico/flip/oportunidades
- [x] F3 parcial: calculadoras (craft/transmute/upgrade/transport/journal/repair/item power)
- [x] Intel local: /api/player, /api/player/danger, /api/player/kills, watchlist/alerts
- [ ] F2/F4/F5/F6/F7: rotas de transporte avançadas, farming, mapas, builds/meta completos

