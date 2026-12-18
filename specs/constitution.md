# albion-harness Constitution

## Core Principles

### I. Código Livre para Reuso Local
Este projeto é um experimento pessoal/local. Todo código pode ser copiado, adaptado e reutilizado.
Código de terceiros, snippets, referências e implementações podem ser incorporados quando úteis.
Não há objetivo de revenda, distribuição comercial ou produto SaaS; o harness roda apenas na infra
local do operador (Mac/Windows/LAN).

### II. Test-First para Lógica Central
Mudanças de comportamento devem vir com teste quando houver lógica testável. Cálculos de mercado
(preço, taxa, lucro, cache) devem ter testes unitários com números exatos. HTTP externo não é
chamado em testes unitários; usar fakes/mocks.

### III. Local-First, LAN-First
Sem cloud obrigatória, sem telemetria, sem upload de dados. O servidor deve ser acessível no Mac e
no Windows da rede local. Segredos/tokens ficam em env/arquivos locais gitignored, nunca no repo.

### IV. Números Honestos
Cálculos são determinísticos em Python. Dado faltante/velho deve aparecer como faltante/velho, nunca
inventado. UI/LLM não chutam preço.

### V. Simples, Observável, Incremental
Sem scaffolding vazio. Preferir código pequeno e legível. API JSON clara, `ruff` limpo, type hints
em funções públicas. Cada incremento deve ser verificável. Spec/plan/tasks atualizados junto.

## Restrições Técnicas

- **Linguagem:** Python >=3.11, `uv`.
- **Stack:** FastAPI + Uvicorn, httpx, pydantic, Typer, HTML/JS vanilla.
- **Storage:** SQLite/cache e arquivos em `data/` (gitignored).
- **Layout:** `src/albion_harness/`, `tests/`.
- **Fontes de dados:** AODP, Gameinfo, render.albiononline.com e dumps públicos quando necessário.

## Workflow

1. Especificar comportamento/aceite.
2. Planejar impacto técnico.
3. Implementar com testes.
4. Verificar com `ruff`/`pytest` e smoke local.

## Governance

Esta constituição reflete o objetivo atual: experimento local, sem revenda, com liberdade de copiar e
adaptar código. Emendas são feitas editando este arquivo.

**Version**: 2.0.0 | **Ratified**: 2026-12-17 | **Last Amended**: 2026-12-18
