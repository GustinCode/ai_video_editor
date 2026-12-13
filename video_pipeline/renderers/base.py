"""Contrato abstrato de adaptador de renderização para Scene IR."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict

from ..scene_ir.capabilities import RendererCapabilityManifest
from ..scene_ir.compiler import CompiledSceneIR
from ..scene_ir.models import SceneIRDocument


class RenderAdapter(ABC):
    """Interface padrão para qualquer motor de renderização conectado ao Scene IR."""

    @property
    @abstractmethod
    def capabilities(self) -> RendererCapabilityManifest:
        raise NotImplementedError

    @abstractmethod
    def compile(self, document: SceneIRDocument, verify_files_exist: bool = True) -> CompiledSceneIR:
        raise NotImplementedError

    @abstractmethod
    def build_render_payload(self, compiled: CompiledSceneIR, run_id: str) -> Dict[str, Any]:
        raise NotImplementedError
