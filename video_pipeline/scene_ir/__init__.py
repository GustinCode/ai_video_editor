"""Núcleo do Scene IR (Scene Intermediate Representation) independente de renderizador."""

from .models import (
    AnimationSpec,
    AssetRecord,
    AudioTrackSpec,
    CanvasSpec,
    CaptionMarkerSpec,
    ElementNode,
    KeyframeSpec,
    SafeZonesSpec,
    SceneBlock,
    SceneIRDocument,
    TransformSpec,
    TransitionSpec,
)
from .timing import (
    FrameInterval,
    build_contiguous_scene_intervals,
    frames_to_seconds,
    normalized_rect_to_px,
    normalized_to_px,
    seconds_to_frames,
)
from .validator import validate_scene_ir_dict

__all__ = [
    "AnimationSpec",
    "AssetRecord",
    "AudioTrackSpec",
    "CanvasSpec",
    "CaptionMarkerSpec",
    "ElementNode",
    "FrameInterval",
    "KeyframeSpec",
    "SafeZonesSpec",
    "SceneBlock",
    "SceneIRDocument",
    "TransformSpec",
    "TransitionSpec",
    "build_contiguous_scene_intervals",
    "frames_to_seconds",
    "normalized_rect_to_px",
    "normalized_to_px",
    "seconds_to_frames",
    "validate_scene_ir_dict",
]
