# Spec 002 — Web SPA (Trading Dashboard)

## Status
Implemented (MVP+), validation pending.

## Goal
Replace static HTML pages with a React+Vite+Tailwind SPA served by FastAPI, with trading-terminal UX.

## Scope
- Routes: `#/`, `#/market`, `#/item/:id`, `#/tools`, `#/live`.
- Market home: catalog browse/search/category counts, opportunity cards.
- Item page: multi-city price chart (lines), volume bars, tooltip, time axis/price axis, last-price reference line, 1D/7D/14D/30D window, city focus.
- Tools: flip calculator, gold, market top, watchlist CRUD, alerts, player intel, chat.
- Live: overlay state view.
- No raw JSON rendered as primary UI.

## API dependencies
`/api/catalog`, `/api/prices`, `/api/history`, `/api/opportunities`, `/api/gold`, `/api/market/top`, `/api/watchlist`, `/api/alerts`, `/api/player`, `/api/chat`, `/api/overlay/state`.

## Acceptance
- `npm --prefix webapp run build` passes.
- SPA loads on `/`, `/tools`, `/live`, deep-link item route.
- Item chart renders without manual city selection.
- No `JSON.stringify` in UI source.
