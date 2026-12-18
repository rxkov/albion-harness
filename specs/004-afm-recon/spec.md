# Feature Specification: AFM Recon + Feature Parity (local)

**Feature Branch**: `004-afm-recon`  
**Created**: 2026-12-18  
**Status**: In progress  
**Source**: recon/OSINT público em `https://albionfreemarket.com/pt-br` (robots/sitemap/home/assets)

## Recon (evidência)

- `robots.txt`: permite crawl; sitemap index `https://albionfreemarket.com/sitemap_index.xml`.
- Sitemaps expõem rotas de produto (106 no `sitemap_main.xml`), incluindo:
  - Mercado: `/pricecheck`, `/gold-price`, `/flipper`, `/emv-flipper`, `/topitems`
  - Craft/eco: `/crafting`, `/refining-calculator`, `/transmutation-calculator`, `/artifact-melding-calculator`, `/journals`, `/study-calculator`, `/resource-return-rate-calculator`, `/repaircost`, `/salvage-calculator`, `/upgrade-calculator`, `/destiny-calculator`, `/itempower`
  - Transporte/farming: `/transport`, `/traderoutes`, `/farming`, `/farming-tracker`
  - Meta/local: `/builds`, `/yourspecs`, `/portfolio`, `/loot-logger`, `/metaitems`, `/awakened-items`
  - Conteúdo: `/articles`, `/changelog`, `/albion-map`, `/albionmaps`
- Assets públicos extraídos (amostra): `assets/img/icons/afm-logo-96.webp`, `assets/img/gallery/home/tools/*.webp`, `assets/img/flips/*.webp`.
- Endpoints internos da AFM não foram expostos no HTML estático/chunks públicos (SPA minificada); integração do harness usa fontes públicas AODP/Gameinfo/render.

## Requisitos

- **FR-001**: Copiar/adaptar features AFM como ferramentas locais (sem revenda/sem código proprietário copiado).
- **FR-002**: Expor mapa de features e rotas vistas em `/api/features`.
- **FR-003**: Disponibilizar assets extraídos localmente em `/assets/afm/*`.
- **FR-004**: Endpoints locais para calculadoras/mercado/intel/armazenamento local.
- **FR-005**: Export CSV de preços.

## Implementado nesta iteração

- [x] Recon sitemap/rotas/assets
- [x] Assets AFM baixados para `src/albion_harness/web/assets/afm/`
- [x] `/api/features` (mapa fonte->implementação)
- [x] `/api/gold`, `/api/item/{id}`, `/api/market/top`, `/api/export/prices`
- [x] `/api/calc` (craft/transmute/upgrade/salvage/transport/emv_flip/repair/item_power/destiny/premium)
- [x] CRUD local: `/api/builds`, `/api/specs`, `/api/portfolio`, `/api/lootlog`
- [x] Página `/tools`

## Pendente (próximas iterações)

- [ ] UI dedicada por ferramenta (craft/refine/transmute/farming/builds)
- [ ] Rotas de trade multi-item com peso/tempo
- [ ] Import/normalização de dumps ao-bin-dumps para catálogo completo offline
- [ ] Mapas/world.json/pathfind local
- [ ] Meta items por eventos Gameinfo com cache
