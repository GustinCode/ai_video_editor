"""Etapa [1/5] Impeccable Director: Roteiro viral, direção de arte, ritmo e estrutura visual.

Integra as diretrizes oficiais clonadas em:
- skills/impeccable/skill/SKILL.src.md (hierarquia, tipografia, anti-slop, modos Read/Persuade)
- skills/hyperframes/skills/hyperframes/references/motion.md (frame 0 ativo, eases, holds, cortes)
- video_pipeline/storyboard_planner.py (StoryboardPlan tipado, registro de templates IG/FB e proteção factual)
"""

from __future__ import annotations

import json
import os
import re
import unicodedata
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

import requests

from config.social_presets import SocialPreset
from video_pipeline.reference_analyzer import AnalyzedReference
from video_pipeline.storyboard_planner import (
    build_storyboard_plan_from_beats,
    run_deterministic_storyboard_checks,
)
from video_pipeline.token_optimizer import (
    COMPACT_SCRIPT_RESPONSE_SCHEMA,
    build_compact_script_prompt,
    compute_max_output_tokens_for_script,
    sanitize_and_ground_llm_beats,
)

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
        "keywords": ["manutencao", "computador", "pc", "hardware", "assistencia", "limpeza", "notebook", "cooler"],
        "palette": "tech",
        "diagram_title": "Ciclo de Manutenção Preventiva",
        "nodes": ["Diagnóstico", "Limpeza Térmica", "Otimização SO", "Teste Estresse"],
        "node_subtitles": ["sensores & disco", "fluxo de ar", "drivers & boot", "estabilidade"],
        "hook_headline": "EVITE A PARADA SÚBITA DO SEU PC",
        "beats_short": None,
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


SCRIPT_TEMPLATES = (
    "educational",
    "listicle",
    "myth_busting",
    "product_promo",
    "before_after",
    "commercial_showcase",
    "diagnostic_reasons",
)


def _build_adaptive_beats(
    topic: str,
    domain: Dict[str, Any],
    preset: SocialPreset,
    duration_override: Optional[int] = None,
    brief: Optional[Dict[str, Any]] = None,
    template: str = "educational",
    included_media_ids: Optional[Sequence[str]] = None,
) -> List[Dict[str, Any]]:
    """Constrói a escaleta de cenas respeitando a duração ideal e templates de alta retenção IG/FB."""
    brief = brief or {}
    included_media_ids = list(included_media_ids or [])
    clean_topic = _clean_topic_title(topic)
    keywords = _extract_topic_keywords(topic)
    focus_word = keywords[0].upper()
    key_points = brief.get("key_points", [])
    proof_points = brief.get("proof_points", [])
    benefits = brief.get("benefits", [])
    objective = brief.get("objective", "")
    cta = brief.get("cta", "Salve este vídeo para consultar depois e compartilhe com quem precisa aprender.")
    audience = brief.get("audience", "")
    audience_context = f" para {audience}" if audience else ""

    has_script_context = any(
        brief.get(field)
        for field in (
            "audience",
            "objective",
            "key_points",
            "proof_points",
            "cta",
            "references",
            "before_points",
            "after_points",
        )
    )
    if (
        template == "educational"
        and domain.get("beats_short")
        and preset.aspect_ratio != "16:9"
        and not duration_override
        and not has_script_context
    ):
        return [dict(b) for b in domain["beats_short"]]

    target_dur = duration_override or preset.target_script_duration_sec
    is_long_form = target_dur >= 50
    is_extended_120 = target_dur >= 95

    if template == "diagnostic_reasons":
        reasons = list(key_points) or [
            f"Excesso de programas iniciando automaticamente com {clean_topic}",
            "Armazenamento quase cheio reduzindo área de troca do sistema",
            "Poeira interna e pasta térmica ressecada elevando a temperatura",
            "Drivers desatualizados ou processos órfãos em segundo plano",
            "Falta de rotina preventiva e verificação periódica de saúde",
        ]
        while len(reasons) < 5:
            reasons.append(f"Ponto complementar de verificação em {clean_topic}")
        r1, r2, r3, r4, r5 = [str(r).strip() for r in reasons[:5]]

        beats: List[Dict[str, Any]] = [
            {
                "id": "hook",
                "role": "hook",
                "headline": f"SEU {focus_word} ESTÁ LENTO?",
                "highlight_word": "LENTO",
                "secondary": f"Cinco motivos reais podem explicar essa perda de desempenho{audience_context}.",
                "pills": ["5 MOTIVOS", "DIAGNÓSTICO", "PASSO A PASSO"],
                "narration": (
                    f"Seu {clean_topic.lower()} parece cada vez mais lento? "
                    f"Cinco motivos concretos costumam estar por trás desse problema{audience_context}."
                ),
                "visual_type": "kinetic_typography",
                "transition": "dip_cut",
                "entrance_ease": "expo.out",
            },
            {
                "id": "reason_1_ui",
                "role": "ui_inspection",
                "headline": "1 E 2: INICIALIZAÇÃO E DISCO",
                "highlight_word": "DISCO",
                "ui_title": "INSPEÇÃO DE SISTEMA",
                "ui_rows": [
                    {"label": r1[:56], "status": "MOTIVO 01", "severity": "warn", "load_pct": 78},
                    {"label": r2[:56], "status": "MOTIVO 02", "severity": "critical", "load_pct": 88},
                ],
                "narration": f"Primeiro: {r1}. Segundo: {r2}.",
                "visual_type": "ui_animation",
                "transition": "morph",
                "entrance_ease": "expo.out",
            },
            {
                "id": "reason_3_thermal",
                "role": "manim_explainer",
                "headline": "3: TEMPERATURA E FLUXO INTERNO",
                "highlight_word": "TEMPERATURA",
                "narration": f"Terceiro motivo: {r3}.",
                "visual_type": "manim_diagram",
                "transition": "blur_swap",
                "entrance_ease": "power4.out",
            },
            {
                "id": "reason_4_comparison",
                "role": "comparison",
                "headline": "4: SINTOMA VS CORREÇÃO",
                "highlight_word": "CORREÇÃO",
                "left_label": "CAUSA DO GARGALO",
                "left_points": [r4[:80], r1[:80]],
                "right_label": "AJUSTE RECOMENDADO",
                "right_points": (
                    [str(b)[:80] for b in benefits[:2]]
                    if benefits
                    else ["Revisar processos ativos", "Manter sistema atualizado"]
                ),
                "narration": f"Quarto motivo: {r4}.",
                "visual_type": "comparison_split",
                "transition": "morph",
                "entrance_ease": "expo.out",
            },
            {
                "id": "reason_5_timeline",
                "role": "process",
                "headline": "5: ROTINA DE VERIFICAÇÃO",
                "highlight_word": "ROTINA",
                "bullets": [r1[:64], r2[:64], r3[:64], r5[:64]],
                "narration": (
                    f"E o quinto motivo: {r5}. "
                    + (f" Lembre-se: {proof_points[0]}" if proof_points else "")
                ).strip(),
                "visual_type": "process_timeline",
                "transition": "blur_swap",
                "entrance_ease": "expo.out",
            },
            {
                "id": "payoff",
                "role": "payoff",
                "headline": "REVISE ESTES 5 PONTOS",
                "highlight_word": "5",
                "cta_button": (brief.get("cta_button") or "SALVE ESTE DIAGNÓSTICO")[:44],
                "pills": ["5 CAUSAS", "PREVENÇÃO", "COMPARTILHE"],
                "narration": cta,
                "visual_type": "payoff_cta",
                "transition": "colour_flood",
                "entrance_ease": "expo.out",
            },
        ]
        return beats

    if template == "before_after":
        before_pts = brief.get("before_points") or (key_points[:2] if key_points else [
            "Desgaste acumulado sem acompanhamento",
            "Perda constante de velocidade e foco",
        ])
        after_pts = brief.get("after_points") or (benefits[:2] if benefits else [
            "Processo padronizado e previsível",
            "Estabilidade e resposta imediata",
        ])
        beats: List[Dict[str, Any]] = [
            {
                "id": "hook",
                "role": "hook",
                "headline": f"ANTES E DEPOIS EM {focus_word}",
                "highlight_word": "DEPOIS",
                "narration": f"Veja o que muda quando você aplica o método certo em {clean_topic}{audience_context}.",
                "visual_type": "hero_kinetic",
                "transition": "dip_cut",
                "entrance_ease": "expo.out",
            },
            {
                "id": "comparison",
                "role": "comparison",
                "headline": "O IMPACTO DA TRANSFORMAÇÃO",
                "highlight_word": "IMPACTO",
                "narration": f"Sem método: {before_pts[0]}. Com método estruturado: {after_pts[0]}.",
                "visual_type": "comparison_split",
                "left_label": "ANTES",
                "left_points": [str(p)[:80] for p in before_pts[:3]],
                "right_label": "DEPOIS",
                "right_points": [str(p)[:80] for p in after_pts[:3]],
                "transition": "morph",
                "entrance_ease": "expo.out",
            },
            {
                "id": "mechanism",
                "role": "manim_explainer",
                "headline": domain["diagram_title"].upper()[:38],
                "highlight_word": domain["nodes"][1].split()[-1].upper(),
                "narration": (
                    f"O processo segue etapas claras: {domain['nodes'][0]}, {domain['nodes'][1]}, "
                    f"{domain['nodes'][2]} e {domain['nodes'][3]}."
                ),
                "visual_type": "manim_diagram",
                "transition": "blur_swap",
                "entrance_ease": "power4.out",
            },
            {
                "id": "checklist",
                "role": "insight",
                "headline": "PASSOS PARA MANTER O RESULTADO",
                "highlight_word": "PASSOS",
                "narration": str(after_pts[-1] if after_pts else f"Mantenha a consistência em {clean_topic}."),
                "visual_type": "checklist_steps",
                "bullets": [str(p)[:80] for p in (list(after_pts) + list(key_points))[:4]] or list(domain["nodes"]),
                "transition": "morph",
                "entrance_ease": "expo.out",
            },
            {
                "id": "payoff",
                "role": "payoff",
                "headline": "COMECE A TRANSFORMAÇÃO",
                "highlight_word": "COMECE",
                "cta_button": (brief.get("cta_button") or "SALVE E APLIQUE AGORA")[:44],
                "narration": cta,
                "visual_type": "payoff_cta",
                "transition": "colour_flood",
                "entrance_ease": "expo.out",
            },
        ]
        return beats

    if template == "commercial_showcase":
        product = brief.get("product") or clean_topic
        all_points = list(key_points) or [
            f"Diagnóstico completo para identificar gargalos reais em {clean_topic}.",
            f"Execução técnica cuidadosa preservando cada componente essencial.",
            f"Padronização preventiva para manter estabilidade no dia a dia.",
            f"Acompanhamento claro com recomendações práticas de uso.",
        ]
        all_benefits = list(benefits) or [
            "Redução de paradas inesperadas na rotina de trabalho.",
            "Maior vida útil e operação silenciosa sob carga contínua.",
            "Atendimento transparente com foco no que realmente precisa ser feito.",
        ]
        beats = [
            {
                "id": "hook",
                "role": "hook",
                "headline": f"PROTEJA SEU {focus_word} HOJE",
                "highlight_word": focus_word,
                "narration": (
                    f"Lentidão, aquecimento ou falhas inesperadas atrapalham sua rotina? "
                    f"Entenda como {clean_topic}{audience_context} protege seu equipamento e seu tempo."
                ),
                "visual_type": "hero_kinetic",
                "transition": "dip_cut",
                "entrance_ease": "expo.out",
            },
            {
                "id": "problem_context",
                "role": "problem",
                "headline": "POR QUE OS PROBLEMAS COMEÇAM",
                "highlight_word": "PROBLEMAS",
                "narration": (
                    f"No uso diário, poeira, desgaste térmico e arquivos acumulados comprometem o desempenho "
                    f"muito antes de o sistema parar de vez. {all_points[0]}"
                ),
                "visual_type": "media_showcase" if len(included_media_ids) >= 1 else "split_cards",
                "included_asset_refs": [included_media_ids[0]] if len(included_media_ids) >= 1 else [],
                "secondary": all_points[0][:140],
                "transition": "blur_swap",
                "entrance_ease": "expo.out",
            },
            {
                "id": "comparison_preventive",
                "role": "comparison",
                "headline": "CORRETIVA VS PREVENTIVA",
                "highlight_word": "PREVENTIVA",
                "narration": (
                    "Esperar a falha acontecer gera urgência e interrupção do trabalho. "
                    "Já o cuidado preventivo mantém temperatura, resposta e segurança sob controle."
                ),
                "visual_type": "comparison_split",
                "left_label": "SEM MANUTENÇÃO",
                "left_points": (brief.get("before_points") or ["Aquecimento e travamentos", "Parada inesperada"])[:3],
                "right_label": "MANUTENÇÃO PREVENTIVA",
                "right_points": (brief.get("after_points") or ["Refrigeração limpa", "Operação estável"])[:3],
                "transition": "morph",
                "entrance_ease": "expo.out",
            },
            {
                "id": "technical_flow",
                "role": "manim_explainer",
                "headline": domain["diagram_title"].upper()[:38],
                "highlight_word": domain["nodes"][1].split()[-1].upper(),
                "narration": (
                    f"Nosso protocolo técnico percorre quatro etapas integradas: {domain['nodes'][0]}, "
                    f"{domain['nodes'][1]}, {domain['nodes'][2]} e {domain['nodes'][3]}."
                ),
                "visual_type": "manim_diagram",
                "transition": "blur_swap",
                "entrance_ease": "power4.out",
            },
            {
                "id": "component_inspection",
                "role": "showcase",
                "headline": "CUIDADO TÉCNICO NOS DETALHES",
                "highlight_word": "DETALHES",
                "narration": (
                    f"{all_points[1] if len(all_points) > 1 else all_points[0]} "
                    "Cada componente interno é verificado com ferramentas adequadas e critérios técnicos objetivos."
                ),
                "visual_type": "media_showcase" if len(included_media_ids) >= 2 else "split_cards",
                "included_asset_refs": [included_media_ids[1]] if len(included_media_ids) >= 2 else [],
                "secondary": (all_points[1] if len(all_points) > 1 else all_points[0])[:140],
                "transition": "morph",
                "entrance_ease": "expo.out",
            },
            {
                "id": "service_checklist",
                "role": "benefit",
                "headline": "O QUE É VERIFICADO NA PRÁTICA",
                "highlight_word": "PRÁTICA",
                "narration": (
                    f"{all_points[2] if len(all_points) > 2 else all_benefits[0]} "
                    f"Além disso, {all_benefits[0].lower()}"
                ),
                "visual_type": "checklist_steps",
                "bullets": [str(p)[:80] for p in (all_points[:2] + all_benefits[:2])[:4]],
                "transition": "dip_cut",
                "entrance_ease": "expo.out",
            },
        ]

        if is_extended_120 or len(included_media_ids) >= 3:
            beats.append(
                {
                    "id": "workspace_trust",
                    "role": "showcase",
                    "headline": f"ESTRUTURA PRONTA PARA {str(product).upper()[:22]}",
                    "highlight_word": "ESTRUTURA",
                    "narration": (
                        f"Em bancada especializada, {product} realiza testes completos de estabilidade antes da entrega. "
                        f"{all_benefits[1] if len(all_benefits) > 1 else ''}".strip()
                    ),
                    "visual_type": "media_showcase" if len(included_media_ids) >= 3 else "metrics_grid",
                    "included_asset_refs": [included_media_ids[2]] if len(included_media_ids) >= 3 else [],
                    "secondary": (all_benefits[1] if len(all_benefits) > 1 else all_benefits[0])[:140],
                    "transition": "blur_swap",
                    "entrance_ease": "power4.out",
                }
            )

        if proof_points:
            beats.append(
                {
                    "id": "verified_proof",
                    "role": "proof",
                    "headline": "TRANSPARÊNCIA E EVIDÊNCIA",
                    "highlight_word": "TRANSPARÊNCIA",
                    "narration": " ".join(str(p) for p in proof_points[:2]),
                    "visual_type": "metrics_grid",
                    "bullets": [str(p)[:80] for p in proof_points[:3]],
                    "transition": "morph",
                    "entrance_ease": "expo.out",
                }
            )

        if is_extended_120:
            beats.append(
                {
                    "id": "routine_recommendation",
                    "role": "insight",
                    "headline": "QUANDO AGENDAR SUA REVISÃO",
                    "highlight_word": "REVISÃO",
                    "narration": (
                        f"{all_points[3] if len(all_points) > 3 else 'Agende revisões periódicas conforme o ambiente de uso.'} "
                        f"{all_benefits[-1]}"
                    ),
                    "visual_type": "split_cards",
                    "transition": "morph",
                    "entrance_ease": "expo.out",
                }
            )

        beats.append(
            {
                "id": "payoff",
                "role": "payoff",
                "headline": f"AGENDE COM {str(product).upper()[:26]}",
                "highlight_word": "AGENDE",
                "cta_button": (brief.get("cta_button") or "FALE COM NOSSA EQUIPE TÉCNICA")[:44],
                "pills": ["DIAGNÓSTICO CLARO", "BANCADA TÉCNICA", "PREVENÇÃO"],
                "narration": cta,
                "visual_type": "payoff_cta",
                "transition": "colour_flood",
                "entrance_ease": "expo.out",
            }
        )
        return beats

    if template == "listicle":
        points = key_points[:3] or [
            f"O que observar em {clean_topic}",
            f"Como {clean_topic} afeta o resultado",
            f"O próximo passo para aplicar {clean_topic}",
        ]
        beats = [
            {
                "id": "hook",
                "role": "hook",
                "headline": f"3 PONTOS SOBRE {focus_word}",
                "highlight_word": "3",
                "narration": f"Quer entender {clean_topic}{audience_context}? Veja estes pontos, começando pelo mais importante.",
                "visual_type": "hero_kinetic",
                "transition": "dip_cut",
                "entrance_ease": "expo.out",
            }
        ]
        for idx, point in enumerate(points, start=1):
            vtype = "metrics_grid" if idx == 2 else ("checklist_steps" if idx == 3 else "split_cards")
            beat_entry: Dict[str, Any] = {
                "id": f"point_{idx}",
                "role": "list_item",
                "headline": f"{idx}. {str(point).upper()[:38]}",
                "highlight_word": str(idx),
                "narration": str(point).strip(),
                "visual_type": vtype,
                "transition": "morph" if idx % 2 else "blur_swap",
                "entrance_ease": "expo.out",
            }
            if vtype == "checklist_steps":
                beat_entry["bullets"] = [str(p)[:80] for p in points]
            beats.append(beat_entry)
        beats.append(
            {
                "id": "payoff",
                "role": "payoff",
                "headline": "APLIQUE O QUE FAZ SENTIDO",
                "highlight_word": "APLIQUE",
                "narration": cta,
                "visual_type": "payoff_cta",
                "transition": "colour_flood",
                "entrance_ease": "expo.out",
            }
        )
        return beats

    if template == "myth_busting":
        myth = brief.get("myth", f"{clean_topic} é mais simples do que parece")
        correction = brief.get("correction") or (key_points[0] if key_points else "")
        if not correction:
            correction = f"O que importa é entender o contexto e verificar cada etapa de {clean_topic}."
        support = proof_points[0] if proof_points else (key_points[1] if len(key_points) > 1 else "")
        beats = [
            {
                "id": "hook",
                "role": "hook",
                "headline": "MITO OU VERDADE?",
                "highlight_word": "MITO",
                "narration": f"Você acredita que '{myth}'? Vamos conferir a correção e o contexto.",
                "visual_type": "hero_kinetic",
                "transition": "dip_cut",
                "entrance_ease": "expo.out",
            },
            {
                "id": "myth",
                "role": "myth",
                "headline": "O MITO VS A REALIDADE",
                "highlight_word": "MITO",
                "narration": str(myth),
                "visual_type": "comparison_split",
                "left_label": "MITO COMUM",
                "left_points": [str(myth)[:84]],
                "right_label": "NA PRÁTICA",
                "right_points": [str(correction)[:84]],
                "transition": "morph",
                "entrance_ease": "expo.out",
            },
            {
                "id": "correction",
                "role": "correction",
                "headline": "O QUE É MAIS PRECISO",
                "highlight_word": "PRECISO",
                "narration": str(correction),
                "visual_type": "manim_diagram",
                "transition": "blur_swap",
                "entrance_ease": "power4.out",
            },
        ]
        if support:
            beats.append(
                {
                    "id": "evidence",
                    "role": "evidence",
                    "headline": "O CONTEXTO IMPORTA",
                    "highlight_word": "CONTEXTO",
                    "narration": str(support),
                    "visual_type": "metrics_grid",
                    "transition": "morph",
                    "entrance_ease": "expo.out",
                }
            )
        beats.append(
            {
                "id": "payoff",
                "role": "payoff",
                "headline": "COMPARTILHE A CORREÇÃO",
                "highlight_word": "CORREÇÃO",
                "narration": cta,
                "visual_type": "payoff_cta",
                "transition": "colour_flood",
                "entrance_ease": "expo.out",
            }
        )
        return beats

    if template == "product_promo":
        product = brief.get("product", clean_topic)
        promo_benefits = brief.get("benefits", key_points)
        main_benefit = promo_benefits[0] if promo_benefits else objective or f"Conheça uma nova forma de usar {product}."
        proof = proof_points[0] if proof_points else None
        beats = [
            {
                "id": "hook",
                "role": "hook",
                "headline": f"CONHEÇA {str(product).upper()[:30]}",
                "highlight_word": "CONHEÇA",
                "narration": f"Se você procura {objective or clean_topic}, conheça {product}.",
                "visual_type": "hero_kinetic",
                "transition": "dip_cut",
                "entrance_ease": "expo.out",
            },
            {
                "id": "benefit",
                "role": "benefit",
                "headline": "O BENEFÍCIO NA PRÁTICA",
                "highlight_word": "BENEFÍCIO",
                "narration": str(main_benefit),
                "visual_type": "checklist_steps" if len(promo_benefits) >= 2 else "split_cards",
                "bullets": [str(b)[:80] for b in promo_benefits[:4]] if len(promo_benefits) >= 2 else [],
                "transition": "morph",
                "entrance_ease": "expo.out",
            },
        ]
        if proof:
            beats.append(
                {
                    "id": "proof",
                    "role": "proof",
                    "headline": "EVIDÊNCIA, NÃO PROMESSA",
                    "highlight_word": "EVIDÊNCIA",
                    "narration": str(proof),
                    "visual_type": "metrics_grid",
                    "transition": "blur_swap",
                    "entrance_ease": "power4.out",
                }
            )
        beats.append(
            {
                "id": "payoff",
                "role": "payoff",
                "headline": "SAIBA MAIS",
                "highlight_word": "MAIS",
                "narration": cta,
                "visual_type": "payoff_cta",
                "transition": "colour_flood",
                "entrance_ease": "expo.out",
            }
        )
        return beats

    beats = [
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
            "narration": (
                f"Para {audience or 'muita gente'}, o desafio é entender o que realmente importa em {clean_topic}."
                if audience
                else f"A maioria olha apenas para a superfície de {clean_topic}, ignorando o mecanismo por trás do resultado."
            ),
            "visual_type": "split_cards",
            "transition": "morph",
            "entrance_ease": "expo.out",
        },
        {
            "id": "mechanism",
            "role": "manim_explainer",
            "headline": domain["diagram_title"].upper()[:36],
            "highlight_word": domain["nodes"][1].split()[-1].upper(),
            "narration": str(key_points[0] if key_points else proof_points[0]) if (key_points or proof_points) else (
                f"Observe o fluxo: começa em {domain['nodes'][0]}, avança para "
                f"{domain['nodes'][1]}, passa por {domain['nodes'][2]} e chega a {domain['nodes'][3]}."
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
                        "reduz falhas em cascata e mantém a resposta consistente em operação contínua."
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
                    "narration": str(key_points[1]) if len(key_points) > 1 else (
                        f"Use este princípio para avaliar {clean_topic} no seu contexto antes de escolher o próximo passo."
                    ),
                    "visual_type": "checklist_steps",
                    "bullets": [str(k)[:80] for k in key_points[:4]] or list(domain["nodes"]),
                    "transition": "blur_swap",
                    "entrance_ease": "power4.out",
                },
            ]
        )

    beats.append(
        {
            "id": "payoff",
            "role": "payoff",
            "headline": f"DOMINE {focus_word} NA PRÁTICA" if not objective else objective.upper()[:38],
            "highlight_word": (
                f"DOMINE {focus_word} NA PRÁTICA" if not objective else objective.upper()[:38]
            ).split()[0],
            "narration": cta,
            "visual_type": "payoff_cta",
            "transition": "colour_flood",
            "entrance_ease": "expo.out",
        }
    )
    return beats


def _try_llm_script(
    topic: str,
    preset: SocialPreset,
    base_beats: List[Dict[str, Any]],
    brief: Optional[Dict[str, Any]] = None,
    template: str = "educational",
    duration_override: Optional[int] = None,
) -> Optional[List[Dict[str, Any]]]:
    """Enriquece opcionalmente o roteiro caso GEMINI_API_KEY esteja configurada, bloqueando alucinações numéricas."""
    gemini_key = os.environ.get("GEMINI_API_KEY")
    if not gemini_key:
        return None

    brief = brief or {}
    target_duration = duration_override or preset.target_script_duration_sec
    prompt = build_compact_script_prompt(
        topic=topic,
        aspect_ratio=preset.aspect_ratio,
        target_duration=target_duration,
        template=template,
        base_beats=base_beats,
        brief=brief,
    )
    try:
        resp = requests.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_key}",
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {
                    "responseMimeType": "application/json",
                    "responseSchema": COMPACT_SCRIPT_RESPONSE_SCHEMA,
                    "maxOutputTokens": compute_max_output_tokens_for_script(len(base_beats)),
                    "temperature": 0.2,
                },
            },
            timeout=12,
        )
        resp.raise_for_status()
        text = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        parsed = json.loads(text)
        if isinstance(parsed, list) and len(parsed) == len(base_beats):
            allowed_sources = [
                topic,
                json.dumps(brief, ensure_ascii=False),
                *(f"{b.get('headline', '')} {b.get('narration', '')}" for b in base_beats),
            ]
            merged, _ = sanitize_and_ground_llm_beats(
                base_beats=base_beats,
                llm_items=parsed,
                allowed_source_texts=allowed_sources,
            )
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
    brief: Optional[Dict[str, Any]] = None,
    template: str = "educational",
    references: Optional[Sequence[AnalyzedReference]] = None,
    on_progress: Optional[Callable[[float, str], None]] = None,
) -> Dict[str, Any]:
    """Executa a Etapa 1 (Impeccable + StoryboardPlan v1.0.0) e grava o storyboard."""
    if template not in SCRIPT_TEMPLATES:
        raise ValueError(f"Template inválido '{template}'. Escolha entre: {', '.join(SCRIPT_TEMPLATES)}.")
    brief = brief or {}
    references = list(references or [])

    if on_progress:
        on_progress(15.0, "Carregando regras Impeccable, HyperFrames & Template Registry...")

    impeccable_loaded = IMPECCABLE_SKILL_MD.exists()
    hyperframes_loaded = HYPERFRAMES_MOTION_MD.exists()

    domain = _detect_domain(topic)
    base_palette = EDITORIAL_PALETTES[domain["palette"]]
    included_media_ids = [
        r.ref_id
        for r in references
        if r.usage == "include" and r.media_type in ("image", "video") and r.role != "logo"
    ]

    if on_progress:
        on_progress(45.0, "Estruturando gancho viral, copy, templates IG/FB e direção de arte...")

    beats = _build_adaptive_beats(
        topic,
        domain,
        preset,
        duration_override=duration_override,
        brief=brief,
        template=template,
        included_media_ids=included_media_ids,
    )
    llm_beats = _try_llm_script(
        topic,
        preset,
        beats,
        brief=brief,
        template=template,
        duration_override=duration_override,
    )
    if llm_beats:
        beats = llm_beats

    clean_title = _clean_topic_title(topic)
    slug = slugify_topic(topic)
    initial_manim_spec = {
        "title": domain["diagram_title"],
        "nodes": domain["nodes"],
        "subtitles": domain["node_subtitles"],
        "background_color": base_palette["surface"],
        "accent_color": base_palette["accent"],
        "secondary_color": base_palette["accent_secondary"],
        "text_color": base_palette["ink"],
    }

    plan = build_storyboard_plan_from_beats(
        topic=clean_title,
        slug=slug,
        preset=preset,
        fps=fps,
        template=template,
        beats=beats,
        palette=base_palette,
        manim_spec=initial_manim_spec,
        brief=brief,
        duration_override=duration_override,
        references=references,
        domain_palette_key=domain["palette"],
    )
    quality_check = run_deterministic_storyboard_checks(plan)
    if not quality_check["valid"]:
        raise ValueError(
            "Storyboard reprovado nas verificações determinísticas: " + "; ".join(quality_check["errors"])
        )

    if on_progress:
        on_progress(80.0, "Validando StoryboardPlan v1.0.0, tokens anti-slop e Safe Zones...")

    # Sincroniza beats com as decisões finais do StoryboardPlan (templates promovidos, assets incluídos, etc.)
    synced_beats: List[Dict[str, Any]] = []
    for scene in plan.scenes:
        ost = scene.on_screen_text
        beat_dict: Dict[str, Any] = {
            "id": scene.id,
            "role": scene.purpose,
            "headline": ost.headline,
            "highlight_word": ost.highlight_word,
            "narration": scene.narration,
            "visual_type": scene.template_id,
            "transition": scene.transition_out,
            "entrance_ease": scene.entrance_ease,
        }
        if ost.secondary:
            beat_dict["secondary"] = ost.secondary
        if ost.bullets:
            beat_dict["bullets"] = list(ost.bullets)
        if ost.left_label:
            beat_dict["left_label"] = ost.left_label
        if ost.left_points:
            beat_dict["left_points"] = list(ost.left_points)
        if ost.right_label:
            beat_dict["right_label"] = ost.right_label
        if ost.right_points:
            beat_dict["right_points"] = list(ost.right_points)
        if ost.cta_button:
            beat_dict["cta_button"] = ost.cta_button
        if ost.pills:
            beat_dict["pills"] = list(ost.pills)
        if ost.metric_items:
            beat_dict["metric_items"] = list(ost.metric_items)
        if ost.ui_title:
            beat_dict["ui_title"] = ost.ui_title
        if ost.ui_rows:
            beat_dict["ui_rows"] = list(ost.ui_rows)
        if ost.sync_phrases:
            beat_dict["sync_phrases"] = list(ost.sync_phrases)
        if scene.template_version:
            beat_dict["template_version"] = scene.template_version
        if scene.selection_rationale:
            beat_dict["selection_rationale"] = scene.selection_rationale
        if scene.included_asset_refs:
            beat_dict["included_asset_refs"] = list(scene.included_asset_refs)
        if scene.reference_influences:
            beat_dict["reference_influences"] = [r.to_dict() for r in scene.reference_influences]
        synced_beats.append(beat_dict)

    final_palette = plan.creative_direction.palette
    final_manim_spec = plan.manim_spec or initial_manim_spec
    full_narration = " ".join(beat["narration"] for beat in synced_beats)

    storyboard: Dict[str, Any] = {
        "topic": clean_title,
        "slug": slug,
        "brief": brief,
        "script_template": template,
        "preset": preset.to_dict(fps=fps),
        "skills_verified": {
            "impeccable": impeccable_loaded,
            "hyperframes_motion": hyperframes_loaded,
        },
        "art_direction": {
            "palette": final_palette,
            "font_display": plan.creative_direction.font_display,
            "font_body": plan.creative_direction.font_body,
            "font_mono": plan.creative_direction.font_mono,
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
        "manim_spec": final_manim_spec,
        "beats": synced_beats,
        "full_narration": full_narration,
        "storyboard_plan": plan.to_dict(),
        "storyboard_checks": quality_check,
    }

    output_json_path.parent.mkdir(parents=True, exist_ok=True)
    output_json_path.write_text(json.dumps(storyboard, ensure_ascii=False, indent=2), encoding="utf-8")

    plan_json_path = output_json_path.with_name("storyboard_plan.json")
    plan_json_path.write_text(json.dumps(plan.to_dict(), ensure_ascii=False, indent=2), encoding="utf-8")

    if on_progress:
        on_progress(100.0, "Roteiro, StoryboardPlan v1.0.0 e direção de arte finalizados.")

    return storyboard
