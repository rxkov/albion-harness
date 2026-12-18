# Feature Specification: Radar Intel (inspiração OpenRadar/ZQRadar/albion-radar.com)

**Feature Branch**: `003-radar-intel`  
**Created**: 2026-12-18  
**Status**: Draft (experimento local)  

## Contexto

Fontes analisadas (features copiadas/adaptadas como referência):
- OpenRadar (Nouuu/Albion-Online-OpenRadar): radar em tempo real via captura passiva (pcap/Photon), lista de recursos/mobs/players, alertas de ameaça, ignore list, filtros, overlay.
- ZQRadar (Zeldruck/Albion-Online-ZQRadar): radar web local, players/mobs/resources/chests/dungeons/mist portals, filtros por tier/encantamento.
- albion-radar.com (produto): overlay com players/resources/mobs/chests/dungeons/Mists/Hellgates/alertas/ignore list.

## Adaptação para este projeto

Este harness é **local-only** (Mac/Windows LAN), sem revenda. Não faz captura de pacotes do cliente do jogo.
As features são adaptadas para o que é viável com dados públicos (AODP/Gameinfo) e estado local:

## User Stories

### US1 - Player intel (Priority: P1)
Como operador, quero consultar um jogador por nick e ver risco/valor para decidir engajamento.

**Aceite**
- `GET /api/player?name=` retorna dados públicos (Gameinfo) + valor estimado do equipamento.
- `GET /api/player/danger?name=` retorna score/nível/motivos (heurística local).
- `GET /api/player/kills?name=` retorna eventos recentes (kills/deaths).

### US2 - Alertas de mercado (Priority: P1)
Como operador, quero alertas locais quando preço cruza limite.

**Aceite**
- CRUD local de watchlist (`/api/watchlist`).
- `GET /api/alerts` avalia watchlist contra preços AODP e retorna hits.
- Sem dependência externa além de AODP; estado em `data/watchlist.json`.

### US3 - Ignore list / notas locais (Priority: P2)
Como operador, quero ignorar/registrar players localmente (equivalente conceitual ao ignore list dos radars).

**Aceite**
- CRUD local `/api/ignorelist` (nome, motivo, nota).
- Persistência local em JSON gitignored.

### US4 - HUD/Overlay local (Priority: P2)
Como operador, quero ver estado rápido no overlay/live.

**Aceite**
- `/overlay` e `/live` existentes mostram estado/insights locais.
- Overlay recebe snapshot via `/api/overlay/state`.

## Fora de escopo (por enquanto)
- Captura passiva de rede/pcap/Photon decode (requer stack nativa e contexto do client).
- Posições em tempo real de players/mobs/resources no mapa.
- Integração com cliente Albion/anti-cheat bypass.
- Qualquer distribuição comercial.

## Requisitos funcionais
- **FR-001**: Endpoints de intel player funcionam sem token por padrão (ou com token se configurado).
- **FR-002**: Danger score é determinístico e testado.
- **FR-003**: Watchlist/alerts persistem localmente e são testados.
- **FR-004**: Ignore list local CRUD testado.
- **FR-005**: Nenhum segredo no repo; dados locais em `data/`.
