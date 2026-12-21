# Overlay Protocol v1

Contrato versionado para `POST/GET /api/overlay/state`.

## Envelope (v1)

Campos principais (todos opcionais no POST; servidor normaliza defaults):

- `version` (int, default `1`)
- `ts` (server-set)
- `status` (string: `idle|live|...`)
- `city` (string)
- `item` (string, normalizado para uppercase)
- `player` (string)
- `ui` / `open_ui` (string; aliases aceitos)
- `lines` (array, máx 300)
- `anns` (array, máx 20)
- `meta` (objeto)

Campos extras são tolerados e preservados quando seguros.

## Exemplo (POST /api/overlay/state)

```json
{
  "version": 1,
  "status": "live",
  "city": "Lymhurst",
  "item": "T4_BAG",
  "player": "Rx",
  "ui": "market",
  "lines": [
    {"text": "Lymhurst Market", "x": 10, "y": 20, "w": 120, "h": 14}
  ],
  "anns": [],
  "meta": {"map": "Lymhurst"}
}
```

## Resposta (GET /api/overlay/state)

Retorna o último estado normalizado + `age` (segundos desde `ts`).

```json
{
  "ok": true,
  "version": 1,
  "ts": 1766340000.0,
  "age": 1.2,
  "status": "live",
  "city": "Lymhurst",
  "item": "T4_BAG",
  "player": "Rx",
  "ui": "market",
  "open_ui": "market",
  "lines": [],
  "anns": [],
  "meta": {"map": "Lymhurst"}
}
```

## Erros

Payload inválido retorna `422` com `detail` acionável (ex.: `lines deve ser uma lista`).
