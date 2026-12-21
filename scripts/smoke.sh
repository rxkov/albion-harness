#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:-http://127.0.0.1:8765}"
TOKEN="${HARNESS_TOKEN:-}"

ahdr() {
  if [ -n "$TOKEN" ]; then
    curl -fsS -H "X-Harness-Token: $TOKEN" "$@"
  else
    curl -fsS "$@"
  fi
}

echo "[smoke] base=$BASE_URL"

echo "[1/6] health"
curl -fsS "$BASE_URL/api/health" | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d["status"]=="ok"; assert "version" in d; assert "db" in d; assert "upstream" in d; print("ok", d["version"])'

echo "[2/6] catalog"
ahdr "$BASE_URL/api/catalog?q=bag&limit=5" | python3 -c 'import sys,json; d=json.load(sys.stdin); assert "items" in d; print("ok items=", len(d.get("items",[])))'

echo "[3/6] item prices"
ahdr "$BASE_URL/api/prices?item=T4_BAG&quality=1" | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d.get("item") or d.get("cities") is not None; print("ok")'

echo "[4/6] watchlist CRUD"
ahdr -X POST "$BASE_URL/api/watchlist" -H 'Content-Type: application/json' -d '{"item":"T4_BAG","city":"Lymhurst","kind":"sell_below","threshold":1,"quality":1}' | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d["ok"] is True; print("create ok")'
ahdr "$BASE_URL/api/watchlist" | python3 -c 'import sys,json; d=json.load(sys.stdin); assert any(x.get("item")=="T4_BAG" for x in d.get("items",[])); print("list ok")'
ahdr -X DELETE "$BASE_URL/api/watchlist?item=T4_BAG&city=Lymhurst&kind=sell_below&quality=1" | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d["ok"] is True; print("delete ok")'

echo "[5/6] overlay state"
curl -fsS -X POST "$BASE_URL/api/overlay/state" -H 'Content-Type: application/json' -d '{"version":1,"status":"live","city":"Lymhurst","item":"T4_BAG","lines":[]}' | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d["ok"] is True; print("post ok")'
curl -fsS "$BASE_URL/api/overlay/state" | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d["status"]=="live"; assert d["item"]=="T4_BAG"; print("get ok")'

echo "[6/6] web root"
curl -fsS "$BASE_URL/" >/dev/null && echo "ok"

echo "SMOKE OK"
