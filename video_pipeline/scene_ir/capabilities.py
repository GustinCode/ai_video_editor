"""Manifesto declarativo de capacidades do renderizador (Remotion Adapter)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, FrozenSet, List


class UnsupportedCapabilityError(ValueError):
    """Erro acionável disparado antes da renderização quando o Scene IR pede algo não suportado."""

    def __init__(self, renderer: str, violations: List[str]) -> None:
        self.renderer = renderer
        self.violations = violations
        joined = "; ".join(violations)
        super().__init__(f"Recursos não suportados pelo adaptador '{renderer}': {joined}")


@dataclass(frozen=True)
class RendererCapabilityManifest:
    renderer_id: str
    supported_element_types: FrozenSet[str]
    supported_templates: FrozenSet[str]
    supported_transitions: FrozenSet[str]
    supported_easings: FrozenSet[str]
    supported_animatable_properties: FrozenSet[str]
    supports_audio_tracks: bool = True
    supports_word_captions: bool = True
    supports_sync_markers: bool = True
    supports_3d: bool = False
    notes: Dict[str, str] = field(default_factory=dict)

    def check_scene_ir(self, scene_ir_dict: Dict[str, Any]) -> List[str]:
        violations: List[str] = []

        for s_idx, scene in enumerate(scene_ir_dict.get("scenes", [])):
            tpl = scene.get("template_id")
            if tpl not in self.supported_templates:
                violations.append(
                    f"$.scenes[{s_idx}].template_id: template '{tpl}' não suportado por '{self.renderer_id}' "
                    f"(suportados: {sorted(self.supported_templates)})"
                )

            ease = scene.get("entrance_ease")
            if ease not in self.supported_easings:
                violations.append(
                    f"$.scenes[{s_idx}].entrance_ease: easing '{ease}' não suportado por '{self.renderer_id}'"
                )

            tr = scene.get("transition_out", {}).get("kind")
            if tr not in self.supported_transitions:
                violations.append(
                    f"$.scenes[{s_idx}].transition_out.kind: transição '{tr}' não suportada por '{self.renderer_id}'"
                )

            for e_idx, elem in enumerate(scene.get("elements", [])):
                etype = elem.get("type")
                if etype not in self.supported_element_types:
                    violations.append(
                        f"$.scenes[{s_idx}].elements[{e_idx}].type: elemento '{etype}' não suportado por '{self.renderer_id}'"
                    )
                if elem.get("props", {}).get("requires_3d") and not self.supports_3d:
                    violations.append(
                        f"$.scenes[{s_idx}].elements[{e_idx}]: renderização 3D não é suportada por '{self.renderer_id}'"
                    )

            for a_idx, anim in enumerate(scene.get("animations", [])):
                prop = anim.get("property")
                if prop not in self.supported_animatable_properties:
                    violations.append(
                        f"$.scenes[{s_idx}].animations[{a_idx}].property: propriedade '{prop}' não animável em '{self.renderer_id}'"
                    )
                a_ease = anim.get("easing")
                if a_ease not in self.supported_easings:
                    violations.append(
                        f"$.scenes[{s_idx}].animations[{a_idx}].easing: easing '{a_ease}' não suportado em '{self.renderer_id}'"
                    )

        return violations

    def assert_supported(self, scene_ir_dict: Dict[str, Any]) -> None:
        violations = self.check_scene_ir(scene_ir_dict)
        if violations:
            raise UnsupportedCapabilityError(self.renderer_id, violations)


REMOTION_CAPABILITIES = RendererCapabilityManifest(
    renderer_id="remotion_viral_composition",
    supported_element_types=frozenset({"text", "shape", "image", "video", "manim_video", "group"}),
    supported_templates=frozenset(
        {
            "hero_kinetic",
            "kinetic_typography",
            "split_cards",
            "process_timeline",
            "manim_diagram",
            "metrics_grid",
            "ui_animation",
            "comparison_split",
            "checklist_steps",
            "media_showcase",
            "payoff_cta",
        }
    ),
    supported_transitions=frozenset({"dip_cut", "morph", "blur_swap", "colour_flood"}),
    supported_easings=frozenset({"expo.out", "power4.out", "cubic.in_out", "linear", "spring"}),
    supported_animatable_properties=frozenset(
        {
            "transform.opacity",
            "transform.scale",
            "transform.x",
            "transform.y",
            "filter.blur_px",
        }
    ),
    supports_audio_tracks=True,
    supports_word_captions=True,
    supports_sync_markers=True,
    supports_3d=False,
    notes={
        "manim_diagram": "Consome arquivo MP4 gerado previamente pelo estágio Manim registrado no AssetManifest.",
        "media_showcase": "Renderiza imagens/vídeos locais resolvidos no AssetManifest via ImageWithParallax/VideoCrop.",
        "ui_animation": "Renderiza DashboardPanel estruturado exclusivamente a partir de ui_rows fornecidos.",
    },
)
