# REQUIREMENTS & ARQUITETURA DO PROJETO (Video Editor AI)

## 1. Diagnóstico do Ambiente Local (Verificado)
- **Sistema Operacional:** Arch Linux (`x86_64`)
- **CPU / Gráficos:** Intel Haswell-ULT Integrated Graphics (Pipeline otimizado para inferência e renderização CPU de baixa latência, `int8` / ONNX Runtime / Cairo)
- **Python do Sistema:** `Python 3.14.10` + `Python 3.12.16` (gerenciado via `uv` para máxima compatibilidade com binários científicos e multimídia)
- **Node.js & NPM:** `Node.js v24.22.3` / `npm 12.2.3`
- **FFmpeg:** `n9.1` (`libx264`, `aac`, filtro `loudnorm` EBU R128 `-14 LUFS`)
- **Bibliotecas Nativas Gráficas:** `Cairo 1.18.6`, `Pango 1.58.2`, `PangoCairo 1.58.2`, `GCC 16.2.1`, `CMake 4.5.1`
- **Git:** `2.56.1`

---

## 2. Ambientes Isolados e Mapeamento de Ferramentas

| Módulo / Diretório | Ambiente Isolado | Ferramentas Integradas | Responsabilidade no Pipeline |
| :--- | :--- | :--- | :--- |
| **`/` (CLI Orquestradora)** | `./.venv` (Python 3.14 + `rich`, `pillow`, `numpy`, `uv`) | `main.py`, `config/social_presets.py` | Interface interativa/CLI estilo Pacman/Arch Linux, gestão de proporções, Safe Zones e orquestração linear single-agent. |
| **`/skills`** | Repositórios clonados + módulos Python | **Impeccable**, **Taste Skill**, **Remotion Skills**, **HyperFrames** | `[1/5]` Direção de arte, copy viral, ritmo de cortes, anti-slop e `[5/5]` QA visual (contraste WCAG, Safe Zones, frame 0, codecs). |
| **`/audio-pipeline`** | `./audio-pipeline/.venv` (Python 3.12) | **Piper TTS / Kokoro ONNX**, **Auto-Editor**, **WhisperX / Faster-Whisper**, **FFmpeg** | `[2/5]` Síntese neural local de narração, remoção inteligente de silêncios e `[3/5]` transcrição alinhada ao nível da palavra. |
| **`/manim-scenes`** | `./manim-scenes/.venv` (Python 3.12) | **Manim Community** (Cairo/Pango) | `[4/5]` Geração programática de diagramas técnicos, fluxogramas e animações conceituais adaptadas à proporção escolhida. |
| **`/video-engine`** | `./video-engine/node_modules` (Node 24) | **Remotion 4.x**, **@remotion/captions**, **HyperFrames Motion Rules** | `[4/5]` Composição React quadro a quadro com *eases* cinematográficos, transições motivadas, integração do clipe Manim e legendas dinâmicas. |
| **`/output`** | Diretório final | **FFmpeg (`libx264` High `yuv420p` + `loudnorm`)** | `[5/5]` Vídeo MP4 pronto para Instagram e Facebook em `YYYY-MM-DD_HH-MM_<slug>_<proporcao>.mp4`. |

---

## 3. Como Executar

### Modo Interativo (Prompt de Tema + Menu de Proporção)
```bash
./.venv/bin/python main.py
```

### Modo Direto via Argumentos CLI
```bash
./.venv/bin/python main.py --topic "Como funciona o DNS na prática" --ratio 9:16 --fps 30
```

Opções de `--ratio`:
- `1` ou `9:16` — Reels / Stories (`1080x1920`, Safe Zone Topo `250px` / Base `380px` / Laterais `60px`)
- `2` ou `4:5` — Feed Retrato (`1080x1350`, Safe Zone `60px` uniforme)
- `3` ou `1:1` — Feed Quadrado (`1080x1080`, `30 fps`, Safe Zone `50px` uniforme)
- `4` ou `16:9` — Vídeo Horizontal (`1920x1080`, Safe Zone `80px` uniforme)
