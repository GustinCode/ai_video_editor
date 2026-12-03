# Biblioteca de Trilhas Sonoras (`/assets/music`)

Coloque seus arquivos de áudio **livres de direitos autorais** (*royalty-free* — `.mp3`, `.wav`, `.flac`, `.m4a` ou `.ogg`) dentro das pastas de clima/energia abaixo:

```text
/assets/music
├── energetic/    # Ritmo acelerado, motivacional, lançamentos, produtividade
├── tech-lo-fi/   # Batidas suaves, programação, DNS/redes, tutoriais de tecnologia
├── cinematic/    # Atmosférico, ciência, negócios, storytelling profundo
└── viral-beat/   # Hooks curtos de alta retenção para Reels e TikTok
```

## Fontes Recomendadas (Royalty-Free / Sem Content ID)
- **YouTube Audio Library** (filtrar por *Atribuição não necessária*)
- **Pixabay Music** (`pixabay.com/music/` — licença gratuita comercial)
- **Free Music Archive (CC0)** (`freemusicarchive.org`)

## Gerador Local de Faixas de Teste (100% Procedural / Zero Copyright)
Para popular rapidamente cada categoria com uma trilha instrumental sintética local para testes imediatos:
```bash
./.venv/bin/python audio-pipeline/seed_royalty_free_samples.py
```
Para limpar apenas as amostras sintéticas geradas:
```bash
./.venv/bin/python audio-pipeline/seed_royalty_free_samples.py --clean
```

## Comportamento de Fallback Seguro
- Se nenhuma flag `--music` for informada, ou se a pasta da categoria escolhida estiver vazia, **o pipeline segue normalmente apenas com a narração limpa**, exibindo aviso amigável sem interromper a renderização.
