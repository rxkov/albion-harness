# Plan: 003 Radar Intel

## Abordagem
- Reusar FastAPI + SQLite cache + JSON local (`data/`).
- Reusar Gameinfo para player lookup (já usado pelo projeto).
- Reusar AODP para preços/alertas.
- Lógica pura em `src/albion_harness/intel.py` com TDD.

## Componentes
- `intel.py`: score de perigo determinístico.
- `api.py`: endpoints player danger/kills, watchlist, alerts, ignore list.
- `tests/test_intel.py`, `tests/test_api_intel.py`: cobertura.

## Riscos
- Gameinfo instável/rate-limit: responder erro claro/404 lógico.
- Dados incompletos de player: score deve degradar (não quebrar).
- Packet-radar features completas exigem captura nativa: registradas como fora de escopo.

## Status
- [x] Constitution alinhada ao uso local/experimental
- [x] Player scan/danger/kills
- [x] Watchlist/alerts
- [ ] Ignore list
- [ ] UI painel intel/alerts
