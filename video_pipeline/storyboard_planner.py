"""Planejador semântico de Storyboard Plan (Fase 2, Fase 5 & Addendum Add-ons A–C).

Transforma briefing + tema + referências analisadas em um `StoryboardPlan` validado pelo JSON Schema:
- Aplica pontuação determinística de compatibilidade por cena (`select_best_template_for_beat`) com
  penalidade contida de repetição adjacente e registro explícito de `selection_rationale` e `selection_score`.
- Suporta os 3 perfis formais de identidade do Addendum (`technology`, `educational`, `documentary`) + `business`/`science`.
- Garante proteção factual estrita contra invenção de estatísticas ou dados falsos de UI.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence, Tuple

from config.social_presets import SocialPreset

from .reference_analyzer import AnalyzedReference
from .storyboard_models import (
    CreativeDirection,
    OnScreenText,
    ReferenceInfluence,
    StoryboardPlan,
    StoryboardScene,
    UnresolvedAssetRequest,
    validate_storyboard_plan_dict,
)
from .template_registry import (
    get_scene_template,
    infer_target_platform,
    select_best_template_for_beat,
    validate_scene_against_template,
)
from .theme_profiles import resolve_theme_profile
from .versioning import STORYBOARD_SCHEMA_VERSION

_CLAIM_TOKEN_RE = re.compile(
    r"(?:\b\d+(?:[.,]\d+)?\s*(?:%|x|vezes|dias|horas|mil|milhoes|milhões)\b|R\$\s*\d+)",
    re.IGNORECASE,
)


def extract_numeric_claims(text: str) -> List[str]:
    """Extrai marcadores quantitativos/estatísticos que exigem lastro no briefing."""
    return [m.group(0).lower().strip() for m in _CLAIM_TOKEN_RE.finditer(text or "")]


def verify_no_fabricated_claims(
    candidate_beats: Sequence[Dict[str, Any]],
    allowed_source_texts: Sequence[str],
) -> Tuple[bool, List[str]]:
    """Verifica se uma reescrita (ex: LLM) introduziu números, porcentagens ou valores ausentes na fonte."""
    allowed_blob = " ".join(t for t in allowed_source_texts if t).lower()
    allowed_numbers = set(re.findall(r"\d+(?:[.,]\d+)?", allowed_blob))

    violations: List[str] = []
    for idx, beat in enumerate(candidate_beats):
        combined = f"{beat.get('headline', '')} {beat.get('narration', '')}"
        for claim in extract_numeric_claims(combined):
            nums = re.findall(r"\d+(?:[.,]\d+)?", claim)
            if any(n not in allowed_numbers for n in nums):
                violations.append(f"Cena {idx + 1} introduziu alegação numérica sem evidência: '{claim}'")
    return len(violations) == 0, violations


def estimate_narration_seconds(narration: str, words_per_second: float = 2.45) -> float:
    words = len(re.findall(r"\S+", narration or ""))
    return round(max(2.2, words / words_per_second + 0.35), 2)


def apply_brand_or_inspiration_palette(
    base_palette: Dict[str, str],
    brief: Dict[str, Any],
    references: Sequence[AnalyzedReference],
) -> Tuple[Dict[str, str], Optional[ReferenceInfluence]]:
    """Aplica cor de marca do briefing ou inspiração verificada mantendo fundo escuro editorial legível."""
    palette = dict(base_palette)
    influence: Optional[ReferenceInfluence] = None

    brand_colors = brief.get("brand_colors")
    if isinstance(brand_colors, list) and brand_colors:
        primary = str(brand_colors[0]).strip()
        if re.match(r"^#[0-9A-Fa-f]{6}$", primary):
            palette["accent"] = primary.upper()
            palette["caption_active"] = primary.upper()
        if len(brand_colors) > 1 and re.match(r"^#[0-9A-Fa-f]{6}$", str(brand_colors[1]).strip()):
            palette["accent_secondary"] = str(brand_colors[1]).strip().upper()
        return palette, None

    for ref in references:
        if ref.usage == "inspiration" and ref.secondary_hex:
            hex_clean = ref.secondary_hex.lstrip("#")
            r, g, b = int(hex_clean[0:2], 16), int(hex_clean[2:4], 16), int(hex_clean[4:6], 16)
            if max(r, g, b) >= 135:
                palette["accent_secondary"] = ref.secondary_hex.upper()
                influence = ReferenceInfluence(
                    ref_id=ref.ref_id,
                    usage="inspiration",
                    influence_type="palette",
                    note=f"Cor secundária {ref.secondary_hex} extraída da referência de inspiração.",
                )
                break

    return palette, influence


def run_deterministic_storyboard_checks(plan: StoryboardPlan) -> Dict[str, Any]:
    """Executa verificações determinísticas de cobertura, repetição, justificativa, texto e duração."""
    warnings: List[str] = []
    errors: List[str] = []

    if not plan.scenes:
        errors.append("Storyboard não possui cenas.")
        return {"valid": False, "errors": errors, "warnings": warnings}

    if plan.scenes[0].purpose != "hook":
        errors.append("A primeira cena deve cumprir o propósito 'hook'.")
    if plan.scenes[-1].purpose != "payoff":
        errors.append("A última cena deve cumprir o propósito 'payoff'.")

    prev_purpose = None
    prev_template = None
    consecutive_same_template = 1

    for scene in plan.scenes:
        tpl_errors = validate_scene_against_template(scene.to_dict())
        errors.extend(tpl_errors)

        if not scene.selection_rationale:
            warnings.append(f"Cena '{scene.id}' sem selection_rationale registrado.")

        headline_len = len(scene.on_screen_text.headline)
        if headline_len > 64:
            warnings.append(
                f"Cena '{scene.id}': headline com {headline_len} caracteres pode ficar denso em mobile."
            )

        if scene.purpose == prev_purpose and scene.purpose not in ("list_item", "showcase", "symptom"):
            warnings.append(f"Cena '{scene.id}' repete propósito consecutivo '{scene.purpose}'.")
        prev_purpose = scene.purpose

        if scene.template_id == prev_template:
            consecutive_same_template += 1
            if consecutive_same_template >= 3:
                warnings.append(
                    f"Cena '{scene.id}': template '{scene.template_id}' repetido 3+ vezes seguidas."
                )
        else:
            consecutive_same_template = 1
        prev_template = scene.template_id

    distinct_templates = {s.template_id for s in plan.scenes}
    if len(plan.scenes) >= 4 and len(distinct_templates) < 3:
        errors.append(
            f"Baixa diversidade visual: apenas {len(distinct_templates)} template(s) distinto(s) em {len(plan.scenes)} cenas."
        )

    planned_total = round(sum(s.estimated_duration_sec for s in plan.scenes), 2)
    return {
        "valid": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "planned_duration_sec": planned_total,
        "distinct_templates": sorted(distinct_templates),
    }


def build_storyboard_plan_from_beats(
    topic: str,
    slug: str,
    preset: SocialPreset,
    fps: int,
    template: str,
    beats: Sequence[Dict[str, Any]],
    palette: Dict[str, str],
    manim_spec: Dict[str, Any],
    brief: Optional[Dict[str, Any]] = None,
    duration_override: Optional[int] = None,
    references: Optional[Sequence[AnalyzedReference]] = None,
    domain_palette_key: str = "tech",
) -> StoryboardPlan:
    """Converte a escaleta de beats + referências analisadas em um `StoryboardPlan` v1.0.0 pontuado e validado."""
    brief = brief or {}
    references = list(references or [])
    target_duration = float(duration_override or brief.get("duration_sec") or preset.target_script_duration_sec)
    platform = infer_target_platform(preset.aspect_ratio, brief.get("platform"))

    logo_ref = next(
        (r for r in references if r.usage == "include" and r.media_type == "image" and r.role == "logo"),
        None,
    )
    includable_media = [
        r
        for r in references
        if r.usage == "include"
        and r.media_type in ("image", "video")
        and (logo_ref is None or r.ref_id != logo_ref.ref_id)
    ]
    inspiration_refs = [r for r in references if r.usage == "inspiration"]
    doc_refs = [r for r in references if r.media_type == "document" and r.extracted_text]

    explicit_theme_ref = brief.get("theme_ref")
    theme_profile = resolve_theme_profile(
        explicit_theme_ref or domain_palette_key,
        has_photography_focus=len(includable_media) >= 3 and not explicit_theme_ref,
    )
    seed_palette = theme_profile.palette if explicit_theme_ref else palette
    adjusted_palette, palette_influence = apply_brand_or_inspiration_palette(seed_palette, brief, references)

    synced_manim_spec = {
        **manim_spec,
        "background_color": adjusted_palette["surface"],
        "accent_color": adjusted_palette["accent"],
        "secondary_color": adjusted_palette["accent_secondary"],
        "text_color": adjusted_palette["ink"],
    }

    omitted_evidence: List[str] = []
    if template in ("product_promo", "commercial_showcase", "myth_busting") and not brief.get("proof_points"):
        omitted_evidence.append(
            "Nenhuma prova/estatística verificada informada em 'proof_points'; cenas de alegação quantitativa foram omitidas."
        )

    factual_constraints = [
        "Usar somente fatos, benefícios e provas fornecidos pelo usuário ou conhecimento técnico verificável.",
        "Não fabricar estatísticas, porcentagens, depoimentos, métricas de interface ou garantias comerciais.",
    ]

    unresolved_requests: List[UnresolvedAssetRequest] = []
    for idx, req_desc in enumerate(brief.get("requested_assets", []), start=1):
        unresolved_requests.append(
            UnresolvedAssetRequest(
                request_id=f"unresolved_{idx:02d}",
                scene_id=beats[min(idx, len(beats) - 1)]["id"],
                kind="user_asset_needed",
                description=str(req_desc),
                optional=True,
            )
        )

    scenes: List[StoryboardScene] = []
    media_cursor = 0
    previous_template_id: Optional[str] = None

    for idx, beat in enumerate(beats, start=1):
        preferred_tpl = str(beat["visual_type"])
        purpose = str(beat.get("role", "context"))
        included_refs: List[str] = list(beat.get("included_asset_refs", []))
        influences: List[ReferenceInfluence] = []

        # Se há mídia real disponível no manifesto, vincula à cena elegível
        if preferred_tpl == "media_showcase" and not included_refs and includable_media:
            chosen = includable_media[media_cursor % len(includable_media)]
            media_cursor += 1
            included_refs.append(chosen.ref_id)
            influences.append(
                ReferenceInfluence(
                    ref_id=chosen.ref_id,
                    usage="include",
                    influence_type="media_asset",
                    note=chosen.description or f"Mídia real exibida na cena ({chosen.role}).",
                )
            )
        elif (
            media_cursor < len(includable_media)
            and idx not in (1, len(beats))
            and preferred_tpl not in ("manim_diagram", "comparison_split", "checklist_steps", "ui_animation", "process_timeline")
            and not beat.get("preserve_visual_type")
        ):
            chosen = includable_media[media_cursor]
            media_cursor += 1
            included_refs.append(chosen.ref_id)
            influences.append(
                ReferenceInfluence(
                    ref_id=chosen.ref_id,
                    usage="include",
                    influence_type="media_asset",
                    note=chosen.description or f"Foto/vídeo fornecido pelo usuário ({chosen.role}).",
                )
            )

        est_sec = float(beat.get("estimated_duration_sec") or estimate_narration_seconds(beat["narration"]))
        has_media_for_scene = len(included_refs) > 0
        has_comp = bool(beat.get("left_label") or beat.get("right_label") or beat.get("left_points"))
        has_ui = bool(beat.get("ui_rows"))
        has_bullets = bool(beat.get("bullets"))
        has_metrics = bool(beat.get("metric_items"))

        selection = select_best_template_for_beat(
            purpose=purpose,
            aspect_ratio=preset.aspect_ratio,
            estimated_duration_sec=est_sec,
            has_included_media=has_media_for_scene,
            has_comparison_data=has_comp,
            has_ui_rows=has_ui,
            has_bullets=has_bullets,
            has_metrics=has_metrics,
            preferred_template_id=preferred_tpl,
            previous_template_id=previous_template_id,
            lock_preferred=bool(beat.get("lock_template")),
        )
        tpl_id = str(selection["template_id"])
        tpl_version = str(selection["template_version"])
        tpl_spec = get_scene_template(tpl_id)
        previous_template_id = tpl_id

        if idx == len(beats) and logo_ref is not None and logo_ref.ref_id not in included_refs:
            included_refs.append(logo_ref.ref_id)
            influences.append(
                ReferenceInfluence(
                    ref_id=logo_ref.ref_id,
                    usage="include",
                    influence_type="brand_logo",
                    note="Logotipo oficial exibido no encerramento comercial.",
                )
            )

        if idx == 1 and palette_influence is not None:
            influences.append(palette_influence)
        elif inspiration_refs and idx == 1:
            insp = inspiration_refs[0]
            influences.append(
                ReferenceInfluence(
                    ref_id=insp.ref_id,
                    usage="inspiration",
                    influence_type="framing",
                    note=insp.description or "Referência visual usada apenas como inspiração estética.",
                )
            )

        if doc_refs and idx == 2:
            influences.append(
                ReferenceInfluence(
                    ref_id=doc_refs[0].ref_id,
                    usage=doc_refs[0].usage,
                    influence_type="context_fact",
                    note="Contexto validado a partir de documento local fornecido.",
                )
            )

        ost = OnScreenText(
            headline=str(beat["headline"])[:72],
            highlight_word=str(beat["highlight_word"])[:36],
            kicker=beat.get("kicker"),
            secondary=beat.get("secondary"),
            bullets=list(beat.get("bullets", [])),
            left_label=beat.get("left_label"),
            left_points=list(beat.get("left_points", [])),
            right_label=beat.get("right_label"),
            right_points=list(beat.get("right_points", [])),
            cta_button=beat.get("cta_button"),
            pills=list(beat.get("pills", [])),
            metric_items=list(beat.get("metric_items", [])),
            ui_title=beat.get("ui_title"),
            ui_rows=list(beat.get("ui_rows", [])),
            sync_phrases=list(beat.get("sync_phrases", [])),
        )

        # Completa parâmetros obrigatórios quando o template pontuado exigir
        if tpl_id == "comparison_split":
            if not ost.left_label:
                ost.left_label = "ANTES / SINTOMA"
            if not ost.right_label:
                ost.right_label = "DEPOIS / SOLUÇÃO"
            if not ost.left_points:
                ost.left_points = [synced_manim_spec["nodes"][0], synced_manim_spec["subtitles"][0]]
            if not ost.right_points:
                ost.right_points = [synced_manim_spec["nodes"][-1], synced_manim_spec["subtitles"][-1]]
        elif tpl_id in ("checklist_steps", "process_timeline") and not ost.bullets:
            ost.bullets = list(synced_manim_spec["nodes"][:4])
        elif tpl_id == "ui_animation" and not ost.ui_rows:
            ost.ui_rows = [
                {"label": str(n)[:48], "status": str(s)[:24].upper(), "severity": "info"}
                for n, s in zip(synced_manim_spec["nodes"][:3], synced_manim_spec["subtitles"][:3])
            ]

        chosen_tr = str(beat.get("transition") or tpl_spec.default_transition)
        if chosen_tr not in tpl_spec.allowed_transitions:
            chosen_tr = tpl_spec.default_transition

        scenes.append(
            StoryboardScene(
                id=str(beat["id"]),
                order=idx,
                purpose=purpose,
                template_id=tpl_id,
                template_version=tpl_version,
                selection_rationale=str(selection["rationale"]),
                selection_score=float(selection["score"]),
                visual_intent=str(
                    beat.get("visual_intent")
                    or f"Apresentar '{purpose}' com '{tpl_id}' ({tpl_spec.narrative_family})."
                ),
                narration=str(beat["narration"]),
                on_screen_text=ost,
                included_asset_refs=included_refs,
                reference_influences=influences,
                transition_out=chosen_tr,
                entrance_ease=str(beat.get("entrance_ease", "expo.out")),
                estimated_duration_sec=est_sec,
            )
        )

    pace = (
        theme_profile.default_editing_pace
        if explicit_theme_ref
        else (
            "fast_social"
            if preset.aspect_ratio == "9:16"
            else ("educational_clear" if preset.aspect_ratio == "16:9" else "editorial_dynamic")
        )
    )
    creative_dir = CreativeDirection(
        theme_ref=theme_profile.theme_id,
        palette=adjusted_palette,
        visual_language=theme_profile.visual_language,
        motion_style="hyperframes-frame0-ready",
        editing_pace=pace,
        font_display=theme_profile.font_display,
        font_body=theme_profile.font_body,
        font_mono=theme_profile.font_mono,
        brand_logo_ref=logo_ref.ref_id if logo_ref else None,
    )

    plan = StoryboardPlan(
        schema_version=STORYBOARD_SCHEMA_VERSION,
        topic=topic,
        slug=slug,
        script_template=template,
        target_platform=platform,
        aspect_ratio=preset.aspect_ratio,
        fps=fps,
        target_duration_sec=target_duration,
        theme_ref=theme_profile.theme_id,
        objective=str(brief.get("objective") or f"Explicar e engajar sobre {topic}"),
        audience=str(brief.get("audience") or "Público geral no Instagram e Facebook"),
        tone=str(brief.get("tone") or "claro, dinâmico e direto"),
        key_points=list(brief.get("key_points", [])),
        factual_constraints=factual_constraints,
        omitted_missing_evidence=omitted_evidence,
        cta=str(
            brief.get("cta")
            or "Salve este vídeo para consultar depois e compartilhe com quem precisa aprender."
        ),
        creative_direction=creative_dir,
        manim_spec=synced_manim_spec,
        reference_summary=[r.to_summary_dict() for r in references],
        unresolved_asset_requests=unresolved_requests,
        scenes=scenes,
    )

    validate_storyboard_plan_dict(plan.to_dict())
    return plan
