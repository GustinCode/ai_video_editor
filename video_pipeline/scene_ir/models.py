"""Modelos declarativos do Scene IR v1.0.0."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

from ..versioning import SCENE_IR_SCHEMA_VERSION, migrate_contract_payload


@dataclass
class SafeZonesSpec:
    top: int
    bottom: int
    left: int
    right: int

    def content_box(self, canvas_width: int, canvas_height: int) -> Dict[str, int]:
        return {
            "x": self.left,
            "y": self.top,
            "width": canvas_width - self.left - self.right,
            "height": canvas_height - self.top - self.bottom,
        }

    def to_dict(self) -> Dict[str, int]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SafeZonesSpec":
        return cls(
            top=int(data["top"]),
            bottom=int(data["bottom"]),
            left=int(data["left"]),
            right=int(data["right"]),
        )


@dataclass
class CanvasSpec:
    width: int
    height: int
    background: str
    safe_zones: SafeZonesSpec
    coordinate_unit: str = "px"

    def content_box(self) -> Dict[str, int]:
        return self.safe_zones.content_box(self.width, self.height)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "width": self.width,
            "height": self.height,
            "background": self.background,
            "coordinate_unit": self.coordinate_unit,
            "safe_zones": self.safe_zones.to_dict(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CanvasSpec":
        return cls(
            width=int(data["width"]),
            height=int(data["height"]),
            background=str(data["background"]),
            coordinate_unit=str(data.get("coordinate_unit", "px")),
            safe_zones=SafeZonesSpec.from_dict(data["safe_zones"]),
        )


@dataclass
class AssetRecord:
    asset_id: str
    media_type: str  # image | video | audio | manim_video
    source: str  # user_supplied | pipeline_generated | project_asset
    path: str
    mime_type: str
    usage: str = "include"
    width: Optional[int] = None
    height: Optional[int] = None
    duration_sec: Optional[float] = None
    sha256_prefix: Optional[str] = None
    role: Optional[str] = None
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        raw = asdict(self)
        return {k: v for k, v in raw.items() if v not in (None, [])}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AssetRecord":
        return cls(
            asset_id=str(data["asset_id"]),
            media_type=str(data["media_type"]),
            source=str(data["source"]),
            path=str(data["path"]),
            mime_type=str(data["mime_type"]),
            usage=str(data.get("usage", "include")),
            width=int(data["width"]) if data.get("width") is not None else None,
            height=int(data["height"]) if data.get("height") is not None else None,
            duration_sec=float(data["duration_sec"]) if data.get("duration_sec") is not None else None,
            sha256_prefix=data.get("sha256_prefix"),
            role=data.get("role"),
            tags=list(data.get("tags", [])),
        )


@dataclass
class TransformSpec:
    x: float
    y: float
    width: float
    height: float
    scale_x: float = 1.0
    scale_y: float = 1.0
    rotation_deg: float = 0.0
    opacity: float = 1.0
    anchor: str = "top_left"
    z_index: int = 1

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TransformSpec":
        return cls(
            x=float(data["x"]),
            y=float(data["y"]),
            width=float(data["width"]),
            height=float(data["height"]),
            scale_x=float(data.get("scale_x", 1.0)),
            scale_y=float(data.get("scale_y", 1.0)),
            rotation_deg=float(data.get("rotation_deg", 0.0)),
            opacity=float(data.get("opacity", 1.0)),
            anchor=str(data.get("anchor", "top_left")),
            z_index=int(data.get("z_index", 1)),
        )


@dataclass
class KeyframeSpec:
    frame: int
    value: float

    def to_dict(self) -> Dict[str, Any]:
        return {"frame": self.frame, "value": self.value}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "KeyframeSpec":
        return cls(frame=int(data["frame"]), value=float(data["value"]))


@dataclass
class AnimationSpec:
    animation_id: str
    target_element_id: str
    property: str
    start_frame: int
    end_frame: int
    easing: str
    keyframes: List[KeyframeSpec]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "animation_id": self.animation_id,
            "target_element_id": self.target_element_id,
            "property": self.property,
            "start_frame": self.start_frame,
            "end_frame": self.end_frame,
            "easing": self.easing,
            "keyframes": [k.to_dict() for k in self.keyframes],
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AnimationSpec":
        return cls(
            animation_id=str(data["animation_id"]),
            target_element_id=str(data["target_element_id"]),
            property=str(data["property"]),
            start_frame=int(data["start_frame"]),
            end_frame=int(data["end_frame"]),
            easing=str(data["easing"]),
            keyframes=[KeyframeSpec.from_dict(k) for k in data["keyframes"]],
        )


@dataclass
class TransitionSpec:
    kind: str
    duration_frames: int

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "TransitionSpec":
        return cls(kind=str(data["kind"]), duration_frames=int(data["duration_frames"]))


@dataclass
class SceneSyncMarker:
    marker_id: str
    label: str
    frame: int
    local_frame: int
    action: str
    step_index: Optional[int] = None

    def to_dict(self) -> Dict[str, Any]:
        raw = asdict(self)
        return {k: v for k, v in raw.items() if v is not None}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SceneSyncMarker":
        return cls(
            marker_id=str(data["marker_id"]),
            label=str(data["label"]),
            frame=int(data["frame"]),
            local_frame=int(data["local_frame"]),
            action=str(data["action"]),
            step_index=int(data["step_index"]) if data.get("step_index") is not None else None,
        )


@dataclass
class ElementNode:
    element_id: str
    type: str  # text | shape | image | video | manim_video | group
    start_frame: int
    end_frame: int
    transform: TransformSpec
    props: Dict[str, Any] = field(default_factory=dict)
    style: Dict[str, Any] = field(default_factory=dict)
    asset_ref: Optional[str] = None
    children: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "element_id": self.element_id,
            "type": self.type,
            "start_frame": self.start_frame,
            "end_frame": self.end_frame,
            "transform": self.transform.to_dict(),
            "props": dict(self.props),
        }
        if self.style:
            payload["style"] = dict(self.style)
        if self.asset_ref is not None:
            payload["asset_ref"] = self.asset_ref
        if self.children:
            payload["children"] = list(self.children)
        return payload

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ElementNode":
        return cls(
            element_id=str(data["element_id"]),
            type=str(data["type"]),
            start_frame=int(data["start_frame"]),
            end_frame=int(data["end_frame"]),
            transform=TransformSpec.from_dict(data["transform"]),
            props=dict(data.get("props", {})),
            style=dict(data.get("style", {})),
            asset_ref=data.get("asset_ref"),
            children=list(data.get("children", [])),
        )


@dataclass
class SceneBlock:
    scene_id: str
    order: int
    role: str
    template_id: str
    start_frame: int
    end_frame: int
    headline: str
    highlight_word: str
    narration: str
    entrance_ease: str
    transition_out: TransitionSpec
    elements: List[ElementNode]
    template_version: Optional[str] = None
    selection_rationale: Optional[str] = None
    animations: List[AnimationSpec] = field(default_factory=list)
    template_params: Dict[str, Any] = field(default_factory=dict)
    sync_markers: List[SceneSyncMarker] = field(default_factory=list)
    reference_influences: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "scene_id": self.scene_id,
            "order": self.order,
            "role": self.role,
            "template_id": self.template_id,
            "start_frame": self.start_frame,
            "end_frame": self.end_frame,
            "headline": self.headline,
            "highlight_word": self.highlight_word,
            "narration": self.narration,
            "entrance_ease": self.entrance_ease,
            "transition_out": self.transition_out.to_dict(),
            "elements": [e.to_dict() for e in self.elements],
            "animations": [a.to_dict() for a in self.animations],
        }
        if self.template_version:
            payload["template_version"] = self.template_version
        if self.selection_rationale:
            payload["selection_rationale"] = self.selection_rationale
        if self.template_params:
            payload["template_params"] = dict(self.template_params)
        if self.sync_markers:
            payload["sync_markers"] = [m.to_dict() for m in self.sync_markers]
        if self.reference_influences:
            payload["reference_influences"] = list(self.reference_influences)
        return payload

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SceneBlock":
        return cls(
            scene_id=str(data["scene_id"]),
            order=int(data["order"]),
            role=str(data["role"]),
            template_id=str(data["template_id"]),
            template_version=data.get("template_version"),
            selection_rationale=data.get("selection_rationale"),
            start_frame=int(data["start_frame"]),
            end_frame=int(data["end_frame"]),
            headline=str(data["headline"]),
            highlight_word=str(data["highlight_word"]),
            narration=str(data["narration"]),
            entrance_ease=str(data["entrance_ease"]),
            transition_out=TransitionSpec.from_dict(data["transition_out"]),
            elements=[ElementNode.from_dict(e) for e in data["elements"]],
            animations=[AnimationSpec.from_dict(a) for a in data.get("animations", [])],
            template_params=dict(data.get("template_params", {})),
            sync_markers=[SceneSyncMarker.from_dict(m) for m in data.get("sync_markers", [])],
            reference_influences=list(data.get("reference_influences", [])),
        )


@dataclass
class AudioTrackSpec:
    track_id: str
    role: str
    asset_ref: str
    start_frame: int
    end_frame: int
    volume: float = 1.0
    fade_in_frames: int = 0
    fade_out_frames: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "AudioTrackSpec":
        return cls(
            track_id=str(data["track_id"]),
            role=str(data["role"]),
            asset_ref=str(data["asset_ref"]),
            start_frame=int(data["start_frame"]),
            end_frame=int(data["end_frame"]),
            volume=float(data.get("volume", 1.0)),
            fade_in_frames=int(data.get("fade_in_frames", 0)),
            fade_out_frames=int(data.get("fade_out_frames", 0)),
        )


@dataclass
class CaptionMarkerSpec:
    text: str
    start_ms: float
    end_ms: float
    start_frame: int
    end_frame: int
    timestamp_ms: Optional[float] = None
    confidence: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        raw = asdict(self)
        return {k: v for k, v in raw.items() if v is not None}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CaptionMarkerSpec":
        return cls(
            text=str(data["text"]),
            start_ms=float(data["start_ms"]),
            end_ms=float(data["end_ms"]),
            start_frame=int(data["start_frame"]),
            end_frame=int(data["end_frame"]),
            timestamp_ms=float(data["timestamp_ms"]) if data.get("timestamp_ms") is not None else None,
            confidence=float(data["confidence"]) if data.get("confidence") is not None else None,
        )


@dataclass
class SceneIRDocument:
    ir_id: str
    topic: str
    fps: int
    total_frames: int
    canvas: CanvasSpec
    palette: Dict[str, str]
    assets: List[AssetRecord]
    scenes: List[SceneBlock]
    audio_tracks: List[AudioTrackSpec]
    caption_markers: List[CaptionMarkerSpec]
    aspect_ratio: Optional[str] = None
    theme_ref: Optional[str] = None
    preset_meta: Dict[str, Any] = field(default_factory=dict)
    diagram_nodes: List[str] = field(default_factory=list)
    diagram_subtitles: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    schema_version: str = SCENE_IR_SCHEMA_VERSION

    def to_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "schema_version": self.schema_version,
            "ir_id": self.ir_id,
            "topic": self.topic,
            "fps": self.fps,
            "total_frames": self.total_frames,
            "canvas": self.canvas.to_dict(),
            "palette": dict(self.palette),
            "assets": [a.to_dict() for a in self.assets],
            "scenes": [s.to_dict() for s in self.scenes],
            "audio_tracks": [t.to_dict() for t in self.audio_tracks],
            "caption_markers": [c.to_dict() for c in self.caption_markers],
        }
        if self.aspect_ratio:
            payload["aspect_ratio"] = self.aspect_ratio
        if self.theme_ref:
            payload["theme_ref"] = self.theme_ref
        if self.preset_meta:
            payload["preset_meta"] = dict(self.preset_meta)
        if self.diagram_nodes:
            payload["diagram_nodes"] = list(self.diagram_nodes)
        if self.diagram_subtitles:
            payload["diagram_subtitles"] = list(self.diagram_subtitles)
        if self.metadata:
            payload["metadata"] = dict(self.metadata)
        return payload

    @classmethod
    def from_dict(cls, raw_payload: Dict[str, Any]) -> "SceneIRDocument":
        from .validator import validate_scene_ir_dict

        migrated = migrate_contract_payload(raw_payload, "SceneIRDocument")
        validate_scene_ir_dict(migrated)
        return cls(
            schema_version=str(migrated["schema_version"]),
            ir_id=str(migrated["ir_id"]),
            topic=str(migrated["topic"]),
            fps=int(migrated["fps"]),
            total_frames=int(migrated["total_frames"]),
            canvas=CanvasSpec.from_dict(migrated["canvas"]),
            palette=dict(migrated["palette"]),
            assets=[AssetRecord.from_dict(a) for a in migrated["assets"]],
            scenes=[SceneBlock.from_dict(s) for s in migrated["scenes"]],
            audio_tracks=[AudioTrackSpec.from_dict(t) for t in migrated["audio_tracks"]],
            caption_markers=[CaptionMarkerSpec.from_dict(c) for c in migrated["caption_markers"]],
            aspect_ratio=migrated.get("aspect_ratio"),
            theme_ref=migrated.get("theme_ref"),
            preset_meta=dict(migrated.get("preset_meta", {})),
            diagram_nodes=list(migrated.get("diagram_nodes", [])),
            diagram_subtitles=list(migrated.get("diagram_subtitles", [])),
            metadata=dict(migrated.get("metadata", {})),
        )
