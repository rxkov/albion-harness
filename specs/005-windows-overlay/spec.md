# Spec 005 — Overlay Windows (Albion Online)

## Objetivo
Overlay nativo para o cliente Albion Online no Windows: janela transparente, topmost e
click-through cobrindo o retângulo do jogo (fullscreen borderless), que captura a tela,
roda OCR local (WinRT), envia o texto para a API do harness (`/api/ocr-analyze`), desenha
anotações sobre o jogo (HUD, badges de player/item, caixa de tradução do chat) e espelha
tudo em `/live` via `POST /api/overlay/state`.

## Componentes
- `windows/AlbionOverlay.cs` — WinForms C# 5 (.NET Framework 4.x, compilado com `csc.exe`).
  - Acha o cliente por processo (`Albion-Online`, `Albion-Online_BE`, `Albion Online`) +
    classe `UnityWndClass`; acompanha `GetClientRect`/`ClientToScreen`.
  - `WS_EX_LAYERED | WS_EX_TRANSPARENT | WS_EX_TOOLWINDOW | WS_EX_NOACTIVATE` (click-through
    por padrão), `TransparencyKey` (1,2,3) para o fundo.
  - `SetWindowDisplayAffinity(WDA_EXCLUDEFROMCAPTURE=0x11)` para a própria captura
    (`Graphics.CopyFromScreen` em `cap.png`) não enxergar o overlay (evita loop de OCR).
  - OCR via `windows/ocr_json.ps1` (WinRT `Windows.Media.Ocr`) → `ocr.json`
    `{width,height,lines:[{text,x,y,w,h}]}`.
  - Loop de captura/OCR a cada `--interval` (default 3s) em thread própria; análise
    (`POST /api/ocr-analyze`) e tradução (`POST /api/translate`, fallback Google) assíncronas;
    HUD (`POST /api/overlay/hud`) debounced por (cidade,item,player) a cada 20s.
  - Desenho: HUD (topo-esquerdo, abaixo do retrato: status, cidade/mapa, UI, player, perigo,
    item/mercado, conselho IA, atalhos), badge do player ancorado à linha OCR do nick,
    badge do item ancorado à linha do item ou cursor, caixa CHAT com tradução sobre o retângulo
    do chat, caixas de debug de OCR (`B`).
  - Atalhos (Ctrl+Shift): `O` ocultar/mostrar, `T` click-through on/off, `B` caixas OCR,
    `H` HUD, `X` sair.
  - Args: `--base <url> --token <t> --work <dir> --interval <s> --preview`.
  - `--preview` gera `preview.png` (último `cap.png` + camada do overlay) para QA visual.
- `windows/ocr_json.ps1` — OCR WinRT com bounding boxes por linha.
- `windows/build.ps1` — compila com csc, copia arquivos para `%PUBLIC%\albion-overlay` e
  (re)agenda a task `AlbionHarnessOverlay` (`/IT /RU <user>`) na sessão interativa.
- API (`src/albion_harness/api.py`):
  - `POST /api/ocr-analyze` — aceita `{lines,text,image:{w,h},city}`; devolve
    `{meta,translation,anns,image}`. Sessão do modelo é efêmera (uma por análise) e só
    mensagens novas do assistente contam (evita resposta velha/contexto acumulado).
  - `GET/POST /api/overlay/state` — último snapshot (linhas, anotações, meta, hud) + `age`.
  - `POST /api/overlay/hud` — preços AODP, melhores ask/bid, flips, scan do player, perigo
    e `advice` de mercado.
  - `GET /overlay`, `GET /live`.

## Requisitos funcionais
1. Deve rodar no desktop interativo do usuário (task agendada `/IT`), não na sessão SSH.
2. Não deve abrir janela visível na taskbar nem capturar cliques quando click-through.
3. A captura do OCR não pode incluir o próprio overlay.
4. Deve atualizar `/api/overlay/state` periodicamente mesmo durante análise/tradução.
5. Chat em língua estrangeira deve gerar caixa de tradução; chat pt-br não gera ruído.
6. Moeda/tela fora do jogo: se o cliente não estiver presente, esconder overlay e reportar
   status "aguardando Albion Online...".

## Critérios de aceite (verificados em 2026-12-18)
- [x] `csc.exe` compila sem erros; processo sobe na sessão 1 (`schtasks /Run`).
- [x] `cap.png` captura o jogo sem artefatos do overlay (WDA funcionando).
- [x] OCR real (Fort Sterling, banco) → `lines` e `meta.player/map/open_ui/city` corretos em estado fresco.
- [x] `POST /api/overlay/hud` com item retorna `best_sell`, `best_buy`, `flips`, `advice`.
- [x] `preview.png` mostra HUD e badges renderizados sobre o jogo.
- [x] `pytest` 80 passed; `ruff check` limpo.
- [ ] Validação visual ao vivo da caixa CHAT (depende de chat estrangeiro na tela) e do
      badge de item (depende de tooltip/mercado aberto).

## Fora de escopo
- Injeção no processo do jogo / leitura de memória.
- Automação de input no jogo.
- Distribuição fora da máquina local do usuário.
