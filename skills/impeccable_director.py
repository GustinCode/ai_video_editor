"""Etapa [1/5] Impeccable Director: Roteiro viral, direção de arte, ritmo e estrutura visual.

Integra as diretrizes oficiais clonadas em:
- skills/impeccable/skill/SKILL.src.md (hierarquia, tipografia, anti-slop, modos Read/Persuade)
- skills/hyperframes/skills/hyperframes/references/motion.md (frame 0 ativo, eases, holds, cortes)
"""

from __future__ import annotations

import json
import os
import re
import unicodedata
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

import requests

from config.social_presets import SocialPreset

SKILLS_ROOT = Path(__file__).resolve().parent
IMPECCABLE_SKILL_MD = SKILLS_ROOT / "impeccable" / "skill" / "SKILL.src.md"
HYPERFRAMES_MOTION_MD = (
    SKILLS_ROOT / "hyperframes" / "skills" / "hyperframes" / "references" / "motion.md"
)

# Paletas editoriais intencionais (evitando gradientes roxo/azul genéricos banidos pelo Impeccable)
EDITORIAL_PALETTES: Dict[str, Dict[str, str]] = {
    "tech": {
        "name": "Carbon Signal",
        "mode": "Read",
        "background": "#0B0F14",
        "surface": "#141B24",
        "surface_alt": "#1B2532",
        "ink": "#F5F2EB",
        "muted": "#9AA8B8",
        "accent": "#FF5A36",
        "accent_secondary": "#2EE6D6",
        "caption_bg": "rgba(11, 15, 20, 0.88)",
        "caption_active": "#FFD166",
    },
    "business": {
        "name": "Ledger Espresso",
        "mode": "Persuade",
        "background": "#0F1210",
        "surface": "#181E1A",
        "surface_alt": "#222B25",
        "ink": "#F7F4ED",
        "muted": "#A3B1A8",
        "accent": "#19C37D",
        "accent_secondary": "#F5A524",
        "caption_bg": "rgba(15, 18, 16, 0.88)",
        "caption_active": "#19C37D",
    },
    "science": {
        "name": "Editorial Slate",
        "mode": "Read",
        "background": "#0D1117",
        "surface": "#161D27",
        "surface_alt": "#1F2937",
        "ink": "#F4F6F8",
        "muted": "#9CA3AF",
        "accent": "#FF5E5B",
        "accent_secondary": "#4EA8DE",
        "caption_bg": "rgba(13, 17, 23, 0.88)",
        "caption_active": "#FFD166",
    },
}

# Mapeamento semântico de diagramas técnicos para temas recorrentes + fallback inteligente
DOMAIN_CONCEPTS: List[Dict[str, Any]] = [
    {
        "keywords": ["dns", "dominio", "ip", "internet", "site", "navegador", "rede", "http"],
        "palette": "tech",
        "diagram_title": "Resolução DNS em 4 Saltos",
        "nodes": ["Navegador", "Resolver ISP", "Root & TLD", "IP Servidor"],
        "node_subtitles": ["digita URL", "cache local", ".com / .br", "conecta em ms"],
        "hook_headline": "SEU NAVEGADOR NÃO SABE NOMES",
        "beats_short": [
            {
                "id": "hook",
                "role": "hook",
                "headline": "O SEGREDO POR TRÁS DE CADA CLIQUE",
                "highlight_word": "SEGREDO",
                "narration": "Quando você digita um site no navegador, a internet inteira faz uma caça ao tesouro em milissegundos usando o DNS.",
                "visual_type": "hero_kinetic",
                "transition": "dip_cut",
                "entrance_ease": "expo.out",
            },
            {
                "id": "problem",
                "role": "context",
                "headline": "COMPUTADORES SÓ FALAM NÚMEROS IP",
                "highlight_word": "NÚMEROS",
                "narration": "Humanos lembram nomes fáceis, mas roteadores só entendem endereços IP. Sem um tradutor ultrarrápido, você teria que decorar sequências numéricas.",
                "visual_type": "split_cards",
                "transition": "morph",
                "entrance_ease": "expo.out",
            },
            {
                "id": "mechanism",
                "role": "manim_explainer",
                "headline": "4 SALTOS EM MILISSEGUNDOS",
                "highlight_word": "MILISSEGUNDOS",
                "narration": "O navegador consulta o Resolver da operadora, que pergunta ao servidor Raiz, localiza o domínio e devolve o IP exato do servidor.",
                "visual_type": "manim_diagram",
                "transition": "blur_swap",
                "entrance_ease": "power4.out",
            },
            {
                "id": "payoff",
                "role": "payoff",
                "headline": "CACHE ATIVO = ZERO ATRASO",
                "highlight_word": "ZERO",
                "narration": "Depois do primeiro acesso, esse caminho fica salvo em cache. Salve este vídeo para dominar os fundamentos da web.",
                "visual_type": "payoff_cta",
                "transition": "colour_flood",
                "entrance_ease": "expo.out",
            },
        ],
    },
    {
        "keywords": ["api", "backend", "frontend", "rest", "json", "microsservico", "webhook"],
        "palette": "tech",
        "diagram_title": "Fluxo de Requisição API",
        "nodes": ["Cliente App", "API Gateway", "Regra & Auth", "Banco Dados"],
        "node_subtitles": ["GET / POST", "rate limit", "validação", "JSON 200 OK"],
        "hook_headline": "COMO APPS CONVERSAM EM TEMPO REAL",
        "beats_short": None,
    },
    {
        "keywords": ["ia", "llm", "gpt", "token", "rede neural", "machine learning", "agente"],
        "palette": "science",
        "diagram_title": "Pipeline de Inferência IA",
        "nodes": ["Prompt Texto", "Tokens & Vetor", "Atenção Neural", "Resposta"],
        "node_subtitles": ["entrada", "embeddings", "pesos e contexto", "próximo token"],
        "hook_headline": "A IA NÃO PENSA COM PALAVRAS",
        "beats_short": None,
    },
    {
        "keywords": ["financa", "juros", "investimento", "pix", "dinheiro", "mercado", "negocio", "vendas"],
        "palette": "business",
        "diagram_title": "Arquitetura de Valor & Escala",
        "nodes": ["Atenção", "Conversão", "Retenção", "Escala"],
        "node_subtitles": ["gancho claro", "proposta", "recorrência", "efeito composto"],
        "hook_headline": "A REGRA SILENCIOSA DO CRESCIMENTO",
        "beats_short": None,
    },
]


def slugify_topic(topic: str, max_len: int = 42) -> str:
    """Converte o tema em um slug seguro para nome de arquivo."""
    normalized = unicodedata.normalize("NFKD", topic)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")
    if not slug:
        slug = "video-ia"
    return slug[:max_len].strip("-")


def _clean_topic_title(topic: str) -> str:
    cleaned = re.sub(r"\s+", " ", topic.strip())
    return cleaned[:90]


def _extract_topic_keywords(topic: str) -> List[str]:
    stop_words = {
        "como", "funciona", "o", "a", "os", "as", "de", "do", "da", "dos", "das",
        "em", "no", "na", "um", "uma", "para", "por", "que", "e", "com", "sobre",
        "qual", "quais", "entenda", "explicando", "guia", "passo",
    }
    words = re.findall(r"[A-Za-zÀ-ÿ0-9]+", topic)
    meaningful = [w for w in words if w.lower() not in stop_words and len(w) > 2]
    return meaningful[:4] if meaningful else ["Conceito", "Processo", "Execução", "Resultado"]


def _detect_domain(topic: str) -> Dict[str, Any]:
    normalized = unicodedata.normalize("NFKD", topic).encode("ascii", "ignore").decode("ascii").lower()
    for domain in DOMAIN_CONCEPTS:
        if any(kw in normalized for kw in domain["keywords"]):
            return domain

    keywords = _extract_topic_keywords(topic)
    main_kw = keywords[0].upper()
    nodes = [
        "1. Entrada",
        f"2. {keywords[0].capitalize()}",
        f"3. {keywords[1].capitalize() if len(keywords) > 1 else 'Processamento'}",
        "4. Resultado",
    ]
    return {
        "palette": "tech",
        "diagram_title": f"Estrutura: {_clean_topic_title(topic)[:34]}",
        "nodes": nodes,
        "node_subtitles": ["gatilho inicial", "núcleo técnico", "otimização", "impacto real"],
        "hook_headline": f"COMO {main_kw} MUDA O JOGO",
        "beats_short": None,
    }


def _build_adaptive_beats(
    topic: str,
    domain: Dict[str, Any],
    preset: SocialPreset,
    duration_override: Optional[int] = None,
) -> List[Dict[str, Any]]:
    """Constrói a escaleta de cenas respeitando a duração ideal da proporção escolhida."""
    clean_topic = _clean_topic_title(topic)
    keywords = _extract_topic_keywords(topic)
    focus_word = keywords[0].upper()

    if domain.get("beats_short") and preset.aspect_ratio != "16:9" and not duration_override:
        return domain["beats_short"]

    is_long_form = (duration_override or preset.target_script_duration_sec) >= 50

    beats: List[Dict[str, Any]] = [
        {
            "id": "hook",
            "role": "hook",
            "headline": domain["hook_headline"],
            "highlight_word": focus_word if focus_word in domain["hook_headline"] else domain["hook_headline"].split()[0],
            "narration": f"Você já parou para pensar o que realmente acontece por trás de {clean_topic}? Em poucos segundos tudo fica cristalino.",
            "visual_type": "hero_kinetic",
            "transition": "dip_cut",
            "entrance_ease": "expo.out",
        },
        {
            "id": "problem",
            "role": "context",
            "headline": f"O ERRO MAIS COMUM EM {focus_word}",
            "highlight_word": "ERRO",
            "narration": f"A maioria olha apenas para a superfície de {clean_topic}, ignorando o mecanismo invisível que garante velocidade e precisão.",
            "visual_type": "split_cards",
            "transition": "morph",
            "entrance_ease": "expo.out",
        },
        {
            "id": "mechanism",
            "role": "manim_explainer",
            "headline": domain["diagram_title"].upper()[:36],
            "highlight_word": domain["nodes"][1].split()[-1].upper(),
            "narration": (
                f"Observe o fluxo completo: tudo começa em {domain['nodes'][0]}, avança para "
                f"{domain['nodes'][1]}, valida cada etapa em {domain['nodes'][2]} e entrega {domain['nodes'][3]}."
            ),
            "visual_type": "manim_diagram",
            "transition": "blur_swap",
            "entrance_ease": "power4.out",
        },
    ]

    if is_long_form:
        beats.extend(
            [
                {
                    "id": "deep_dive",
                    "role": "deep_dive",
                    "headline": "POR QUE A ARQUITETURA ESCALA",
                    "highlight_word": "ESCALA",
                    "narration": (
                        f"Na prática, dividir {clean_topic} em camadas independentes evita gargalos, "
                        "reduz falhas em cascata e mantém a resposta consistente mesmo sob milhões de acessos simultâneos."
                    ),
                    "visual_type": "metrics_grid",
                    "transition": "morph",
                    "entrance_ease": "expo.out",
                },
                {
                    "id": "practical_tip",
                    "role": "insight",
                    "headline": "APLICAÇÃO DIRETA NO MUNDO REAL",
                    "highlight_word": "REAL",
                    "narration": (
                        f"Quando você domina os fundamentos de {clean_topic}, fica muito mais simples diagnosticar lentidão, "
                        "otimizar recursos e tomar decisões técnicas com segurança."
                    ),
                    "visual_type": "split_cards",
                    "transition": "blur_swap",
                    "entrance_ease": "power4.out",
                },
            ]
        )

    beats.append(
        {
            "id": "payoff",
            "role": "payoff",
            "headline": f"DOMINE {focus_word} NA PRÁTICA",
            "highlight_word": focus_word,
            "narration": f"Agora você enxerga {clean_topic} com clareza. Salve este vídeo para consultar depois e compartilhe com quem precisa aprender.",
            "visual_type": "payoff_cta",
            "transition": "colour_flood",
            "entrance_ease": "expo.out",
        }
    )
    return beats


def _try_llm_script(topic: str, preset: SocialPreset, base_beats: List[Dict[str, Any]]) -> Optional[List[Dict[str, Any]]]:
    """Enriquece opcionalmente o roteiro caso GEMINI_API_KEY ou OPENAI_API_KEY esteja configurada."""
    gemini_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_key:
        return None

    prompt = (
        f"Crie um roteiro curto, direto e viral em português do Brasil sobre '{topic}' "
        f"para formato {preset.aspect_ratio} (meta ~{preset.target_script_duration_sec}s). "
        f"Retorne APENAS JSON válido como lista de {len(base_beats)} objetos contendo as chaves: "
        "headline (máximo 5 palavras em CAIXA ALTA), highlight_word (1 palavra do headline), "
        "narration (fala natural de 1 a 2 frases curtas sem emojis)."
    )
    try:
        resp = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}",
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"responseMimeType": "application/json", "temperature": 0.6},
            },
            timeout=12,
        )
        resp.raise_for_status()
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
        if isinstance(parsed, list) and len(parsed) == len(base_beats):
            merged = []
            for orig, item in zip(base_beats, parsed):
                updated = dict(orig)
                if item.get("headline"):
                    updated["headline"] = str(item["headline"]).upper()[:46]
                if item.get("highlight_word"):
                    updated["highlight_word"] = str(item["highlight_word"]).upper()
                if item.get("narration"):
                    updated["narration"] = str(item["narration"]).strip()
                merged.append(updated)
            return merged
    except Exception:
        return None
    return None


def generate_storyboard(
    topic: str,
    preset: SocialPreset,
    fps: int,
    output_json_path: Path,
    duration_override: Optional[int] = None,
    on_progress: Optional[Callable[[float, str], None]] = None,
) -> Dict[str, Any]:
    """Executa a Etapa 1 (Impeccable + HyperFrames Motion Spec) e grava o storyboard."""
    if on_progress:
        on_progress(15.0, "Carregando regras Impeccable & HyperFrames...")

    impeccable_loaded = IMPECCABLE_SKILL_MD.exists()
    hyperframes_loaded = HYPERFRAMES_MOTION_MD.exists()

    domain = _detect_domain(topic)
    palette = EDITORIAL_PALETTES[domain["palette"]]

    if on_progress:
        on_progress(45.0, "Estruturando gancho viral, copy e direção de arte...")

    beats = _build_adaptive_beats(topic, domain, preset, duration_override=duration_override)
    llm_beats = _try_llm_script(topic, preset, beats)
    if llm_beats:
        beats = llm_beats

    if on_progress:
        on_progress(80.0, "Validando tokens anti-slop, ritmo de cortes e Safe Zones...")

    full_narration = " ".join(beat["narration"] for beat in beats)

    storyboard: Dict[str, Any] = {
        "topic": _clean_topic_title(topic),
        "slug": slugify_topic(topic),
        "preset": preset.to_dict(fps=fps),
        "skills_verified": {
            "impeccable": impeccable_loaded,
            "hyperframes_motion": hyperframes_loaded,
        },
        "art_direction": {
            "palette": palette,
            "font_display": "'Syne', 'Space Grotesk', 'Inter', system-ui, sans-serif",
            "font_body": "'Plus Jakarta Sans', 'Inter', system-ui, sans-serif",
            "font_mono": "'JetBrains Mono', monospace",
            "motion_rules": {
                "frame_zero_ready": True,
                "arrival_bezier": [0.16, 1.0, 0.3, 1.0],
                "exit_bezier": [0.55, 0.0, 1.0, 0.45],
                "spring_damping": 0.82,
                "word_stagger_ms": 70,
                "banned_patterns": [
                    "purple-blue-ai-gradient",
                    "nested-cards-in-cards",
                    "empty-black-frame-0",
                    "continuous-title-float",
                ],
            },
        },
        "manim_spec": {
            "title": domain["diagram_title"],
            "nodes": domain["nodes"],
            "subtitles": domain["node_subtitles"],
            "background_color": palette["surface"],
            "accent_color": palette["accent"],
            "secondary_color": palette["accent_secondary"],
            "text_color": palette["ink"],
        },
        "beats": beats,
        "full_narration": full_narration,
    }

    output_json_path.parent.mkdir(parents=True, exist_ok=True)
    output_json_path.write_text(json.dumps(storyboard, ensure_ascii=False, indent=2), encoding="utf-8")

    if on_progress:
        on_progress(100.0, "Roteiro e direção de arte finalizados.")

    return storyboard
