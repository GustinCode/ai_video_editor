# Video Editor AI — Pipeline Single-Agent para Vídeos Virais (IG & FB)

Aplicação CLI determinística em Python que transforma um **tema em texto** e uma **proporção de tela** em um vídeo `.mp4` finalizado dentro dos padrões técnicos e estéticos do **Instagram e Facebook**, orquestrando localmente:

1. **Impeccable (`skills/impeccable_director.py`)**: Roteiro viral, copy enxuto, direção de arte editorial e regras anti-slop.
2. **Piper TTS + Auto-Editor + Mixer FFmpeg (`audio-pipeline/`)**: Narração neural local PT-BR, corte inteligente de silêncios e mixagem de trilha sonora com *Sidechain Auto-Ducking*.
3. **WhisperX / Faster-Whisper (`audio-pipeline/transcribe_words.py`)**: Extração de timestamps exatos por palavra para legendas dinâmicas.
4. **Manim Community + HyperFrames + Remotion (`manim-scenes/` & `video-engine/`)**: Diagramas técnicos vetoriais e composição React quadro a quadro.
5. **Taste Skill + FFmpeg (`skills/taste_qa.py`)**: Auditoria visual (WCAG, *Safe Zones*, *Frame 0*) e exportação final (`H.264 High`, `yuv420p`, `8–12 Mbps`, `AAC-LC 48 kHz`, `-14 LUFS`).

---

## Como Executar

### 1. Modo Interativo
```bash
./.venv/bin/python main.py
```

### 2. Linha de Comando Direta
```bash
# Apenas narração (ou fallback seguro caso /assets/music esteja vazio)
./.venv/bin/python main.py --topic "Como funciona o DNS" --ratio 9:16

# Sorteando trilha de uma categoria específica com auto-ducking (volume base 15%)
./.venv/bin/python main.py --topic "Como funciona o DNS" --ratio 9:16 --music tech-lo-fi --music-volume 0.15

# Seleção automática de categoria pelo tema do vídeo
./.venv/bin/python main.py --topic "Arquitetura de APIs modernas" --ratio 4:5 --music auto

# Passando o caminho direto de um arquivo .mp3 ou .wav
./.venv/bin/python main.py --topic "Produtividade para devs" --ratio 1:1 --music ./assets/music/energetic/minha_faixa.mp3
```

---

## Biblioteca de Trilha Sonora (`/assets/music`)

Adicione arquivos `.mp3` ou `.wav` **livres de direitos autorais** (*royalty-free*) nas subpastas de clima:

- `assets/music/energetic/` — Ritmo acelerado, dicas rápidas e alta energia
- `assets/music/tech-lo-fi/` — Beats lo-fi e synth suave para código, redes e tutoriais técnicos
- `assets/music/cinematic/` — Ambiência profunda para ciência, história e negócios
- `assets/music/viral-beat/` — Bases rítmicas modernas para Reels e Stories

> **Dica para testes rápidos:** Você pode gerar 4 faixas instrumentais procedurais livres de direitos diretamente nas pastas usando:
> ```bash
> ./.venv/bin/python audio-pipeline/seed_royalty_free_samples.py
> ```
> Caso as pastas estejam vazias ou `--music` não seja informado, o sistema opera automaticamente em **fallback seguro** apenas com a voz narrada.

### Regras de Mixagem Inteligente (`audio-pipeline/music_mixer.py`)
- **Loop / Corte Exato:** Faixas curtas entram em loop contínuo (`-stream_loop -1`); faixas longas são cortadas na duração exata da locução.
- **Auto-Ducking (`sidechaincompress`):** A trilha reduz suavemente o ganho sempre que há voz ativa e retorna ao volume base (`--music-volume`, padrão `0.15`) nas pausas e transições.
- **Envelopes Suaves (`afade`):** *Fade-in* de `0.5s` no início e *fade-out* de `1.8s` no encerramento.
- **Loudness Broadcast:** Normalização integrada em **`-14 LUFS`** (`TP=-1.5 dBTP`) sem *clipping*.

---

## Saída Final
Os vídeos prontos são exportados automaticamente em `./output/` no padrão:
`YYYY-MM-DD_HH-MM_<slug-do-tema>_<proporcao>.mp4`
