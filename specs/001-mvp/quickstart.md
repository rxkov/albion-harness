# Quickstart: Albion Harness MVP

## Install

```bash
cd ~/lab/albion-harness
uv sync
```

## Run (Mac host, reachable from the LAN)

```bash
caffeinate -s uv run albion-harness serve --host 0.0.0.0 --port 8765
```

Open `http://127.0.0.1:8765` — access is open on the LAN by default. Set `HARNESS_TOKEN=...`
before starting to require a token (the page then shows a token prompt).

## Verify from Windows

```bash
ssh windows "curl -s -m 5 http://192.168.15.4:8765/api/health"
```

Then open `http://192.168.15.4:8765/` in the Windows browser and enter the token.

## Populate the catalog (first run)

```bash
uv run albion-harness catalog sync
```

## API examples

```bash
curl -s "http://127.0.0.1:8765/api/items?q=bolsa"
curl -s "http://127.0.0.1:8765/api/prices?item=T4_BAG"
curl -s "http://127.0.0.1:8765/api/flip?item=T4_BAG"
```

## Test

```bash
uv run pytest -q
uv run ruff check .
```
