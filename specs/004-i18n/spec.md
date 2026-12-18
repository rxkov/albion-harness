# Spec 004 — Internationalization (i18n)

## Status
In progress.

## Goal
Support English, Portuguese, and Spanish in the web SPA.

## Scope
- Language selector in top bar.
- Persist selection (`localStorage`).
- Translation dictionary for UI labels (nav, categories, stats, tools, live, item page, messages).
- Default language: browser language mapped to `en|pt|es`, fallback `en`.

## Non-goals
- Translating upstream item names from game data (already localized where available).
- Backend message localization (API remains mostly English/structured).

## Acceptance
- User can switch EN/PT/ES.
- Selection persists after reload.
- Main navigation and core pages show translated labels.
