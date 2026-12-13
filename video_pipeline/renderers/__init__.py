"""Adaptadores de renderização a partir de `CompiledSceneIR`."""

from .base import RenderAdapter
from .remotion_adapter import RemotionAdapter

__all__ = ["RenderAdapter", "RemotionAdapter"]
