# Video Editor AI — Pipeline Single-Agent para Vídeos Virais (IG & FB)

Aplicação CLI em Python que transforma um tema, briefing estruturado e referências visuais locais em um vídeo `.mp4` pronto para Instagram e Facebook, usando **Storyboard Plan v1.0.0** e **Scene IR v1.0.0**.

1. **Impeccable + Storyboard Planner (`skills/impeccable_director.py` & `video_pipeline/storyboard_planner.py`)**: Estrutura narrativa, registro tipado de templates de alta retenção para IG/FB, análise determinística de referências locais (`include` vs `inspiration`) e trava contra invenção de estatísticas. A reescrita via Gemini (`GEMINI_API_KEY`) é opcional; sem ela, opera 100% offline. Quando habilitada, usa prompt e resposta JSON compactos, preserva a estrutura das cenas e reverte individualmente para o texto-base cenas que falhem nas verificações factuais.
2. **Piper TTS + Auto-Editor + Mixer FFmpeg (`audio-pipeline/`)**: Narração neural local PT-BR, corte inteligente de silêncios e mixagem de trilha sonora com *Sidechain Auto-Ducking*.
3. **WhisperX / Faster-Whisper (`audio-pipeline/transcribe_words.py`)**: Extração de timestamps exatos por palavra para legendas dinâmicas.
4. **Scene IR v1.0.0 + Manim Community + Remotion (`video_pipeline/scene_ir/`, `manim-scenes/` & `video-engine/`)**: Conversão pós-TTS para timeline determinística em quadros inteiros `[start_frame, end_frame)`, validação de contrato/capacidades, diagramas vetoriais em Manim e composição React quadro a quadro.
5. **Structural Review + Taste Skill + FFmpeg (`video_pipeline/structural_review.py` & `skills/taste_qa.py`)**: Revisão estrutural (progressão narrativa, diversidade de templates, densidade textual e *Safe Zones* da Meta), auditoria visual multi-frame (WCAG + *Frame 0*, meio e CTA) e exportação final (`H.264 High`, `yuv420p`, `8–12 Mbps`, `AAC-LC 48 kHz`, `-14 LUFS`).

Documentação arquitetural completa do Scene IR, contratos JSON Schema e matriz de capacidades: [`docs/scene_ir_architecture.md`](docs/scene_ir_architecture.md).

As ferramentas locais principais já presentes no ambiente são Remotion 4.0.548, Auto-Editor 31.11.0, Piper 1.8.0, Manim 0.22.1 e FFmpeg n9.1. Para reinstalar o backend ASR no ambiente isolado de áudio:

```bash
./audio-pipeline/.venv/bin/python -m pip install -r audio-pipeline/requirements-asr.txt
```

### Otimização de tokens e proteção factual

As chamadas opcionais ao Gemini reduzem contexto irrelevante sem truncar o tema, os fatos selecionados do briefing ou o roteiro-base. A geração do roteiro usa campos JSON curtos (`h`, `w`, `n`) e um limite de saída proporcional à quantidade de cenas. Cada cena gerada é verificada contra números, links e promessas comerciais não fundamentados; cenas inválidas mantêm o texto original. Essas verificações reduzem riscos específicos, mas não garantem a eliminação de toda alucinação.

A análise multimodal opcional (`"enable_multimodal_analysis": true`) envia imagens redimensionadas para até 512 px e limita a resposta a 120 tokens. Ela descreve elementos visuais observáveis e registra o resumo e a proveniência no storyboard; não substitui nem altera os fatos fornecidos no briefing.

---

## Como Executar

### 1. Modo Interativo
```bash
./.venv/bin/python main.py
```

### 2. Linha de Comando Direta
```bash
# Vídeo educacional vertical (Instagram/Facebook Reels)
./.venv/bin/python main.py --topic "Como funciona o DNS" --ratio 9:16

# Usando briefing JSON (Reels, Feed 4:5, diagnóstico de 5 motivos ou comercial 16:9 com referências locais)
./.venv/bin/python main.py --brief examples/brief_reels.json
./.venv/bin/python main.py --brief examples/brief_ig_before_after_reels.json
./.venv/bin/python main.py --brief examples/brief_fb_feed_checklist.json
./.venv/bin/python main.py --brief examples/brief_slow_pc_5_reasons.json
./.venv/bin/python main.py --brief examples/brief_commercial_120s.json

# Validar apenas o StoryboardPlan v1.0.0 e a revisão estrutural (sem renderizar vídeo)
./.venv/bin/python main.py --brief examples/brief_commercial_120s.json --plan-only --keep-temp

# Selecionando estrutura de roteiro e trilha sonora via CLI
./.venv/bin/python main.py --topic "Arquitetura de APIs modernas" --ratio 4:5 --template listicle --music auto
```

### 3. Testes Automatizados e Sincronia de Contratos
```bash
# Executa toda a suíte de testes (Briefs, Schemas, Versionamento, Templates, Timing, Assets e Remotion Adapter)
./.venv/bin/python -m unittest discover -s tests -v

# Regenera contratos TypeScript a partir dos JSON Schemas oficiais
./.venv/bin/python -m video_pipeline.schema_sync
```

---

## Briefing JSON, Templates IG/FB e Referências Locais

Passe `--brief caminho/brief.json` para controlar público, objetivo, tom, pontos verificados, identidade visual e referências locais:

```json
{
  "topic": "Organização financeira para autônomos",
  "ratio": "9:16",
  "duration_sec": 28,
  "template": "before_after",
  "platform": "instagram_reels",
  "audience": "profissionais autônomos no início da carreira",
  "objective": "Ensinar um primeiro passo prático",
  "tone": "claro, acolhedor e direto",
  "brand_colors": ["#19C37D", "#F5A524"],
  "before_points": ["Misturar despesas pessoais e do trabalho"],
  "after_points": ["Fluxo semanal separado e previsível"],
  "key_points": ["Separe gastos pessoais e profissionais."],
  "proof_points": [],
  "cta_button": "SALVE PARA APLICAR HOJE",
  "cta": "Salve este vídeo para consultar depois.",
  "references": [
    {
      "id": "ref_foto_01",
      "path": "references/pc_diagnostic_workstation.png",
      "usage": "include",
      "role": "photo",
      "description": "Imagem real exibida em cena media_showcase"
    },
    {
      "id": "ref_estilo",
      "path": "references/inspiration_blue_tech_mood.png",
      "usage": "inspiration",
      "role": "moodboard",
      "description": "Usada apenas para direção criativa (nunca exibida como mídia)"
    }
  ]
}
```

### Estruturas de roteiro (`--template`)
- `educational` (padrão): gancho cinético, contexto, explicação técnica em Manim e aplicação/CTA.
- `listicle`: gancho, pontos progressivos com checklist interativo (`checklist_steps`) e CTA.
- `myth_busting`: gancho, comparação Mito vs. Realidade (`comparison_split`), explicação técnica e evidência opcional.
- `product_promo`: gancho, benefícios práticos, evidência verificada opcional (jamais fabricada) e CTA.
- `before_after`: transformação Antes vs. Depois (`comparison_split` + `manim_diagram` + `checklist_steps`) de alta retenção para Reels e Feed.
- `diagnostic_reasons`: diagnóstico multi-causa (ex: 5 motivos de lentidão) combinando `kinetic_typography`, `ui_animation`, `manim_diagram`, `comparison_split`, `process_timeline` e `payoff_cta`.
- `commercial_showcase`: estrutura multi-cena (suportando vídeos longos de ~120s em `16:9` ou sociais) combinando fotos reais (`media_showcase`), comparação, diagrama técnico, checklist, logotipo e chamada comercial.

### Templates visuais de cena registrados (`SCENE_TEMPLATE_REGISTRY`)
`hero_kinetic`, `kinetic_typography`, `split_cards`, `process_timeline`, `manim_diagram`, `metrics_grid`, `ui_animation`, `comparison_split`, `checklist_steps`, `media_showcase` e `payoff_cta` (cobrindo todas as 8 famílias narrativas + encerramento CTA com 15 primitivas modulares em `video-engine/src/components/`).

---

## Capacidades Implementadas, Opcionais e Não Suportadas

- **Implementadas (offline por padrão)**: Contratos `StoryboardPlan v1.0.0` e `SceneIRDocument v1.0.0`, validação JSON Schema Draft 2020-12, registro de 8 templates visuais IG/FB, inventário determinístico de referências locais (`image`, `video`, `audio`, `document`), TTS Piper PT-BR, transcrição word-level, Manim Community, adaptador Remotion, revisão estrutural e exportação FFmpeg `-14 LUFS`.
- **Opcionais**: Reescrita textual via Gemini (`GEMINI_API_KEY`), resumo multimodal opcional de imagens (`GEMINI_API_KEY` + `"enable_multimodal_analysis": true`) com registro explícito de proveniência, e mixagem musical com auto-ducking (`assets/music/`).
- **Não suportadas atualmente**: Elementos 3D no Scene IR (`requires_3d` falha na validação antes do render), adaptadores de vídeo completo fora do Remotion e intercâmbio OpenTimelineIO no núcleo (avaliado e mantido fora do core).

---

## Formatos Sociais

| Proporção | Resolução | Uso previsto | Safe Zones (T / B / L / R) | FPS |
| --- | ---: | --- | --- | --- |
| `9:16` | 1080 x 1920 | Instagram/Facebook Reels e Stories | `250 / 380 / 60 / 60 px` | 30 ou 60 |
| `4:5` | 1080 x 1350 | Feed vertical Instagram/Facebook | `60 / 60 / 60 / 60 px` | 30 ou 60 |
| `1:1` | 1080 x 1080 | Feed quadrado / cross-post | `50 / 50 / 50 / 50 px` | 30 |
| `16:9` | 1920 x 1080 | Facebook Watch / Comercial horizontal | `80 / 80 / 80 / 80 px` | 30 ou 60 |

---

## Biblioteca de Trilha Sonora (`/assets/music`)

Adicione arquivos `.mp3` ou `.wav` livres de direitos autorais nas subpastas `energetic/`, `tech-lo-fi/`, `cinematic/` ou `viral-beat/`, ou gere amostras procedurais para teste com:

```bash
./.venv/bin/python audio-pipeline/seed_royalty_free_samples.py
```

## Saída Final
Os vídeos prontos são exportados automaticamente em `./output/` no padrão:
`YYYY-MM-DD_HH-MM_<slug-do-tema>_<proporcao>.mp4`
