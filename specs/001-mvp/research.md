# Research: Albion Harness MVP

## Data sources (validated 2026-12-17)

### AODP — Albion Online Data Project (West)
- Base: `https://west.albion-online-data.com`
- Endpoint: `GET /api/v2/stats/prices/{itemIds}.json?locations={cities}&qualities={q}`
- Returns JSON array: `item_id, city, quality, sell_price_min, sell_price_min_date,
  sell_price_max, sell_price_max_date, buy_price_min, buy_price_min_date, buy_price_max,
  buy_price_max_date`. Zero price + `0001-01-01T00:00:00` means no data.
- Requires gzip (`Accept-Encoding: gzip`; server answers gzip anyway); limits: <=100 req/min,
  <=300 req/5min; URL must stay under 4096 chars. Cache results locally.
- Empty prices are normal for sparse items; UI must show "sem dados".
- Data is public community-uploaded data; consumed over HTTP only (no client code reused).

### Gameinfo — item metadata + PT-BR names
- `GET https://gameinfo.albiononline.com/api/gameinfo/items/{uniqueName}/data`
- Returns `localizedNames` (includes `PT-BR`, `EN-US`), `tier`, `enchantmentLevel`, `categoryId`,
  `craftingRequirements`, and `enchantments.enchantments[]` with higher enchant levels.
- No bulk list endpoint (`/items` → 404). Catalog is built from a curated seed list of base IDs
  owned by this repo, one request per base ID, expanded lazily by ID lookup.
- `GET /api/gameinfo/search?q=` only returns guilds/players (not items).

### Rejected
- `ao-bin-dumps` → no license (GitHub API `license: None`); excluded by constitution.
- AFM / AlbionDataAvalonia → third-party code; excluded.

## Market math
- Market tax default 8% (configurable; Black Market 4% is a common value).
- `net_sell = sell_price * (1 - tax)`; `profit = net_sell - buy_price - extra_cost`;
  `roi_pct = profit / buy_price * 100` (None when buy_price <= 0).
- Only consider `sell_price_min > 0` and `buy_price_max > 0`; buy in the city with lowest
  `sell_price_min` (listing you buy from), sell where `sell_price_max` is highest (Black Market
  uses `buy_price_max`? — for MVP we treat `sell_price_min` at destination as the sale price,
  matching AODP semantics: sell orders you list under, buy orders you sell into at BM).
  For the Black Market, sale price is `buy_price_max` (BM buy orders). Implement: destination
  price = `buy_price_max` if city == Black Market and > 0 else `sell_price_min`.

## Networking / access
- Mac host `192.168.15.4`; Windows `192.168.15.8`; ping 0% loss. Mac is a MacBook Air M1 (sleep →
  use `caffeinate -s`). macOS firewall may prompt on first bind to 0.0.0.0.
- `opencode serve` 1.19.6 has a documented session API (no `/v1`) — chat is out of MVP scope.
