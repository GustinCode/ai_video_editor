"""Modelos tipados e serialização do Storyboard Plan (camada semântica de planejamento criativo)."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional

from .json_schema_validator import ContractValidationError, validate_against_schema
from .versioning import STORYBOARD_SCHEMA_VERSION, migrate_contract_payload


@dataclass
class OnScreenText:
    headline: str
    highlight_word: str
    kicker: Optional[str] = None
    secondary: Optional[str] = None
    bullets: List[str] = field(default_factory=list)
    left_label: Optional[str] = None
    left_points: List[str] = field(default_factory=list)
    right_label: Optional[str] = None
    right_points: List[str] = field(default_factory=list)
    cta_button: Optional[str] = None
    pills: List[str] = field(default_factory=list)
    metric_items: List[Dict[str, Any]] = field(default_factory=list)
    ui_title: Optional[str] = None
    ui_rows: List[Dict[str, Any]] = field(default_factory=list)
    sync_phrases: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        raw = asdict(self)
        return {k: v for k, v in raw.items() if v not in (None, [])}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "OnScreenText":
        return cls(
            headline=str(data["headline"]),
            highlight_word=str(data["highlight_word"]),
            kicker=data.get("kicker"),
            secondary=data.get("secondary"),
            bullets=list(data.get("bullets", [])),
            left_label=data.get("left_label"),
            left_points=list(data.get("left_points", [])),
            right_label=data.get("right_label"),
            right_points=list(data.get("right_points", [])),
            cta_button=data.get("cta_button"),
            pills=list(data.get("pills", [])),
            metric_items=list(data.get("metric_items", [])),
            ui_title=data.get("ui_title"),
            ui_rows=list(data.get("ui_rows", [])),
            sync_phrases=list(data.get("sync_phrases", [])),
        )


@dataclass
class ReferenceInfluence:
    ref_id: str
    usage: str
    influence_type: str
    note: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        raw = asdict(self)
        return {k: v for k, v in raw.items() if v is not None}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ReferenceInfluence":
        return cls(
            ref_id=str(data["ref_id"]),
            usage=str(data["usage"]),
            influence_type=str(data["influence_type"]),
            note=data.get("note"),
        )


@dataclass
class UnresolvedAssetRequest:
    request_id: str
    scene_id: str
    kind: str
    description: str
    optional: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UnresolvedAssetRequest":
        return cls(
            request_id=str(data["request_id"]),
            scene_id=str(data["scene_id"]),
            kind=str(data["kind"]),
            description=str(data["description"]),
            optional=bool(data.get("optional", True)),
        )


@dataclass
class StoryboardScene:
    id: str
    order: int
    purpose: str
    template_id: str
    visual_intent: str
    narration: str
    on_screen_text: OnScreenText
    transition_out: str
    entrance_ease: str
    estimated_duration_sec: float
    template_version: Optional[str] = None
    selection_rationale: Optional[str] = None
    selection_score: Optional[float] = None
    included_asset_refs: List[str] = field(default_factory=list)
    reference_influences: List[ReferenceInfluence] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "id": self.id,
            "order": self.order,
            "purpose": self.purpose,
            "template_id": self.template_id,
            "visual_intent": self.visual_intent,
            "narration": self.narration,
            "on_screen_text": self.on_screen_text.to_dict(),
            "transition_out": self.transition_out,
            "entrance_ease": self.entrance_ease,
            "estimated_duration_sec": round(float(self.estimated_duration_sec), 2),
        }
        if self.template_version:
            payload["template_version"] = self.template_version
        if self.selection_rationale:
            payload["selection_rationale"] = self.selection_rationale
        if self.selection_score is not None:
            payload["selection_score"] = round(float(self.selection_score), 2)
        if self.included_asset_refs:
            payload["included_asset_refs"] = list(self.included_asset_refs)
        if self.reference_influences:
            payload["reference_influences"] = [r.to_dict() for r in self.reference_influences]
        return payload

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "StoryboardScene":
        return cls(
            id=str(data["id"]),
            order=int(data["order"]),
            purpose=str(data["purpose"]),
            template_id=str(data["template_id"]),
            template_version=data.get("template_version"),
            selection_rationale=data.get("selection_rationale"),
            selection_score=float(data["selection_score"]) if data.get("selection_score") is not None else None,
            visual_intent=str(data["visual_intent"]),
            narration=str(data["narration"]),
            on_screen_text=OnScreenText.from_dict(data["on_screen_text"]),
            transition_out=str(data["transition_out"]),
            entrance_ease=str(data["entrance_ease"]),
            estimated_duration_sec=float(data["estimated_duration_sec"]),
            included_asset_refs=list(data.get("included_asset_refs", [])),
            reference_influences=[
                ReferenceInfluence.from_dict(item) for item in data.get("reference_influences", [])
            ],
        )


@dataclass
class CreativeDirection:
    palette: Dict[str, str]
    visual_language: str
    motion_style: str
    editing_pace: str
    font_display: str
    font_body: str
    font_mono: str
    theme_ref: Optional[str] = None
    brand_logo_ref: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        raw = asdict(self)
        return {k: v for k, v in raw.items() if v is not None}

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CreativeDirection":
        return cls(
            palette=dict(data["palette"]),
            visual_language=str(data["visual_language"]),
            motion_style=str(data["motion_style"]),
            editing_pace=str(data["editing_pace"]),
            font_display=str(data["font_display"]),
            font_body=str(data["font_body"]),
            font_mono=str(data["font_mono"]),
            theme_ref=data.get("theme_ref"),
            brand_logo_ref=data.get("brand_logo_ref"),
        )


@dataclass
class StoryboardPlan:
    topic: str
    slug: str
    script_template: str
    target_platform: str
    aspect_ratio: str
    fps: int
    target_duration_sec: float
    objective: str
    audience: str
    tone: str
    cta: str
    creative_direction: CreativeDirection
    scenes: List[StoryboardScene]
    theme_ref: Optional[str] = None
    key_points: List[str] = field(default_factory=list)
    factual_constraints: List[str] = field(default_factory=list)
    omitted_missing_evidence: List[str] = field(default_factory=list)
    manim_spec: Optional[Dict[str, Any]] = None
    reference_summary: List[Dict[str, Any]] = field(default_factory=list)
    unresolved_asset_requests: List[UnresolvedAssetRequest] = field(default_factory=list)
    schema_version: str = STORYBOARD_SCHEMA_VERSION

    def to_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "schema_version": self.schema_version,
            "topic": self.topic,
            "slug": self.slug,
            "script_template": self.script_template,
            "target_platform": self.target_platform,
            "aspect_ratio": self.aspect_ratio,
            "fps": self.fps,
            "target_duration_sec": round(float(self.target_duration_sec), 2),
            "objective": self.objective,
            "audience": self.audience,
            "tone": self.tone,
            "cta": self.cta,
            "creative_direction": self.creative_direction.to_dict(),
            "scenes": [s.to_dict() for s in self.scenes],
        }
        if self.theme_ref:
            payload["theme_ref"] = self.theme_ref
        if self.key_points:
            payload["key_points"] = list(self.key_points)
        if self.factual_constraints:
            payload["factual_constraints"] = list(self.factual_constraints)
        if self.omitted_missing_evidence:
            payload["omitted_missing_evidence"] = list(self.omitted_missing_evidence)
        if self.manim_spec:
            payload["manim_spec"] = dict(self.manim_spec)
        if self.reference_summary:
            payload["reference_summary"] = list(self.reference_summary)
        if self.unresolved_asset_requests:
            payload["unresolved_asset_requests"] = [u.to_dict() for u in self.unresolved_asset_requests]
        return payload

    @classmethod
    def from_dict(cls, raw_payload: Dict[str, Any]) -> "StoryboardPlan":
        migrated = migrate_contract_payload(raw_payload, "StoryboardPlan")
        validate_storyboard_plan_dict(migrated)
        return cls(
            schema_version=str(migrated["schema_version"]),
            topic=str(migrated["topic"]),
            slug=str(migrated["slug"]),
            script_template=str(migrated["script_template"]),
            target_platform=str(migrated["target_platform"]),
            aspect_ratio=str(migrated["aspect_ratio"]),
            fps=int(migrated["fps"]),
            target_duration_sec=float(migrated["target_duration_sec"]),
            objective=str(migrated["objective"]),
            audience=str(migrated["audience"]),
            tone=str(migrated["tone"]),
            theme_ref=migrated.get("theme_ref"),
            cta=str(migrated["cta"]),
            creative_direction=CreativeDirection.from_dict(migrated["creative_direction"]),
            scenes=[StoryboardScene.from_dict(item) for item in migrated["scenes"]],
            key_points=list(migrated.get("key_points", [])),
            factual_constraints=list(migrated.get("factual_constraints", [])),
            omitted_missing_evidence=list(migrated.get("omitted_missing_evidence", [])),
            manim_spec=migrated.get("manim_spec"),
            reference_summary=list(migrated.get("reference_summary", [])),
            unresolved_asset_requests=[
                UnresolvedAssetRequest.from_dict(u)
                for u in migrated.get("unresolved_asset_requests", [])
            ],
        )


def validate_storyboard_plan_dict(payload: Dict[str, Any]) -> None:
    """Valida o JSON do StoryboardPlan contra o JSON Schema e invariantes semânticas."""
    migrated = migrate_contract_payload(payload, "StoryboardPlan")
    errors = validate_against_schema(migrated, "storyboard.schema.json")

    scenes = migrated.get("scenes", [])
    if isinstance(scenes, list):
        seen_ids = set()
        seen_orders = set()
        ref_lookup = {
            r.get("ref_id"): r
            for r in migrated.get("reference_summary", [])
            if isinstance(r, dict) and r.get("ref_id")
        }

        for idx, scene in enumerate(scenes):
            if not isinstance(scene, dict):
                continue
            sid = scene.get("id")
            if sid in seen_ids:
                errors.append(f"$.scenes[{idx}].id: ID de cena duplicado '{sid}'")
            seen_ids.add(sid)

            order = scene.get("order")
            if order in seen_orders:
                errors.append(f"$.scenes[{idx}].order: ordem de cena duplicada '{order}'")
            seen_orders.add(order)

            for asset_ref in scene.get("included_asset_refs", []):
                ref_info = ref_lookup.get(asset_ref)
                if ref_info and ref_info.get("usage") != "include":
                    errors.append(
                        f"$.scenes[{idx}].included_asset_refs: referência '{asset_ref}' é "
                        f"somente inspiração ('{ref_info.get('usage')}') e não pode ser incluída como mídia"
                    )

        if scenes:
            first_purpose = scenes[0].get("purpose")
            last_purpose = scenes[-1].get("purpose")
            if first_purpose != "hook":
                errors.append(f"$.scenes[0].purpose: primeira cena deve ser 'hook' (recebido '{first_purpose}')")
            if last_purpose != "payoff":
                errors.append(f"$.scenes[-1].purpose: última cena deve ser 'payoff' (recebido '{last_purpose}')")

    if errors:
        raise ContractValidationError(errors)
