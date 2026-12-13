"""Adaptador Remotion oficial: converte `CompiledSceneIR` no contrato `ViralCompositionProps`."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Tuple

from ..scene_ir.capabilities import REMOTION_CAPABILITIES, RendererCapabilityManifest
from ..scene_ir.compiler import CompiledSceneIR, compile_scene_ir
from ..scene_ir.models import AssetRecord, SceneIRDocument
from ..scene_ir.timing import frames_to_seconds
from .base import RenderAdapter


class RemotionAdapter(RenderAdapter):
    """Converte Scene IR compilado nas props consumidas pelo `ViralComposition` (Remotion)."""

    @property
    def capabilities(self) -> RendererCapabilityManifest:
        return REMOTION_CAPABILITIES

    def compile(self, document: SceneIRDocument, verify_files_exist: bool = True) -> CompiledSceneIR:
        return compile_scene_ir(
            document=document,
            capabilities=self.capabilities,
            verify_files_exist=verify_files_exist,
        )

    def plan_staged_assets(
        self,
        compiled: CompiledSceneIR,
        run_id: str,
    ) -> Tuple[Dict[str, str], List[Tuple[AssetRecord, str]]]:
        """Planeja nomes públicos relativos em `render_assets/<run_id>/` para cada asset do Scene IR."""
        assets_rel_dir = Path("render_assets") / run_id
        rel_by_id: Dict[str, str] = {}
        copy_plan: List[Tuple[AssetRecord, str]] = []

        for asset in compiled.document.assets:
            src_ext = Path(asset.path).suffix.lower() or ".bin"
            if asset.media_type == "audio" and asset.asset_id == "audio_master":
                staged_name = "voiceover.wav"
            elif asset.media_type == "manim_video":
                staged_name = "diagram.mp4"
            else:
                safe_id = "".join(c if c.isalnum() or c in ("_", "-") else "_" for c in asset.asset_id)
                staged_name = f"{safe_id}{src_ext}"

            rel_path = (assets_rel_dir / staged_name).as_posix()
            rel_by_id[asset.asset_id] = rel_path
            copy_plan.append((asset, rel_path))

        return rel_by_id, copy_plan

    def build_render_payload(
        self,
        compiled: CompiledSceneIR,
        run_id: str,
    ) -> Dict[str, Any]:
        """Gera `ViralCompositionProps` derivando durações, offsets, syncMarkers e mídias do Scene IR validado."""
        doc = compiled.document
        fps = doc.fps
        rel_by_id, _ = self.plan_staged_assets(compiled, run_id)

        audio_rel = ""
        if doc.audio_tracks:
            primary_audio_ref = doc.audio_tracks[0].asset_ref
            audio_rel = rel_by_id.get(primary_audio_ref, "")

        manim_rel = ""
        for asset in doc.assets:
            if asset.media_type == "manim_video":
                manim_rel = rel_by_id.get(asset.asset_id, "")
                break

        brand_logo_ref = doc.metadata.get("brand_logo_ref")
        brand_logo_rel = rel_by_id.get(str(brand_logo_ref), "") if brand_logo_ref else ""

        beats_payload: List[Dict[str, Any]] = []
        for scene in doc.scenes:
            start_sec = round(frames_to_seconds(scene.start_frame, fps), 3)
            end_sec = (
                compiled.total_duration_sec
                if scene.order == len(doc.scenes)
                else round(frames_to_seconds(scene.end_frame, fps), 3)
            )
            beat_item: Dict[str, Any] = {
                "id": scene.scene_id,
                "role": scene.role,
                "headline": scene.headline,
                "highlight_word": scene.highlight_word,
                "narration": scene.narration,
                "visual_type": scene.template_id,
                "transition": scene.transition_out.kind,
                "entrance_ease": scene.entrance_ease,
                "startFrame": scene.start_frame,
                "endFrame": scene.end_frame,
                "startSec": start_sec,
                "endSec": end_sec,
                "durationSec": round(max(0.033, end_sec - start_sec), 3),
            }
            if scene.template_version:
                beat_item["template_version"] = scene.template_version
            if scene.selection_rationale:
                beat_item["selection_rationale"] = scene.selection_rationale
            if scene.sync_markers:
                beat_item["syncMarkers"] = [m.to_dict() for m in scene.sync_markers]

            media_elem = next(
                (
                    e
                    for e in scene.elements
                    if e.type in ("image", "video")
                    and e.asset_ref
                    and e.asset_ref != brand_logo_ref
                ),
                None,
            )
            if media_elem and media_elem.asset_ref:
                beat_item["mediaFileName"] = rel_by_id.get(media_elem.asset_ref, "")
                beat_item["mediaType"] = media_elem.type

            tp = scene.template_params
            if tp.get("secondary"):
                beat_item["secondary"] = tp["secondary"]
            if tp.get("kicker"):
                beat_item["kicker"] = tp["kicker"]
            if tp.get("bullets"):
                beat_item["bullets"] = list(tp["bullets"])
            if tp.get("left_label"):
                beat_item["leftLabel"] = tp["left_label"]
            if tp.get("left_points"):
                beat_item["leftPoints"] = list(tp["left_points"])
            if tp.get("right_label"):
                beat_item["rightLabel"] = tp["right_label"]
            if tp.get("right_points"):
                beat_item["rightPoints"] = list(tp["right_points"])
            if tp.get("cta_button"):
                beat_item["ctaButton"] = tp["cta_button"]
            if tp.get("pills"):
                beat_item["pills"] = list(tp["pills"])
            if tp.get("metric_items"):
                beat_item["metricItems"] = list(tp["metric_items"])
            if tp.get("ui_title"):
                beat_item["uiTitle"] = tp["ui_title"]
            if tp.get("ui_rows"):
                beat_item["uiRows"] = list(tp["ui_rows"])

            beats_payload.append(beat_item)

        captions_payload: List[Dict[str, Any]] = []
        for marker in doc.caption_markers:
            cap_obj: Dict[str, Any] = {
                "text": marker.text,
                "startMs": marker.start_ms,
                "endMs": marker.end_ms,
                "timestampMs": (
                    marker.timestamp_ms
                    if marker.timestamp_ms is not None
                    else round((marker.start_ms + marker.end_ms) / 2.0, 1)
                ),
                "confidence": marker.confidence if marker.confidence is not None else 0.99,
            }
            captions_payload.append(cap_obj)

        preset_payload = dict(doc.preset_meta) if doc.preset_meta else {
            "key": doc.aspect_ratio or "9:16",
            "name": doc.aspect_ratio or "9:16",
            "aspect_ratio": doc.aspect_ratio or "9:16",
            "file_slug": (doc.aspect_ratio or "9:16").replace(":", "x"),
            "width": doc.canvas.width,
            "height": doc.canvas.height,
            "fps": doc.fps,
            "safe_zones": doc.canvas.safe_zones.to_dict(),
            "content_box": doc.canvas.content_box(),
        }
        preset_payload["width"] = doc.canvas.width
        preset_payload["height"] = doc.canvas.height
        preset_payload["fps"] = doc.fps

        props: Dict[str, Any] = {
            "topic": doc.topic,
            "preset": preset_payload,
            "palette": dict(doc.palette),
            "nodes": list(doc.diagram_nodes),
            "subtitles": list(doc.diagram_subtitles),
            "beats": beats_payload,
            "captions": captions_payload,
            "audioFileName": audio_rel,
            "manimFileName": manim_rel,
            "totalDurationSec": compiled.total_duration_sec,
            "totalFrames": doc.total_frames,
            "irSchemaVersion": doc.schema_version,
        }
        if doc.theme_ref:
            props["themeRef"] = doc.theme_ref
        if brand_logo_rel:
            props["brandLogoFileName"] = brand_logo_rel

        return props
