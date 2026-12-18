# Data Model: Albion Harness MVP

## SQLite (`data/harness.db`)

### table `items`
| column | type | notes |
|---|---|---|
| unique_name | TEXT PK | e.g. `T4_BAG`, `T4_BAG@1` |
| base_name | TEXT | `T4_BAG` |
| name_pt | TEXT | Gameinfo `localizedNames['PT-BR']` |
| name_en | TEXT | Gameinfo `localizedNames['EN-US']` |
| tier | INTEGER | 1..8 |
| enchantment | INTEGER | 0..4 |
| category | TEXT | Gameinfo `categoryId` |
| fetched_at | REAL | epoch seconds |

### table `cache`
| column | type | notes |
|---|---|---|
| key | TEXT PK | e.g. `prices:T4_BAG:Caerleon,Bridgewatch:1` |
| payload | TEXT | JSON |
| fetched_at | REAL | epoch seconds |
| ttl | INTEGER | seconds |

### table `meta`
| column | type | notes |
|---|---|---|
| key | TEXT PK | e.g. `schema_version` |
| value | TEXT | |

## Domain objects (pydantic)

- **Item**: `unique_name`, `name_pt`, `name_en`, `tier`, `enchantment`, `category`.
- **Price**: `item_id`, `city`, `quality`, `sell_price_min`, `buy_price_max`,
  `sell_price_min_date`, `buy_price_max_date`, `has_data`.
- **PriceResponse**: `item`, `cities[]`, `stale`, `fetched_at`.
- **FlipRoute**: `buy_city`, `sell_city`, `buy_price`, `sell_price`, `net_sell`, `profit`,
  `roi_pct`, `tax`, `extra_cost`.
- **FlipResponse**: `item`, `routes[]`, `reason` (optional), `stale`.

## Rules
- Missing data is explicit: `has_data=false`, never a fabricated price.
- City set default: `Caerleon, Bridgewatch, Fort Sterling, Lymhurst, Martlock, Thetford,
  Brecilien` + `Black Market` (AODP location name `Black Market`).
- Cache TTL default 300 s for prices; catalog item TTL 24 h.
