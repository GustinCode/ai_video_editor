"""Política de versionamento e migração para contratos persistidos (Storyboard Plan & Scene IR)."""

from __future__ import annotations

import copy
import re
from typing import Any, Callable, Dict, Tuple

STORYBOARD_SCHEMA_VERSION = "1.0.0"
SCENE_IR_SCHEMA_VERSION = "1.0.0"

_SEMVER_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")

MigrationFn = Callable[[Dict[str, Any]], Dict[str, Any]]


class SchemaVersionError(ValueError):
    """Erro disparado quando a versão de contrato é inválida, incompatível ou sem migração."""


def parse_semver(version: str) -> Tuple[int, int, int]:
    if not isinstance(version, str):
        raise SchemaVersionError(f"Versão de schema inválida (esperado string): {version!r}")
    match = _SEMVER_RE.match(version.strip())
    if not match:
        raise SchemaVersionError(f"Formato semver inválido '{version}'. Esperado MAJOR.MINOR.PATCH.")
    return int(match.group(1)), int(match.group(2)), int(match.group(3))


def check_version_compatibility(
    document_version: str,
    supported_version: str,
    contract_name: str,
) -> None:
    """Verifica compatibilidade SemVer: mesmo MAJOR e MINOR <= suportado."""
    doc_major, doc_minor, _ = parse_semver(document_version)
    sup_major, sup_minor, _ = parse_semver(supported_version)

    if doc_major != sup_major:
        raise SchemaVersionError(
            f"{contract_name}: versão major incompatível '{document_version}' "
            f"(suportado: {supported_version})."
        )
    if doc_minor > sup_minor:
        raise SchemaVersionError(
            f"{contract_name}: versão minor '{document_version}' é mais nova que o runtime '{supported_version}'."
        )


# Tabelas explícitas de migração determinística entre versões persistidas
_STORYBOARD_MIGRATIONS: Dict[str, Tuple[str, MigrationFn]] = {
    "0.9.0": (
        "1.0.0",
        lambda doc: {**doc, "schema_version": "1.0.0"},
    ),
}

_SCENE_IR_MIGRATIONS: Dict[str, Tuple[str, MigrationFn]] = {
    "0.9.0": (
        "1.0.0",
        lambda doc: {**doc, "schema_version": "1.0.0"},
    ),
}


def migrate_contract_payload(
    payload: Dict[str, Any],
    contract_kind: str,
) -> Dict[str, Any]:
    """Migra um payload persistido até a versão canônica suportada ou falha explicitamente."""
    if not isinstance(payload, dict):
        raise SchemaVersionError(f"{contract_kind}: payload deve ser um objeto JSON.")

    target_version = (
        STORYBOARD_SCHEMA_VERSION if contract_kind == "StoryboardPlan" else SCENE_IR_SCHEMA_VERSION
    )
    migrations = (
        _STORYBOARD_MIGRATIONS if contract_kind == "StoryboardPlan" else _SCENE_IR_MIGRATIONS
    )

    working = copy.deepcopy(payload)
    current = working.get("schema_version")
    if not isinstance(current, str):
        raise SchemaVersionError(f"{contract_kind}: campo obrigatório 'schema_version' ausente.")

    visited = set()
    while current in migrations and current != target_version:
        if current in visited:
            raise SchemaVersionError(f"{contract_kind}: ciclo detectado ao migrar '{current}'.")
        visited.add(current)
        next_ver, fn = migrations[current]
        working = fn(working)
        working["schema_version"] = next_ver
        current = next_ver

    check_version_compatibility(str(current), target_version, contract_kind)
    return working
