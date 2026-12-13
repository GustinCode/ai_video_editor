"""Revisão estrutural e diagnósticos localizados por cena (Fase 6 & Addendum Add-on D).

Avalia deterministicamente e retorna `findings` vinculados a `scene_id` + `template_id` + `proposed_fix`:
1. Progressão narrativa (gancho -> desenvolvimento -> payoff/CTA).
2. Diversidade visual e detecção de repetição de templates (identificando a cena afetada e correção local).
3. Densidade textual, Safe Zones da Meta e detecção de colisão com a faixa de legendas dinâmicas.
4. Capacidades suportadas pelo renderizador e integridade de duração total.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from config.social_presets import SocialPreset

from .scene_ir.capabilities import REMOTION_CAPABILITIES, RendererCapabilityManifest
from .scene_ir.models import SceneIRDocument
from .scene_ir.timing import frames_to_seconds
from .storyboard_models import StoryboardPlan
from .template_registry import score_templates_for_beat


def _rects_overlap(a: Dict[str, float], b: Dict[str, float]) -> bool:
    return (
        a["x"] < b["x"] + b["width"]
        and a["x"] + a["width"] > b["x"]
        and a["y"] < b["y"] + b["height"]
        and a["y"] + a["height"] > b["y"]
    )


def review_storyboard_and_scene_ir(
    plan: StoryboardPlan,
    preset: SocialPreset,
    scene_ir: Optional[SceneIRDocument] = None,
    capabilities: RendererCapabilityManifest = REMOTION_CAPABILITIES,
    allow_extended_duration: bool = False,
) -> Dict[str, Any]:
    """Executa auditoria estrutural completa retornando diagnósticos acionáveis por `scene_id`."""
    issues: List[str] = []
    warnings: List[str] = []
    findings: List[Dict[str, Any]] = []

    def _add_finding(
        code: str,
        severity: str,
        message: str,
        proposed_fix: str,
        scene_id: Optional[str] = None,
        template_id: Optional[str] = None,
        element_id: Optional[str] = None,
    ) -> None:
        entry: Dict[str, Any] = {
            "code": code,
            "severity": severity,
            "message": message,
            "proposed_fix": proposed_fix,
        }
        if scene_id:
            entry["scene_id"] = scene_id
        if template_id:
            entry["template_id"] = template_id
        if element_id:
            entry["element_id"] = element_id
        findings.append(entry)
        if severity == "error":
            issues.append(message)
        else:
            warnings.append(message)

    scenes = plan.scenes
    total_scenes = len(scenes)
    if total_scenes < 2:
        _add_finding(
            code="INCOMPLETE_NARRATIVE",
            severity="error",
            message="Narrativa incompleta: mínimo de 2 cenas exigido (hook + payoff).",
            proposed_fix="Adicionar ao menos uma cena inicial 'hook' e uma cena final 'payoff'.",
        )

    # 1. Progressão narrativa
    has_hook = bool(scenes and scenes[0].purpose == "hook")
    has_payoff = bool(scenes and scenes[-1].purpose == "payoff")
    has_development = total_scenes >= 3 and any(
        s.purpose not in ("hook", "payoff") for s in scenes[1:-1]
    )
    if scenes and not has_hook:
        _add_finding(
            code="MISSING_HOOK",
            severity="error",
            scene_id=scenes[0].id,
            template_id=scenes[0].template_id,
            message=f"Cena inicial '{scenes[0].id}' não usa purpose='hook'.",
            proposed_fix="Alterar purpose da primeira cena para 'hook' com template 'hero_kinetic' ou 'kinetic_typography'.",
        )
    if scenes and not has_payoff:
        _add_finding(
            code="MISSING_PAYOFF",
            severity="error",
            scene_id=scenes[-1].id,
            template_id=scenes[-1].template_id,
            message=f"Cena final '{scenes[-1].id}' não usa purpose='payoff'.",
            proposed_fix="Alterar purpose da última cena para 'payoff' com template 'payoff_cta'.",
        )
    if total_scenes >= 3 and not has_development:
        _add_finding(
            code="MISSING_DEVELOPMENT",
            severity="error",
            scene_id=scenes[1].id,
            template_id=scenes[1].template_id,
            message="Ausência de cenas de desenvolvimento entre hook e payoff.",
            proposed_fix="Atribuir propósito de desenvolvimento (ex: 'context', 'comparison', 'mechanism', 'process') às cenas intermediárias.",
        )

    # 2. Diversidade visual e repetição consecutiva de templates por cena
    templates_used = [s.template_id for s in scenes]
    unique_templates = sorted(set(templates_used))
    diversity_ratio = round(len(unique_templates) / max(1, total_scenes), 3)

    max_consecutive = 1
    cur_run = 1
    for i in range(1, len(scenes)):
        cur_scene = scenes[i]
        if cur_scene.template_id == scenes[i - 1].template_id:
            cur_run += 1
            max_consecutive = max(max_consecutive, cur_run)
            if cur_run >= 3:
                alt_candidates = score_templates_for_beat(
                    purpose=cur_scene.purpose,
                    aspect_ratio=preset.aspect_ratio,
                    estimated_duration_sec=cur_scene.estimated_duration_sec,
                    has_included_media=bool(cur_scene.included_asset_refs),
                    previous_template_id=cur_scene.template_id,
                )
                alt_tpl = next(
                    (c["template_id"] for c in alt_candidates if c["template_id"] != cur_scene.template_id),
                    "process_timeline",
                )
                _add_finding(
                    code="REPEATED_TEMPLATE",
                    severity="error",
                    scene_id=cur_scene.id,
                    template_id=cur_scene.template_id,
                    message=(
                        f"Cena '{cur_scene.id}' repete o template '{cur_scene.template_id}' "
                        f"pela {cur_run}ª vez consecutiva."
                    ),
                    proposed_fix=(
                        f"Substituir template_id da cena '{cur_scene.id}' por '{alt_tpl}' "
                        "sem alterar as demais cenas."
                    ),
                )
        else:
            cur_run = 1

    if total_scenes >= 4 and len(unique_templates) < 3:
        offending = scenes[min(2, len(scenes) - 2)]
        _add_finding(
            code="LOW_TEMPLATE_DIVERSITY",
            severity="error",
            scene_id=offending.id,
            template_id=offending.template_id,
            message=f"Diversidade insuficiente: apenas {len(unique_templates)} templates únicos em {total_scenes} cenas.",
            proposed_fix=f"Variar template da cena '{offending.id}' para uma família complementar compatível com '{offending.purpose}'.",
        )

    # 3. Densidade textual para leitura mobile
    max_headline_words = 0
    max_headline_chars = 0
    for s in scenes:
        hl = s.on_screen_text.headline.strip()
        words = len(re.findall(r"\S+", hl))
        max_headline_words = max(max_headline_words, words)
        max_headline_chars = max(max_headline_chars, len(hl))
        if words > 10 or len(hl) > 68:
            _add_finding(
                code="DENSE_HEADLINE",
                severity="warning",
                scene_id=s.id,
                template_id=s.template_id,
                message=f"Densidade textual elevada na cena '{s.id}': headline com {words} palavras ({len(hl)} chars).",
                proposed_fix=f"Reduzir on_screen_text.headline da cena '{s.id}' para <= 7 palavras mantendo highlight_word.",
            )

    # 4. Safe Zones & Detecção de Colisão com Faixa de Legendas Dinâmicas
    sz = preset.safe_zones
    cbox = sz.content_box(preset.width, preset.height)
    safe_zone_ok = cbox["width"] >= 700 and cbox["height"] >= 700
    if preset.aspect_ratio == "9:16" and (sz.top < 220 or sz.bottom < 340):
        _add_finding(
            code="UNSAFE_PRESET_MARGINS",
            severity="error",
            message=f"Safe Zone 9:16 insuficiente para overlays de Reels/Stories (top={sz.top}, bottom={sz.bottom}).",
            proposed_fix="Ajustar safe_zones para top >= 250px e bottom >= 380px.",
        )
    if not safe_zone_ok:
        _add_finding(
            code="SMALL_CONTENT_BOX",
            severity="error",
            message=f"Área útil de Safe Zone reduzida demais: {cbox['width']}x{cbox['height']}px.",
            proposed_fix="Reduzir margens excessivas para preservar área útil >= 700x700px.",
        )

    ir_duration_sec: Optional[float] = None
    capability_violations: List[str] = []
    element_safe_zone_ok = True
    caption_collision_free = True

    if scene_ir is not None:
        ir_dict = scene_ir.to_dict()
        capability_violations = capabilities.check_scene_ir(ir_dict)
        for v in capability_violations:
            _add_finding(
                code="UNSUPPORTED_CAPABILITY",
                severity="error",
                message=v,
                proposed_fix="Remover propriedade não suportada ou converter para template compatível com Remotion.",
            )

        ir_duration_sec = round(frames_to_seconds(scene_ir.total_frames, scene_ir.fps), 2)
        ir_cbox = scene_ir.canvas.content_box()
        caption_reserved_px = int(round(float(preset.typography.caption_px) * 2.9))
        has_active_captions = len(scene_ir.caption_markers) > 0
        caption_band_rect = {
            "x": float(ir_cbox["x"]),
            "y": float(ir_cbox["y"] + ir_cbox["height"] - caption_reserved_px + 4),
            "width": float(ir_cbox["width"]),
            "height": float(max(40, caption_reserved_px - 4)),
        }

        for sc in scene_ir.scenes:
            for elem in sc.elements:
                tf = elem.transform
                elem_rect = {
                    "x": float(tf.x),
                    "y": float(tf.y),
                    "width": float(tf.width),
                    "height": float(tf.height),
                }
                if (
                    tf.x < ir_cbox["x"] - 2
                    or tf.y < ir_cbox["y"] - 2
                    or (tf.x + tf.width) > (ir_cbox["x"] + ir_cbox["width"] + 2)
                    or (tf.y + tf.height) > (ir_cbox["y"] + ir_cbox["height"] + 2)
                ):
                    element_safe_zone_ok = False
                    _add_finding(
                        code="OUT_OF_SAFE_ZONE",
                        severity="error",
                        scene_id=sc.scene_id,
                        template_id=sc.template_id,
                        element_id=elem.element_id,
                        message=(
                            f"Elemento '{elem.element_id}' na cena '{sc.scene_id}' "
                            f"invade a margem de Safe Zone ({tf.x}, {tf.y}, {tf.width}x{tf.height})."
                        ),
                        proposed_fix=(
                            f"Restringir transform do elemento '{elem.element_id}' à content_box "
                            f"({ir_cbox['x']}, {ir_cbox['y']}, {ir_cbox['width']}x{ir_cbox['height']})."
                        ),
                    )
                elif _rects_overlap(elem_rect, caption_band_rect) and (
                    has_active_captions or elem.props.get("check_caption_collision", True)
                ):
                    # Verifica colisão explícita com a reserva inferior das legendas dinâmicas
                    max_stage_bottom = ir_cbox["y"] + ir_cbox["height"] - caption_reserved_px
                    if (tf.y + tf.height) > max_stage_bottom + 4:
                        caption_collision_free = False
                        _add_finding(
                            code="CAPTION_COLLISION",
                            severity="error",
                            scene_id=sc.scene_id,
                            template_id=sc.template_id,
                            element_id=elem.element_id,
                            message=(
                                f"Elemento '{elem.element_id}' na cena '{sc.scene_id}' colide com "
                                f"a faixa reservada de legendas dinâmicas (y_end={tf.y + tf.height} > {max_stage_bottom})."
                            ),
                            proposed_fix=(
                                f"Reduzir height ou y do elemento '{elem.element_id}' na cena '{sc.scene_id}' "
                                f"para terminar acima de y={max_stage_bottom}px."
                            ),
                        )

    effective_duration = (
        ir_duration_sec
        if ir_duration_sec is not None
        else round(sum(s.estimated_duration_sec for s in scenes), 2)
    )
    max_allowed_dur = max(float(preset.max_duration_sec), float(plan.target_duration_sec) * 1.35)
    if not allow_extended_duration and effective_duration > max_allowed_dur:
        _add_finding(
            code="RUNTIME_EXCEEDS_PRESET",
            severity="warning",
            message=f"Duração total ({effective_duration}s) supera a faixa habitual do formato ({preset.max_duration_sec}s).",
            proposed_fix="Enxugar narração das cenas intermediárias ou usar formato 16:9 / --duration explícito.",
        )

    return {
        "passed": len(issues) == 0,
        "issues": issues,
        "warnings": warnings,
        "findings": findings,
        "narrative_progression": {
            "has_hook": has_hook,
            "has_development": has_development or total_scenes == 2,
            "has_payoff": has_payoff,
            "scene_count": total_scenes,
        },
        "scene_diversity": {
            "unique_templates": unique_templates,
            "unique_count": len(unique_templates),
            "diversity_ratio": diversity_ratio,
            "max_consecutive_same_template": max_consecutive,
        },
        "text_density": {
            "max_headline_words": max_headline_words,
            "max_headline_chars": max_headline_chars,
        },
        "safe_zones": {
            "content_box": cbox,
            "preset_safe": safe_zone_ok,
            "elements_within_safe_zone": element_safe_zone_ok,
            "caption_collision_free": caption_collision_free,
        },
        "capabilities": {
            "renderer_id": capabilities.renderer_id,
            "supported": len(capability_violations) == 0,
        },
        "runtime": {
            "target_duration_sec": plan.target_duration_sec,
            "effective_duration_sec": effective_duration,
        },
    }
