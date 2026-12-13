"""Gerador e verificador de contratos TypeScript a partir dos JSON Schemas oficiais.

Fonte única de verdade:
- `schemas/storyboard.schema.json`
- `schemas/scene-ir.schema.json`
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from .json_schema_validator import load_schema
from .versioning import SCENE_IR_SCHEMA_VERSION, STORYBOARD_SCHEMA_VERSION

PROJECT_ROOT = Path(__file__).resolve().parent.parent
GENERATED_TS_PATH = PROJECT_ROOT / "video-engine" / "src" / "generated_contracts.ts"


def _ts_union(values: List[Any]) -> str:
    parts = [f"'{v}'" if isinstance(v, str) else str(v) for v in values]
    return " | ".join(parts)


def generate_typescript_contracts() -> str:
    """Gera definições TypeScript estritas diretamente dos enums e constantes dos JSON Schemas."""
    sb = load_schema("storyboard.schema.json")
    ir = load_schema("scene-ir.schema.json")

    script_templates = sb["properties"]["script_template"]["enum"]
    platforms = sb["properties"]["target_platform"]["enum"]
    aspect_ratios = sb["properties"]["aspect_ratio"]["enum"]
    theme_refs = sb["properties"]["theme_ref"]["enum"]
    scene_templates = ir["$defs"]["SceneBlock"]["properties"]["template_id"]["enum"]
    transitions = ir["$defs"]["TransitionSpec"]["properties"]["kind"]["enum"]
    easings = ir["$defs"]["SceneBlock"]["properties"]["entrance_ease"]["enum"]
    element_types = ir["$defs"]["ElementNode"]["properties"]["type"]["enum"]
    asset_media_types = ir["$defs"]["AssetRecord"]["properties"]["media_type"]["enum"]
    sync_actions = ir["$defs"]["SceneSyncMarker"]["properties"]["action"]["enum"]

    lines = [
        "// AUTO-GENERATED FROM schemas/storyboard.schema.json & schemas/scene-ir.schema.json",
        "// DO NOT EDIT BY HAND — run `python -m video_pipeline.schema_sync` to regenerate.",
        "",
        f"export const STORYBOARD_SCHEMA_VERSION = '{STORYBOARD_SCHEMA_VERSION}' as const;",
        f"export const SCENE_IR_SCHEMA_VERSION = '{SCENE_IR_SCHEMA_VERSION}' as const;",
        "",
        f"export type ScriptTemplateId = {_ts_union(script_templates)};",
        f"export type TargetPlatformId = {_ts_union(platforms)};",
        f"export type AspectRatioId = {_ts_union(aspect_ratios)};",
        f"export type ThemeRefId = {_ts_union(theme_refs)};",
        f"export type VisualTemplateId = {_ts_union(scene_templates)};",
        f"export type TransitionKind = {_ts_union(transitions)};",
        f"export type EntranceEaseId = {_ts_union(easings)};",
        f"export type SceneIRElementType = {_ts_union(element_types)};",
        f"export type SceneIRAssetMediaType = {_ts_union(asset_media_types)};",
        f"export type SceneSyncActionId = {_ts_union(sync_actions)};",
        "",
    ]
    return "\n".join(lines)


def write_typescript_contracts(target_path: Path = GENERATED_TS_PATH) -> Path:
    content = generate_typescript_contracts()
    target_path.write_text(content, encoding="utf-8")
    return target_path


def verify_contracts_in_sync(target_path: Path = GENERATED_TS_PATH) -> Dict[str, Any]:
    expected_ts = generate_typescript_contracts()
    actual_ts = target_path.read_text(encoding="utf-8") if target_path.exists() else ""
    return {
        "in_sync": expected_ts == actual_ts,
        "target_path": str(target_path),
    }


if __name__ == "__main__":
    out = write_typescript_contracts()
    print(f"Generated {out}")
