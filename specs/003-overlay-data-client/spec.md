# Spec 003 — Windows Overlay & Data Client

## Status
Partially implemented.

## Goal
Provide a Windows in-game overlay that reads Albion screen state and feeds the harness; evolve toward AFM-like data client.

## Implemented
- WinForms overlay (`windows/AlbionOverlay.cs`) captures screen, runs OCR (`ocr_json.ps1`), detects city/item/chat context.
- Posts state to `POST /api/overlay/state`; web `/live` polls it.
- Requests HUD advice from `/api/overlay/hud`.
- Topmost positioning via `SetWindowPos(HWND_TOPMOST,...)`.
- Build/deploy script (`windows/build.ps1`) creates scheduled task.

## Missing (AFM data-client parity)
- Dedicated data-client mode/UX (install/run/status like AFM).
- Robust market-order ingestion pipeline from game UI to backend.
- Player/session identity and secure pairing.
- Packaging/signing/auto-update.

## Acceptance
- Overlay process runs on Windows interactive session.
- `/api/overlay/state` updates while Albion is visible.
- `/live` reflects status/city/lines.
- Overlay remains above game window (z-order validation).
