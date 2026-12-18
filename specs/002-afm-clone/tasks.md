# Tasks 002

## F0 dados
- [ ] `items.py`: carregar/baixar/cachear `ao-bin-dumps/formatted/items.json` + índice por uniqueName
- [ ] `aodp.py`: `gold_history`, `top_prices`/view
- [ ] endpoint `/api/gold`, `/api/item/{id}/data`
- [ ] testes: gold parse, item meta lookup

## F1 mercado
- [ ] `/api/upgrade` (custo upgrade enchant/quality via preços)
- [ ] `/api/salvage` (retorno recursos)
- [ ] página gold + top traded + upgrade + salvage
- [ ] awakened calculator (custo/valor, local)

## F2 comércio
- [ ] `/api/transport` (lucro rota com peso/volume/tax)
- [ ] EMV flipper (buy city sell BM por EMV proxy: buy_price_max BM)
- [ ] trade routes (multi-item)
- [ ] portfolio local (localStorage)

## F3 fabricação
- [ ] `calculators.py`: craft/refine/transmute/journal/study/rrr
- [ ] `/api/craft` (usa gameinfo item data craftingRequirements)
- [ ] páginas crafting, refining, transmutation, journals, study, rrr, profitable

## F4 cultivo
- [ ] farming calc (sementes/animais) com dados estáticos mínimos + preços
- [ ] tracker local

## F5 mapas/viagem
- [ ] world.json loader + pathfind BFS
- [ ] mount/teleport calc

## F6 pvp/meta
- [ ] item power / repair / destiny calc
- [ ] builds local + meta items (eventos gameinfo)

## F7 extras
- [ ] specs local, CSV export, páginas estáticas
