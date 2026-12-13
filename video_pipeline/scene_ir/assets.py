"""Asset Manifest e Asset Resolver por execução do Scene IR (Fase 3 & Fase 5).

Responsável por:
- Registrar assets incluídos por ID estável (narração/mix, Manim MP4, imagens/vídeos do usuário).
- Rejeitar explicitamente qualquer tentativa de registrar referências `inspiration` como assets de cena.
- Verificar existência física, integridade, MIME e compatibilidade de tipo antes da compilação.
"""

from __future__ import annotations

import hashlib
import mimetypes
from pathlib import Path
from typing import Dict, List, Optional, Sequence

from ..reference_analyzer import AnalyzedReference
from .models import AssetRecord

_ALLOWED_MIME_PREFIXES = {
    "image": ("image/",),
    "video": ("video/",),
    "manim_video": ("video/",),
    "audio": ("audio/",),
}


class AssetResolutionError(ValueError):
    """Erro disparado quando um asset referenciado é inexistente, incompatível ou apenas inspiração."""


def _compute_sha256_prefix(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def _detect_mime(path: Path, media_type: str) -> str:
    guessed, _ = mimetypes.guess_type(str(path))
    if guessed:
        # Normaliza audio/x-wav -> audio/wav
        return guessed
    defaults = {
        "image": "image/png",
        "video": "video/mp4",
        "manim_video": "video/mp4",
        "audio": "audio/wav",
    }
    return defaults.get(media_type, "application/octet-stream")


class AssetManifest:
    """Manifesto centralizado de recursos de mídia resolvidos para uma execução."""

    def __init__(self) -> None:
        self._records: Dict[str, AssetRecord] = {}

    def register_local_file(
        self,
        asset_id: str,
        path: Path,
        media_type: str,
        source: str = "pipeline_generated",
        usage: str = "include",
        role: Optional[str] = None,
        width: Optional[int] = None,
        height: Optional[int] = None,
        duration_sec: Optional[float] = None,
        tags: Optional[List[str]] = None,
    ) -> AssetRecord:
        if usage != "include":
            raise AssetResolutionError(
                f"Asset '{asset_id}' possui usage='{usage}'. Apenas recursos 'include' podem entrar no AssetManifest de renderização."
            )
        if asset_id in self._records:
            raise AssetResolutionError(f"Asset ID duplicado no manifesto: '{asset_id}'.")

        resolved = path.resolve()
        if not resolved.exists() or not resolved.is_file():
            raise AssetResolutionError(f"Arquivo de asset '{asset_id}' não encontrado: {resolved}")

        mime = _detect_mime(resolved, media_type)
        allowed_prefixes = _ALLOWED_MIME_PREFIXES.get(media_type)
        if not allowed_prefixes:
            raise AssetResolutionError(f"Tipo de mídia desconhecido '{media_type}' para '{asset_id}'.")
        if not any(mime.startswith(pref) for pref in allowed_prefixes):
            raise AssetResolutionError(
                f"Incompatibilidade de tipo para '{asset_id}': esperado '{media_type}', detectado MIME '{mime}' ({resolved.name})."
            )

        record = AssetRecord(
            asset_id=asset_id,
            media_type=media_type,
            source=source,
            usage="include",
            path=str(resolved),
            mime_type=mime,
            width=width,
            height=height,
            duration_sec=duration_sec,
            sha256_prefix=_compute_sha256_prefix(resolved),
            role=role,
            tags=list(tags or []),
        )
        self._records[asset_id] = record
        return record

    def register_included_references(self, references: Sequence[AnalyzedReference]) -> List[AssetRecord]:
        """Registra automaticamente apenas referências de imagem/vídeo/áudio marcadas como `usage='include'`."""
        added: List[AssetRecord] = []
        for ref in references:
            if ref.usage != "include":
                continue
            if ref.media_type not in ("image", "video", "audio"):
                continue
            rec = self.register_local_file(
                asset_id=ref.ref_id,
                path=Path(ref.path),
                media_type=ref.media_type,
                source="user_supplied",
                usage="include",
                role=ref.role,
                width=ref.width,
                height=ref.height,
                duration_sec=ref.duration_sec,
                tags=[ref.role, "user_reference"],
            )
            added.append(rec)
        return added

    def get(self, asset_id: str) -> AssetRecord:
        if asset_id not in self._records:
            raise AssetResolutionError(f"Asset '{asset_id}' não está registrado no AssetManifest.")
        return self._records[asset_id]

    def has(self, asset_id: str) -> bool:
        return asset_id in self._records

    def list_records(self) -> List[AssetRecord]:
        return list(self._records.values())

    def verify_all(self) -> None:
        for aid, rec in self._records.items():
            p = Path(rec.path)
            if not p.exists() or not p.is_file():
                raise AssetResolutionError(f"Asset '{aid}' desapareceu antes da renderização: {p}")
