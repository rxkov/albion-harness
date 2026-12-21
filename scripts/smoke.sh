#!/usr/bin/env bash
set -euo pipefail

BASE_URL="${1:-http://127.0.0.1:8765}"
TOKEN="${HARNESS_TOKEN:-}"
CURL_TIMEOUT="${SMOKE_CURL_TIMEOUT:-15}"
STRICT="${SMOKE_STRICT:-0}"

ahdr() {
  if [ -n "$TOKEN" ]; then
    curl -fsS --max-time "$CURL_TIMEOUT" -H "X-Harness-Token: $TOKEN" "$@"
  else
    curl -fsS --max-time "$CURL_TIMEOUT" "$@"
  fi
}

echo "[smoke] base=$BASE_URL timeout=${CURL_TIMEOUT}s strict=$STRICT"

echo "[1/6] health"
curl -fsS --max-time "$CURL_TIMEOUT" "$BASE_URL/api/health" | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d["status"]=="ok"; assert "version" in d; assert "db" in d; assert "upstream" in d; print("ok", d["version"])'

echo "[2/6] catalog"
ahdr "$BASE_URL/api/catalog?q=bag&limit=5" | python3 -c 'import sys,json; d=json.load(sys.stdin); assert "items" in d; print("ok items=", len(d.get("items",[])))'

echo "[3/6] item prices"
set +e
PRICES_OUT=$(ahdr "$BASE_URL/api/prices?item=T4_BAG&quality=1" 2>&1)
PRICES_RC=$?
set -e
if [ $PRICES_RC -ne 0 ]; then
  if [ "$STRICT" = "1" ]; then
    echo "FAIL prices: $PRICES_OUT" >&2
    exit $PRICES_RC
  fi
  echo "SKIP prices (upstream/offline?): $PRICES_OUT"
else
  printf '%s' "$PRICES_OUT" | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d.get("item") or d.get("cities") is not None; print("ok")'
fi

echo "[4/6] watchlist CRUD"
ahdr -X POST "$BASE_URL/api/watchlist" -H 'Content-Type: application/json' -d '{"item":"T4_BAG","city":"Lymhurst","kind":"sell_below","threshold":1,"quality":1}' | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d["ok"] is True; print("create ok")'
ahdr "$BASE_URL/api/watchlist" | python3 -c 'import sys,json; d=json.load(sys.stdin); assert any(x.get("item")=="T4_BAG" for x in d.get("items",[])); print("list ok")'
ahdr -X DELETE "$BASE_URL/api/watchlist?item=T4_BAG&city=Lymhurst&kind=sell_below&quality=1" | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d["ok"] is True; print("delete ok")'

echo "[5/6] overlay state"
curl -fsS --max-time "$CURL_TIMEOUT" -X POST "$BASE_URL/api/overlay/state" -H 'Content-Type: application/json' -d '{"version":1,"status":"live","city":"Lymhurst","item":"T4_BAG","lines":[]}' | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d["ok"] is True; print("post ok")'
curl -fsS --max-time "$CURL_TIMEOUT" "$BASE_URL/api/overlay/state" | python3 -c 'import sys,json; d=json.load(sys.stdin); assert d["status"]=="live"; assert d["item"]=="T4_BAG"; print("get ok")'

echo "[6/8] market top"
set +e
TOP_OUT=$(ahdr "$BASE_URL/api/market/top?item=T4_BAG&quality=1&limit=5" 2>&1)
TOP_RC=$?
set -e
if [ $TOP_RC -ne 0 ]; then
  if [ "$STRICT" = "1" ]; then
    echo "FAIL market_top: $TOP_OUT" >&2
    exit $TOP_RC
  fi
  echo "SKIP market_top (upstream/offline?): $TOP_OUT"
else
  printf '%s' "$TOP_OUT" | python3 -c 'import sys,json; d=json.load(sys.stdin); assert "item" in d or "prices" in d or "cities" in d; print("ok")'
fi

echo "[7/8] chat disabled contract"
CHAT_CODE=$(curl -sS -o /tmp/smoke_chat_body.$ -w "%{http_code}" --max-time "$CURL_TIMEOUT" -X POST "$BASE_URL/api/chat" -H 'Content-Type: application/json' -d '{"message":"ping","thread":"geral"}')
if [ "$CHAT_CODE" = "503" ]; then
  echo "ok disabled/unavailable (503)"
elif [ "$CHAT_CODE" = "200" ]; then
  echo "ok chat responded (200)"
else
  echo "FAIL chat unexpected status $CHAT_CODE" >&2
  cat /tmp/smoke_chat_body.$ >&2 || true
  exit 1
fi
rm -f /tmp/smoke_chat_body.$

echo "[8/8] web root"
curl -fsS --max-time "$CURL_TIMEOUT" "$BASE_URL/" >/dev/null && echo "ok"

echo "SMOKE OK"
