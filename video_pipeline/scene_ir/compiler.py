"""Scene IR Compiler: validação, normalização e checagem de capacidades antes do adaptador."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict

from .capabilities import REMOTION_CAPABILITIES, RendererCapabilityManifest
from .models import AssetRecord, SceneIRDocument
from .timing import frames_to_seconds
from .validator import validate_scene_ir_dict


@dataclass(frozen=True)
class CompiledSceneIR:
    document: SceneIRDocument
    renderer_id: str
    asset_index: Dict[str, AssetRecord]
    total_duration_sec: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "renderer_id": self.renderer_id,
            "total_duration_sec": self.total_duration_sec,
            "scene_ir": self.document.to_dict(),
        }


def compile_scene_ir(
    document: SceneIRDocument | Dict[str, Any],
    capabilities: RendererCapabilityManifest = REMOTION_CAPABILITIES,
    verify_files_exist: bool = True,
) -> CompiledSceneIR:
    """Valida integridade do Scene IR, existência dos assets e suporte do renderizador alvo."""
    raw_dict = document.to_dict() if isinstance(document, SceneIRDocument) else dict(document)

    # 1. Validação de schema + invariantes semânticas + existência física dos arquivos
    validate_scene_ir_dict(raw_dict, verify_files_exist=verify_files_exist)

    # 2. Verificação estrita das capacidades declaradas pelo renderizador
    capabilities.assert_supported(raw_dict)

    parsed_doc = document if isinstance(document, SceneIRDocument) else SceneIRDocument.from_dict(raw_dict)
    asset_index = {asset.asset_id: asset for asset in parsed_doc.assets}

    # Mantém a duração exata do master de áudio quando registrada em metadata (paridade com legado),
    # ou deriva diretamente de total_frames / fps.
    audio_dur = parsed_doc.metadata.get("audio_total_duration_sec")
    total_dur_sec = (
        round(float(audio_dur), 3)
        if isinstance(audio_dur, (int, float)) and audio_dur > 0
        else round(frames_to_seconds(parsed_doc.total_frames, parsed_doc.fps), 3)
    )

    return CompiledSceneIR(
        document=parsed_doc,
        renderer_id=capabilities.renderer_id,
        asset_index=asset_index,
        total_duration_sec=total_dur_sec,
    )
