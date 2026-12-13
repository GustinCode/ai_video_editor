"""Registro tipado de Scene Templates e motor determinístico de pontuação/seleção por cena (Add-ons A–C).

Cobre todas as 8 famílias narrativas do Addendum + encerramento CTA:
1. `hero_kinetic` (Cinematic Intro)
2. `kinetic_typography` (Kinetic Typography)
3. `metrics_grid` (Dynamic Infographic)
4. `manim_diagram` (Explainer / Technical Animation)
5. `ui_animation` (UI / Interface Diagnostic Panel — dados estritamente fornecidos)
6. `comparison_split` (Before & After / Myth vs Reality)
7. `media_showcase` (Cinematic B-Roll / Real Photography)
8. `process_timeline`, `checklist_steps`, `split_cards` (Timeline / Process Flow)
+ `payoff_cta` (Social Conversion CTA)

Nota arquitetural sobre tempo:
`duration_bounds_sec` é exclusivamente uma restrição de validação/pontuação; o Scene IR pós-TTS
continua sendo a única fonte de verdade dos intervalos de quadros `[start_frame, end_frame)`.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Sequence, Tuple


@dataclass(frozen=True)
class SceneTemplateSpec:
    template_id: str
    template_version: str
    narrative_family: str
    name: str
    category: str
    description: str
    best_for_platforms: Tuple[str, ...]
    supported_ratios: Tuple[str, ...]
    duration_bounds_sec: Tuple[float, float]
    recommended_purposes: Tuple[str, ...]
    required_parameters: Tuple[str, ...]
    optional_parameters: Tuple[str, ...]
    supported_elements: Tuple[str, ...]
    allowed_transitions: Tuple[str, ...]
    default_transition: str
    max_headline_chars: int
    max_narration_words: int
    requires_included_media: bool = False
    example_fixture: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


_ALL_PLATFORMS = (
    "instagram_reels",
    "facebook_reels",
    "instagram_feed",
    "facebook_feed",
    "facebook_watch",
    "cross_platform_meta",
)
_ALL_RATIOS = ("9:16", "4:5", "1:1", "16:9")

SCENE_TEMPLATE_REGISTRY: Dict[str, SceneTemplateSpec] = {
    "hero_kinetic": SceneTemplateSpec(
        template_id="hero_kinetic",
        template_version="1.1",
        narrative_family="cinematic_intro",
        name="Cinematic Intro & Kinetic Preview",
        category="hook",
        description=(
            "Introdução cinematográfica visível no Frame 0 com escala/parallax sutil, "
            "mídia de fundo opcional registrada e grade 2x2 de antecipação."
        ),
        best_for_platforms=_ALL_PLATFORMS,
        supported_ratios=_ALL_RATIOS,
        duration_bounds_sec=(2.0, 18.0),
        recommended_purposes=("hook",),
        required_parameters=("headline", "highlight_word"),
        optional_parameters=("kicker", "secondary", "bullets"),
        supported_elements=("text", "shape", "image", "video", "group"),
        allowed_transitions=("dip_cut", "morph", "blur_swap"),
        default_transition="dip_cut",
        max_headline_chars=56,
        max_narration_words=38,
        requires_included_media=False,
        example_fixture={
            "template_id": "hero_kinetic",
            "template_version": "1.1",
            "headline": "SEU COMPUTADOR ESTÁ LENTO?",
            "highlight_word": "LENTO",
            "transition_out": "dip_cut",
        },
    ),
    "kinetic_typography": SceneTemplateSpec(
        template_id="kinetic_typography",
        template_version="1.0",
        narrative_family="kinetic_typography",
        name="Focal Kinetic Typography Stage",
        category="typography",
        description=(
            "Tipografia cinética de palco inteiro com ênfase progressiva por palavra/frase "
            "sincronizada à narração sem duplicar as legendas dinâmicas inferiores."
        ),
        best_for_platforms=_ALL_PLATFORMS,
        supported_ratios=_ALL_RATIOS,
        duration_bounds_sec=(2.0, 20.0),
        recommended_purposes=("hook", "symptom", "insight", "problem", "context"),
        required_parameters=("headline", "highlight_word"),
        optional_parameters=("secondary", "kicker", "pills", "sync_phrases"),
        supported_elements=("text", "shape", "group"),
        allowed_transitions=("dip_cut", "morph", "blur_swap"),
        default_transition="dip_cut",
        max_headline_chars=60,
        max_narration_words=42,
        requires_included_media=False,
        example_fixture={
            "template_id": "kinetic_typography",
            "template_version": "1.0",
            "headline": "CINCO SINAIS QUE TRAVAM SUA MÁQUINA",
            "highlight_word": "CINCO",
            "secondary": "Identifique a causa antes de trocar peças.",
            "transition_out": "dip_cut",
        },
    ),
    "split_cards": SceneTemplateSpec(
        template_id="split_cards",
        template_version="1.1",
        narrative_family="timeline_process",
        name="Progressive Step Cards",
        category="explainer",
        description=(
            "Pilha editorial de cartões com foco progressivo sincronizado aos marcadores "
            "da cena, garantindo atualização visual a cada 2-3 segundos."
        ),
        best_for_platforms=_ALL_PLATFORMS,
        supported_ratios=_ALL_RATIOS,
        duration_bounds_sec=(2.5, 24.0),
        recommended_purposes=("context", "problem", "symptom", "benefit", "list_item", "insight"),
        required_parameters=("headline", "highlight_word"),
        optional_parameters=("bullets", "secondary"),
        supported_elements=("text", "shape", "group"),
        allowed_transitions=("morph", "blur_swap", "dip_cut"),
        default_transition="morph",
        max_headline_chars=56,
        max_narration_words=46,
        requires_included_media=False,
        example_fixture={
            "template_id": "split_cards",
            "template_version": "1.1",
            "headline": "COMPUTADORES SÓ FALAM NÚMEROS IP",
            "highlight_word": "NÚMEROS",
            "transition_out": "morph",
        },
    ),
    "process_timeline": SceneTemplateSpec(
        template_id="process_timeline",
        template_version="1.0",
        narrative_family="timeline_process",
        name="Connected Process Timeline",
        category="timeline",
        description=(
            "Linha do tempo conectada com setas animadas (ConnectorLine + AnimatedArrow + ProcessStep) "
            "vinculando cada etapa aos marcadores de narração."
        ),
        best_for_platforms=_ALL_PLATFORMS,
        supported_ratios=_ALL_RATIOS,
        duration_bounds_sec=(3.0, 26.0),
        recommended_purposes=("process", "mechanism", "deep_dive", "list_item", "context"),
        required_parameters=("headline", "highlight_word", "bullets"),
        optional_parameters=("kicker", "secondary"),
        supported_elements=("text", "shape", "group"),
        allowed_transitions=("morph", "blur_swap", "dip_cut"),
        default_transition="morph",
        max_headline_chars=56,
        max_narration_words=48,
        requires_included_media=False,
        example_fixture={
            "template_id": "process_timeline",
            "template_version": "1.0",
            "headline": "SEQUÊNCIA DE DIAGNÓSTICO EM 4 ETAPAS",
            "highlight_word": "DIAGNÓSTICO",
            "bullets": ["Inicialização", "Disco & RAM", "Temperatura", "Rede & Drivers"],
            "transition_out": "morph",
        },
    ),
    "manim_diagram": SceneTemplateSpec(
        template_id="manim_diagram",
        template_version="1.1",
        narrative_family="technical_explainer",
        name="Manim Vector Diagram Stage",
        category="technical_diagram",
        description=(
            "Palco dedicado para animação vetorial gerada em Manim Community registrada como "
            "asset de vídeo (`manim_video`) com moldura e rótulos em Remotion."
        ),
        best_for_platforms=_ALL_PLATFORMS,
        supported_ratios=_ALL_RATIOS,
        duration_bounds_sec=(3.0, 28.0),
        recommended_purposes=("manim_explainer", "mechanism", "correction"),
        required_parameters=("headline", "highlight_word"),
        optional_parameters=("kicker", "secondary"),
        supported_elements=("text", "shape", "manim_video", "group"),
        allowed_transitions=("blur_swap", "morph", "dip_cut"),
        default_transition="blur_swap",
        max_headline_chars=54,
        max_narration_words=50,
        requires_included_media=False,
        example_fixture={
            "template_id": "manim_diagram",
            "template_version": "1.1",
            "headline": "4 SALTOS EM MILISSEGUNDOS",
            "highlight_word": "MILISSEGUNDOS",
            "transition_out": "blur_swap",
        },
    ),
    "metrics_grid": SceneTemplateSpec(
        template_id="metrics_grid",
        template_version="1.1",
        narrative_family="dynamic_infographic",
        name="Dynamic Infographic & Evidence Grid",
        category="data_proof",
        description=(
            "Infográfico dinâmico com cartões validados, contadores numéricos (NumberCounter), "
            "barras de progresso (ProgressBar) e conectores."
        ),
        best_for_platforms=_ALL_PLATFORMS,
        supported_ratios=_ALL_RATIOS,
        duration_bounds_sec=(2.5, 25.0),
        recommended_purposes=("proof", "evidence", "deep_dive", "list_item"),
        required_parameters=("headline", "highlight_word"),
        optional_parameters=("bullets", "metric_items", "secondary"),
        supported_elements=("text", "shape", "group"),
        allowed_transitions=("morph", "blur_swap", "dip_cut"),
        default_transition="blur_swap",
        max_headline_chars=56,
        max_narration_words=48,
        requires_included_media=False,
        example_fixture={
            "template_id": "metrics_grid",
            "template_version": "1.1",
            "headline": "EVIDÊNCIA, NÃO PROMESSA",
            "highlight_word": "EVIDÊNCIA",
            "transition_out": "blur_swap",
        },
    ),
    "ui_animation": SceneTemplateSpec(
        template_id="ui_animation",
        template_version="1.0",
        narrative_family="ui_animation",
        name="Structured System / UI Inspection Panel",
        category="interface_explainer",
        description=(
            "Painel estruturado de inspeção de interface/sistema (DashboardPanel) alimentado "
            "exclusivamente pelos estados fornecidos no briefing, sem imitar software real com dados falsos."
        ),
        best_for_platforms=_ALL_PLATFORMS,
        supported_ratios=_ALL_RATIOS,
        duration_bounds_sec=(2.5, 24.0),
        recommended_purposes=("ui_inspection", "symptom", "mechanism", "deep_dive"),
        required_parameters=("headline", "highlight_word", "ui_rows"),
        optional_parameters=("ui_title", "kicker", "secondary"),
        supported_elements=("text", "shape", "group"),
        allowed_transitions=("morph", "blur_swap", "dip_cut"),
        default_transition="blur_swap",
        max_headline_chars=56,
        max_narration_words=48,
        requires_included_media=False,
        example_fixture={
            "template_id": "ui_animation",
            "template_version": "1.0",
            "headline": "PROCESSOS EM SEGUNDO PLANO",
            "highlight_word": "SEGUNDO",
            "ui_title": "PAINEL DE INICIALIZAÇÃO",
            "ui_rows": [
                {"label": "Apps na inicialização", "status": "SOBRECARGA", "severity": "warn", "load_pct": 82},
                {"label": "Memória livre p/ trabalho", "status": "RESTRITA", "severity": "critical", "load_pct": 90},
            ],
            "transition_out": "blur_swap",
        },
    ),
    "comparison_split": SceneTemplateSpec(
        template_id="comparison_split",
        template_version="1.1",
        narrative_family="before_after",
        name="Before/After & Myth/Reality Split Reveal",
        category="comparison",
        description=(
            "Comparação explícita entre dois estados com divisor acessível (SplitScreen + ComparisonReveal) "
            "para retenção no Instagram, Facebook e vídeos técnicos."
        ),
        best_for_platforms=_ALL_PLATFORMS,
        supported_ratios=_ALL_RATIOS,
        duration_bounds_sec=(2.5, 25.0),
        recommended_purposes=("comparison", "myth", "before_state", "after_state", "problem"),
        required_parameters=("headline", "highlight_word", "left_label", "right_label"),
        optional_parameters=("left_points", "right_points", "secondary"),
        supported_elements=("text", "shape", "group"),
        allowed_transitions=("morph", "blur_swap", "dip_cut"),
        default_transition="morph",
        max_headline_chars=56,
        max_narration_words=48,
        requires_included_media=False,
        example_fixture={
            "template_id": "comparison_split",
            "template_version": "1.1",
            "headline": "ANTES VS DEPOIS DA MANUTENÇÃO",
            "highlight_word": "DEPOIS",
            "left_label": "SEM PREVENTIVA",
            "left_points": ["Superaquecimento", "Lentidão constante"],
            "right_label": "COM PREVENTIVA",
            "right_points": ["Temperatura estável", "Desempenho fluido"],
            "transition_out": "morph",
        },
    ),
    "checklist_steps": SceneTemplateSpec(
        template_id="checklist_steps",
        template_version="1.1",
        narrative_family="timeline_process",
        name="Interactive Social Checklist",
        category="listicle",
        description=(
            "Checklist progressivo com marcação animada item a item sincronizada à cena, "
            "ideal para listas rápidas, Feed 4:5 e loops em Reels."
        ),
        best_for_platforms=_ALL_PLATFORMS,
        supported_ratios=_ALL_RATIOS,
        duration_bounds_sec=(2.5, 24.0),
        recommended_purposes=("list_item", "benefit", "insight", "deep_dive"),
        required_parameters=("headline", "highlight_word", "bullets"),
        optional_parameters=("kicker", "secondary"),
        supported_elements=("text", "shape", "group"),
        allowed_transitions=("morph", "dip_cut", "blur_swap"),
        default_transition="morph",
        max_headline_chars=56,
        max_narration_words=46,
        requires_included_media=False,
        example_fixture={
            "template_id": "checklist_steps",
            "template_version": "1.1",
            "headline": "CHECKLIST ESSENCIAL DA SEMANA",
            "highlight_word": "CHECKLIST",
            "bullets": ["Separar contas", "Registrar entradas", "Revisar custos"],
            "transition_out": "morph",
        },
    ),
    "media_showcase": SceneTemplateSpec(
        template_id="media_showcase",
        template_version="1.1",
        narrative_family="cinematic_broll",
        name="Cinematic B-Roll & Photography Showcase",
        category="media_asset",
        description=(
            "Exibe exclusivamente fotografias ou clipes reais resolvidos no AssetManifest "
            "(ImageWithParallax / VideoCrop), sem placeholders ou mídia inventada."
        ),
        best_for_platforms=_ALL_PLATFORMS,
        supported_ratios=_ALL_RATIOS,
        duration_bounds_sec=(2.5, 28.0),
        recommended_purposes=("showcase", "benefit", "proof", "before_state", "after_state", "context"),
        required_parameters=("headline", "highlight_word"),
        optional_parameters=("secondary", "kicker", "pills"),
        supported_elements=("text", "shape", "image", "video", "group"),
        allowed_transitions=("blur_swap", "morph", "dip_cut"),
        default_transition="blur_swap",
        max_headline_chars=56,
        max_narration_words=50,
        requires_included_media=True,
        example_fixture={
            "template_id": "media_showcase",
            "template_version": "1.1",
            "headline": "INSPEÇÃO INTERNA DE COMPONENTES",
            "highlight_word": "COMPONENTES",
            "included_asset_refs": ["ref_img_01"],
            "transition_out": "blur_swap",
        },
    ),
    "payoff_cta": SceneTemplateSpec(
        template_id="payoff_cta",
        template_version="1.1",
        narrative_family="call_to_action",
        name="Social Action Payoff & CTA",
        category="cta",
        description=(
            "Encerramento com botão de ação principal, pílulas de engajamento, logotipo "
            "opcional da marca e flash sutil colour_flood."
        ),
        best_for_platforms=_ALL_PLATFORMS,
        supported_ratios=_ALL_RATIOS,
        duration_bounds_sec=(2.0, 20.0),
        recommended_purposes=("payoff",),
        required_parameters=("headline", "highlight_word"),
        optional_parameters=("cta_button", "pills", "secondary"),
        supported_elements=("text", "shape", "image", "group"),
        allowed_transitions=("colour_flood", "dip_cut"),
        default_transition="colour_flood",
        max_headline_chars=54,
        max_narration_words=42,
        requires_included_media=False,
        example_fixture={
            "template_id": "payoff_cta",
            "template_version": "1.1",
            "headline": "SALVE E APLIQUE HOJE",
            "highlight_word": "SALVE",
            "cta_button": "SALVE PARA CONSULTAR DEPOIS",
            "pills": ["RESUMO DIRETO", "PASSO A PASSO", "COMPARTILHE"],
            "transition_out": "colour_flood",
        },
    ),
}


def get_scene_template(template_id: str) -> SceneTemplateSpec:
    if template_id not in SCENE_TEMPLATE_REGISTRY:
        valid = ", ".join(sorted(SCENE_TEMPLATE_REGISTRY.keys()))
        raise KeyError(f"Scene template '{template_id}' não registrado. Disponíveis: {valid}.")
    return SCENE_TEMPLATE_REGISTRY[template_id]


def list_scene_templates() -> List[SceneTemplateSpec]:
    return list(SCENE_TEMPLATE_REGISTRY.values())


def infer_target_platform(aspect_ratio: str, explicit_platform: str | None = None) -> str:
    if explicit_platform:
        norm = explicit_platform.strip().lower().replace("-", "_").replace(" ", "_")
        aliases = {
            "ig_reels": "instagram_reels",
            "reels": "instagram_reels",
            "instagram": "instagram_reels" if aspect_ratio == "9:16" else "instagram_feed",
            "fb_reels": "facebook_reels",
            "facebook": "facebook_watch" if aspect_ratio == "16:9" else "facebook_feed",
            "watch": "facebook_watch",
            "meta": "cross_platform_meta",
        }
        resolved = aliases.get(norm, norm)
        if resolved in _ALL_PLATFORMS:
            return resolved

    if aspect_ratio == "9:16":
        return "instagram_reels"
    if aspect_ratio in ("4:5", "1:1"):
        return "instagram_feed"
    if aspect_ratio == "16:9":
        return "facebook_watch"
    return "cross_platform_meta"


def score_templates_for_beat(
    purpose: str,
    aspect_ratio: str,
    estimated_duration_sec: float,
    has_included_media: bool,
    has_comparison_data: bool = False,
    has_ui_rows: bool = False,
    has_bullets: bool = False,
    has_metrics: bool = False,
    preferred_template_id: Optional[str] = None,
    previous_template_id: Optional[str] = None,
    supported_templates: Optional[Sequence[str]] = None,
) -> List[Dict[str, Any]]:
    """Pontua templates compatíveis deterministicamente com penalidade contida de repetição adjacente."""
    allowed_set = set(supported_templates) if supported_templates is not None else set(SCENE_TEMPLATE_REGISTRY)
    candidates: List[Dict[str, Any]] = []

    for tpl_id, spec in SCENE_TEMPLATE_REGISTRY.items():
        if tpl_id not in allowed_set:
            continue
        if aspect_ratio not in spec.supported_ratios:
            continue
        if spec.requires_included_media and not has_included_media:
            continue
        if tpl_id == "ui_animation" and not has_ui_rows:
            continue

        # Hook e Payoff têm papéis estruturais estritos
        if purpose == "hook" and tpl_id not in ("hero_kinetic", "kinetic_typography"):
            continue
        if purpose == "payoff" and tpl_id != "payoff_cta":
            continue
        if purpose != "payoff" and tpl_id == "payoff_cta":
            continue

        score = 10.0
        reasons: List[str] = []

        if purpose in spec.recommended_purposes:
            idx_bonus = max(0, 6 - spec.recommended_purposes.index(purpose) * 2)
            score += 32.0 + idx_bonus
            reasons.append(f"propósito '{purpose}' compatível ({spec.narrative_family})")

        if preferred_template_id == tpl_id:
            score += 26.0
            reasons.append("template recomendado pela estrutura narrativa")

        if has_included_media and tpl_id == "media_showcase":
            score += 34.0
            reasons.append("mídia local real disponível no manifesto")
        if has_ui_rows and tpl_id == "ui_animation":
            score += 36.0
            reasons.append("linhas estruturadas de inspeção de sistema fornecidas")
        if has_comparison_data and tpl_id == "comparison_split":
            score += 32.0
            reasons.append("par comparativo explícito fornecido")
        if has_metrics and tpl_id == "metrics_grid":
            score += 24.0
            reasons.append("dados/evidências estruturadas presentes")
        if has_bullets and tpl_id in ("checklist_steps", "process_timeline"):
            score += 18.0
            reasons.append("itens enumerados favorecem progressão passo a passo")

        min_d, max_d = spec.duration_bounds_sec
        if min_d <= estimated_duration_sec <= max_d:
            score += 6.0
            reasons.append(f"duração estimada ({estimated_duration_sec:.1f}s) dentro da faixa ideal")
        else:
            score -= 8.0
            reasons.append(f"duração estimada ({estimated_duration_sec:.1f}s) fora da faixa ideal [{min_d}, {max_d}]")

        # Penalidade contida de repetição adjacente (nunca força template incompatível)
        if previous_template_id and tpl_id == previous_template_id:
            score -= 22.0
            reasons.append(f"penalidade de repetição adjacente ('{previous_template_id}')")

        candidates.append(
            {
                "template_id": tpl_id,
                "template_version": spec.template_version,
                "narrative_family": spec.narrative_family,
                "score": round(score, 2),
                "rationale": "; ".join(reasons) if reasons else f"selecionado por compatibilidade base ({tpl_id})",
            }
        )

    candidates.sort(key=lambda item: (-float(item["score"]), str(item["template_id"])))
    return candidates


def select_best_template_for_beat(
    purpose: str,
    aspect_ratio: str,
    estimated_duration_sec: float,
    has_included_media: bool,
    has_comparison_data: bool = False,
    has_ui_rows: bool = False,
    has_bullets: bool = False,
    has_metrics: bool = False,
    preferred_template_id: Optional[str] = None,
    previous_template_id: Optional[str] = None,
    lock_preferred: bool = False,
) -> Dict[str, Any]:
    """Seleciona o template ótimo e devolve ID, versão, score e justificativa auditável."""
    ranked = score_templates_for_beat(
        purpose=purpose,
        aspect_ratio=aspect_ratio,
        estimated_duration_sec=estimated_duration_sec,
        has_included_media=has_included_media,
        has_comparison_data=has_comparison_data,
        has_ui_rows=has_ui_rows,
        has_bullets=has_bullets,
        has_metrics=has_metrics,
        preferred_template_id=preferred_template_id,
        previous_template_id=previous_template_id,
    )
    if not ranked:
        fallback_id = preferred_template_id if preferred_template_id in SCENE_TEMPLATE_REGISTRY else "split_cards"
        spec = SCENE_TEMPLATE_REGISTRY[fallback_id]
        return {
            "template_id": fallback_id,
            "template_version": spec.template_version,
            "narrative_family": spec.narrative_family,
            "score": 10.0,
            "rationale": f"fallback determinístico para '{fallback_id}'",
        }

    if lock_preferred and preferred_template_id:
        for item in ranked:
            if item["template_id"] == preferred_template_id:
                return {
                    **item,
                    "rationale": f"template curado preservado ('{preferred_template_id}'); {item['rationale']}",
                }

    return ranked[0]


def validate_scene_against_template(scene_dict: Dict[str, Any]) -> List[str]:
    """Verifica se uma cena do StoryboardPlan cumpre os requisitos do template selecionado."""
    errors: List[str] = []
    tpl_id = scene_dict.get("template_id", "")
    if tpl_id not in SCENE_TEMPLATE_REGISTRY:
        return [f"Template desconhecido '{tpl_id}'"]

    spec = SCENE_TEMPLATE_REGISTRY[tpl_id]
    ost = scene_dict.get("on_screen_text", {})
    for req_param in spec.required_parameters:
        val = ost.get(req_param)
        if val is None or (isinstance(val, str) and not val.strip()) or (isinstance(val, list) and not val):
            errors.append(
                f"Cena '{scene_dict.get('id')}': template '{tpl_id}' exige on_screen_text.{req_param}"
            )

    tr = scene_dict.get("transition_out")
    if tr and tr not in spec.allowed_transitions:
        errors.append(
            f"Cena '{scene_dict.get('id')}': transição '{tr}' não permitida por '{tpl_id}' "
            f"(permitidas: {list(spec.allowed_transitions)})"
        )

    if spec.requires_included_media and not scene_dict.get("included_asset_refs"):
        errors.append(
            f"Cena '{scene_dict.get('id')}': template '{tpl_id}' exige ao menos um asset em included_asset_refs"
        )

    return errors
