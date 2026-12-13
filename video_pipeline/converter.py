"""Conversor explícito Storyboard Plan (+ timings pós-TTS + legendas + AssetManifest) -> Scene IR v1.0.0.

Regras arquiteturais:
- Os intervalos de quadros `[start_frame, end_frame)` são calculados uma única vez a partir dos tempos pós-TTS.
- Gera `SceneSyncMarker`s vinculando timestamps de palavras/frases (WhisperX/TTS) a gatilhos visuais de cada cena.
- Todos os assets referenciados devem existir no `AssetManifest` como recursos `include` resolvidos.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Sequence

from .scene_ir.assets import AssetManifest, AssetResolutionError
from .scene_ir.models import (
    AnimationSpec,
    AudioTrackSpec,
    CanvasSpec,
    CaptionMarkerSpec,
    ElementNode,
    KeyframeSpec,
    SafeZonesSpec,
    SceneBlock,
    SceneIRDocument,
    SceneSyncMarker,
    TransformSpec,
    TransitionSpec,
)
from .scene_ir.timing import (
    build_contiguous_scene_intervals,
    seconds_to_frames,
)
from .scene_ir.validator import validate_scene_ir_dict
from .versioning import SCENE_IR_SCHEMA_VERSION


def _extract_scene_plan_lookup(storyboard: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    plan = storyboard.get("storyboard_plan")
    if isinstance(plan, dict) and isinstance(plan.get("scenes"), list):
        return {str(s["id"]): s for s in plan["scenes"] if isinstance(s, dict) and "id" in s}
    return {}


def _clean_token(text: str) -> str:
    return re.sub(r"[^a-z0-9à-ÿ]+", "", text.lower())


def _build_scene_sync_markers(
    scene_id: str,
    template_id: str,
    s_start: int,
    s_end: int,
    template_params: Dict[str, Any],
    diagram_nodes: Sequence[str],
    scene_captions: Sequence[CaptionMarkerSpec],
) -> List[SceneSyncMarker]:
    """Deriva marcadores de sincronização áudio-visual a partir dos timestamps de palavras ou divisão da cena."""
    dur = max(1, s_end - s_start)
    markers: List[SceneSyncMarker] = []

    if template_id == "comparison_split":
        # Procura palavra de virada ("com", "depois", "prática", "correto", "já") nas legendas da cena
        pivot_words = {"com", "depois", "pratica", "prática", "correto", "ja", "já", "ajuste", "metodo", "método"}
        matched_frame: Optional[int] = None
        for cap in scene_captions:
            tok = _clean_token(cap.text)
            if tok in pivot_words and cap.start_frame > s_start + 3:
                matched_frame = min(s_end - 1, max(s_start + 2, cap.start_frame))
                break
        trigger_f = matched_frame if matched_frame is not None else (s_start + max(1, int(round(dur * 0.38))))
        markers.append(
            SceneSyncMarker(
                marker_id=f"{scene_id}_reveal_after",
                label=str(template_params.get("right_label") or "reveal_after"),
                frame=min(s_end - 1, trigger_f),
                local_frame=max(0, min(dur - 1, trigger_f - s_start)),
                action="reveal_after",
            )
        )
        return markers

    # Determina lista de itens sincronizáveis na cena
    step_labels: List[str] = []
    if isinstance(template_params.get("ui_rows"), list) and template_params["ui_rows"]:
        step_labels = [str(r.get("label", f"row_{i}")) for i, r in enumerate(template_params["ui_rows"])]
    elif isinstance(template_params.get("metric_items"), list) and template_params["metric_items"]:
        step_labels = [str(m.get("label", f"metric_{i}")) for i, m in enumerate(template_params["metric_items"])]
    elif isinstance(template_params.get("bullets"), list) and template_params["bullets"]:
        step_labels = [str(b) for b in template_params["bullets"][:4]]
    elif isinstance(template_params.get("sync_phrases"), list) and template_params["sync_phrases"]:
        step_labels = [str(p) for p in template_params["sync_phrases"][:4]]
    elif template_id in ("split_cards", "process_timeline", "checklist_steps", "metrics_grid"):
        step_labels = [str(n) for n in list(diagram_nodes)[:4]]

    if not step_labels:
        return markers

    count = len(step_labels)
    last_local = 0
    for idx, label in enumerate(step_labels):
        default_local = min(dur - 1, int(round((idx / max(1, count)) * dur)))
        chosen_local = max(last_local, default_local)

        if idx > 0 and scene_captions:
            # Tenta alinhar ao timestamp real da primeira palavra significativa do item
            keywords = [
                _clean_token(w)
                for w in label.split()
                if len(_clean_token(w)) >= 4
            ]
            for cap in scene_captions:
                cap_local = cap.start_frame - s_start
                if cap_local <= last_local or cap_local >= dur:
                    continue
                cap_tok = _clean_token(cap.text)
                if cap_tok and any(kw in cap_tok or cap_tok in kw for kw in keywords):
                    chosen_local = cap_local
                    break

        abs_frame = min(s_end - 1, s_start + chosen_local)
        markers.append(
            SceneSyncMarker(
                marker_id=f"{scene_id}_step_{idx + 1}",
                label=label[:48],
                frame=abs_frame,
                local_frame=chosen_local,
                action="step_focus",
                step_index=idx,
            )
        )
        last_local = chosen_local

    return markers


def convert_storyboard_to_scene_ir(
    storyboard: Dict[str, Any],
    timings_data: Dict[str, Any],
    captions: Optional[Sequence[Dict[str, Any]]] = None,
    asset_manifest: Optional[AssetManifest] = None,
    audio_asset_id: Optional[str] = "audio_master",
    manim_asset_id: Optional[str] = "manim_diagram_01",
    ir_id: str = "ir_main",
) -> SceneIRDocument:
    """Converte Storyboard + tempos pós-TTS + legendas + AssetManifest em um `SceneIRDocument` validado."""
    captions = list(captions or [])
    manifest = asset_manifest or AssetManifest()

    preset = storyboard["preset"]
    fps = int(preset.get("fps") or preset.get("default_fps") or 30)
    width = int(preset["width"])
    height = int(preset["height"])
    aspect_ratio = str(preset["aspect_ratio"])

    sz_raw = preset["safe_zones"]
    safe_zones = SafeZonesSpec(
        top=int(sz_raw["top"]),
        bottom=int(sz_raw["bottom"]),
        left=int(sz_raw["left"]),
        right=int(sz_raw["right"]),
    )
    palette = dict(storyboard["art_direction"]["palette"])
    canvas = CanvasSpec(
        width=width,
        height=height,
        background=palette["background"],
        coordinate_unit="px",
        safe_zones=safe_zones,
    )
    cbox = canvas.content_box()

    timed_beats = timings_data.get("beats", [])
    total_duration_sec = float(timings_data["total_duration_sec"])
    total_frames, intervals = build_contiguous_scene_intervals(
        timed_beats=timed_beats,
        total_duration_sec=total_duration_sec,
        fps=fps,
    )

    caption_markers: List[CaptionMarkerSpec] = []
    for cap in captions:
        start_ms = max(0.0, float(cap.get("startMs", 0.0)))
        end_ms = max(start_ms, float(cap.get("endMs", start_ms)))
        start_f = min(total_frames, seconds_to_frames(start_ms / 1000.0, fps))
        end_f = min(total_frames, max(start_f, seconds_to_frames(end_ms / 1000.0, fps)))
        caption_markers.append(
            CaptionMarkerSpec(
                text=str(cap.get("text", "")),
                start_ms=start_ms,
                end_ms=end_ms,
                timestamp_ms=float(cap["timestampMs"]) if cap.get("timestampMs") is not None else None,
                confidence=float(cap["confidence"]) if cap.get("confidence") is not None else None,
                start_frame=start_f,
                end_frame=end_f,
            )
        )

    plan_dict = storyboard.get("storyboard_plan", {}) if isinstance(storyboard.get("storyboard_plan"), dict) else {}
    plan_scenes_by_id = _extract_scene_plan_lookup(storyboard)
    manim_spec = storyboard.get("manim_spec", {})
    diagram_nodes = list(manim_spec.get("nodes", []))
    diagram_subtitles = list(manim_spec.get("subtitles", []))

    header_reserved_px = 76
    caption_reserved_px = int(round(float(preset["typography"]["caption_px"]) * 2.9))
    stage_top = cbox["y"] + header_reserved_px
    stage_height = max(240, cbox["height"] - header_reserved_px - caption_reserved_px)

    scene_blocks: List[SceneBlock] = []
    arrival_frames = max(5, int(round(0.28 * fps)))
    transition_frames = max(4, int(round(0.16 * fps)))

    for idx, (beat, interval) in enumerate(zip(timed_beats, intervals)):
        scene_id = str(beat["id"])
        plan_scene = plan_scenes_by_id.get(scene_id, {})
        ost = plan_scene.get("on_screen_text", {})

        template_id = str(plan_scene.get("template_id") or beat.get("visual_type") or "split_cards")
        template_version = plan_scene.get("template_version") or beat.get("template_version")
        selection_rationale = plan_scene.get("selection_rationale") or beat.get("selection_rationale")
        role = str(plan_scene.get("purpose") or beat.get("role") or "context")
        headline = str(ost.get("headline") or beat["headline"])
        highlight_word = str(ost.get("highlight_word") or beat["highlight_word"])
        narration = str(beat["narration"])
        entrance_ease = str(plan_scene.get("entrance_ease") or beat.get("entrance_ease") or "expo.out")
        tr_kind = str(plan_scene.get("transition_out") or beat.get("transition") or "dip_cut")

        s_start = interval.start_frame
        s_end = interval.end_frame
        is_first = idx == 0

        template_params: Dict[str, Any] = {}
        for key in (
            "kicker",
            "secondary",
            "bullets",
            "left_label",
            "left_points",
            "right_label",
            "right_points",
            "cta_button",
            "pills",
            "metric_items",
            "ui_title",
            "ui_rows",
            "sync_phrases",
        ):
            val = ost.get(key) if key in ost else beat.get(key)
            if val not in (None, [], ""):
                template_params[key] = val

        included_refs: List[str] = list(
            plan_scene.get("included_asset_refs") or beat.get("included_asset_refs") or []
        )

        headline_elem_id = f"{scene_id}_headline"
        stage_elem_id = f"{scene_id}_stage"
        title_box_h = min(220, stage_height // 3)
        body_box_h = max(160, stage_height - title_box_h)

        elements: List[ElementNode] = [
            ElementNode(
                element_id=headline_elem_id,
                type="text",
                start_frame=s_start,
                end_frame=s_end,
                transform=TransformSpec(
                    x=float(cbox["x"]),
                    y=float(stage_top),
                    width=float(cbox["width"]),
                    height=float(title_box_h),
                    z_index=10,
                ),
                props={
                    "text": headline,
                    "highlight_word": highlight_word,
                    "role": "headline",
                },
                style={
                    "font_size": int(
                        preset["typography"]["hero_title_px"]
                        if is_first
                        else preset["typography"]["section_title_px"]
                    ),
                    "color": palette["ink"],
                    "highlight_color": palette["accent"],
                },
            ),
            ElementNode(
                element_id=stage_elem_id,
                type="shape",
                start_frame=s_start,
                end_frame=s_end,
                transform=TransformSpec(
                    x=float(cbox["x"]),
                    y=float(stage_top + title_box_h),
                    width=float(cbox["width"]),
                    height=float(body_box_h),
                    z_index=5,
                ),
                props={
                    "shape": "rounded_rect",
                    "template_id": template_id,
                },
                style={
                    "fill": palette["surface"],
                    "stroke": palette["surface_alt"],
                    "border_radius": 28,
                },
            ),
        ]

        if template_id == "manim_diagram" and manim_asset_id and manifest.has(manim_asset_id):
            elements.append(
                ElementNode(
                    element_id=f"{scene_id}_manim_video",
                    type="manim_video",
                    start_frame=s_start,
                    end_frame=s_end,
                    asset_ref=manim_asset_id,
                    transform=TransformSpec(
                        x=float(cbox["x"] + 24),
                        y=float(stage_top + title_box_h + 24),
                        width=float(max(120, cbox["width"] - 48)),
                        height=float(max(120, body_box_h - 48)),
                        z_index=8,
                    ),
                    props={"muted": True, "fit": "cover"},
                )
            )

        for ref_idx, ref_id in enumerate(included_refs):
            if str(ref_id).startswith("unresolved_"):
                raise AssetResolutionError(
                    f"Cena '{scene_id}' referencia asset não resolvido '{ref_id}'. "
                    "Assets pendentes/placeholders não podem ser enviados à renderização."
                )
            asset_rec = manifest.get(ref_id)
            elem_type = "video" if asset_rec.media_type == "video" else "image"
            elements.append(
                ElementNode(
                    element_id=f"{scene_id}_media_{ref_idx + 1}",
                    type=elem_type,
                    start_frame=s_start,
                    end_frame=s_end,
                    asset_ref=asset_rec.asset_id,
                    transform=TransformSpec(
                        x=float(cbox["x"] + 24),
                        y=float(stage_top + title_box_h + 24),
                        width=float(max(120, cbox["width"] - 48)),
                        height=float(max(120, body_box_h - 48)),
                        z_index=9,
                    ),
                    props={"role": asset_rec.role or "showcase", "fit": "cover"},
                )
            )

        animations: List[AnimationSpec] = []
        if not is_first and (s_end - s_start) > 2:
            anim_end = min(s_end, s_start + arrival_frames)
            if anim_end > s_start:
                animations.append(
                    AnimationSpec(
                        animation_id=f"{scene_id}_stage_enter_scale",
                        target_element_id=stage_elem_id,
                        property="transform.scale",
                        start_frame=s_start,
                        end_frame=anim_end,
                        easing=entrance_ease,
                        keyframes=[
                            KeyframeSpec(frame=s_start, value=0.95),
                            KeyframeSpec(frame=anim_end, value=1.0),
                        ],
                    )
                )
                animations.append(
                    AnimationSpec(
                        animation_id=f"{scene_id}_headline_enter_opacity",
                        target_element_id=headline_elem_id,
                        property="transform.opacity",
                        start_frame=s_start,
                        end_frame=anim_end,
                        easing=entrance_ease,
                        keyframes=[
                            KeyframeSpec(frame=s_start, value=0.0),
                            KeyframeSpec(frame=anim_end, value=1.0),
                        ],
                    )
                )

        media_elems = [e for e in elements if e.type == "image" and e.props.get("role") != "logo"]
        if media_elems and (s_end - s_start) > 4:
            target_media = media_elems[0]
            animations.append(
                AnimationSpec(
                    animation_id=f"{scene_id}_ken_burns",
                    target_element_id=target_media.element_id,
                    property="transform.scale",
                    start_frame=s_start,
                    end_frame=s_end,
                    easing="linear",
                    keyframes=[
                        KeyframeSpec(frame=s_start, value=1.0),
                        KeyframeSpec(frame=s_end, value=1.055),
                    ],
                )
            )

        scene_caps = [
            cm for cm in caption_markers if s_start <= cm.start_frame < s_end
        ]
        sync_markers = _build_scene_sync_markers(
            scene_id=scene_id,
            template_id=template_id,
            s_start=s_start,
            s_end=s_end,
            template_params=template_params,
            diagram_nodes=diagram_nodes,
            scene_captions=scene_caps,
        )

        scene_blocks.append(
            SceneBlock(
                scene_id=scene_id,
                order=idx + 1,
                role=role,
                template_id=template_id,
                template_version=str(template_version) if template_version else None,
                selection_rationale=str(selection_rationale) if selection_rationale else None,
                start_frame=s_start,
                end_frame=s_end,
                headline=headline,
                highlight_word=highlight_word,
                narration=narration,
                entrance_ease=entrance_ease,
                transition_out=TransitionSpec(
                    kind=tr_kind,
                    duration_frames=min(transition_frames, max(1, s_end - s_start)),
                ),
                elements=elements,
                animations=animations,
                template_params=template_params,
                sync_markers=sync_markers,
                reference_influences=list(
                    plan_scene.get("reference_influences") or beat.get("reference_influences") or []
                ),
            )
        )

    audio_tracks: List[AudioTrackSpec] = []
    if audio_asset_id and manifest.has(audio_asset_id):
        audio_tracks.append(
            AudioTrackSpec(
                track_id="track_master_audio",
                role="master_mix",
                asset_ref=audio_asset_id,
                start_frame=0,
                end_frame=total_frames,
                volume=1.0,
            )
        )

    brand_logo_ref = plan_dict.get("creative_direction", {}).get("brand_logo_ref")
    theme_ref = plan_dict.get("theme_ref") or plan_dict.get("creative_direction", {}).get("theme_ref")

    doc = SceneIRDocument(
        schema_version=SCENE_IR_SCHEMA_VERSION,
        ir_id=ir_id,
        topic=str(storyboard["topic"]),
        aspect_ratio=aspect_ratio,
        theme_ref=str(theme_ref) if theme_ref else None,
        fps=fps,
        total_frames=total_frames,
        canvas=canvas,
        palette=palette,
        preset_meta=dict(preset),
        diagram_nodes=diagram_nodes,
        diagram_subtitles=diagram_subtitles,
        assets=manifest.list_records(),
        scenes=scene_blocks,
        audio_tracks=audio_tracks,
        caption_markers=caption_markers,
        metadata={
            "slug": storyboard.get("slug", ""),
            "script_template": storyboard.get("script_template", "educational"),
            "audio_total_duration_sec": total_duration_sec,
            "brand_logo_ref": brand_logo_ref,
        },
    )

    validate_scene_ir_dict(doc.to_dict(), verify_files_exist=False)
    return doc
