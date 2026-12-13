"""Validador determinístico JSON Schema (Draft 2020-12 subset) sem dependências externas.

Garante que `schemas/storyboard.schema.json` e `schemas/scene-ir.schema.json` sejam a
fonte única de verdade em tempo de execução e nos testes automatizados.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCHEMAS_DIR = PROJECT_ROOT / "schemas"


class ContractValidationError(ValueError):
    """Erro estruturado de validação de contrato reportando caminho exato e motivo."""

    def __init__(self, errors: List[str]) -> None:
        self.errors = errors
        joined = "; ".join(errors)
        super().__init__(f"Falha de validação de contrato ({len(errors)} erro(s)): {joined}")


@lru_cache(maxsize=8)
def load_schema(schema_filename: str) -> Dict[str, Any]:
    path = SCHEMAS_DIR / schema_filename
    return json.loads(path.read_text(encoding="utf-8"))


def _resolve_ref(ref: str, root_schema: Dict[str, Any]) -> Dict[str, Any]:
    if not ref.startswith("#/"):
        raise ValueError(f"Referência JSON Schema externa não suportada: {ref}")
    node: Any = root_schema
    for part in ref[2:].split("/"):
        node = node[part]
    if not isinstance(node, dict):
        raise ValueError(f"Referência JSON Schema inválida: {ref}")
    return node


def _check_type(value: Any, expected_type: str) -> bool:
    if expected_type == "object":
        return isinstance(value, dict)
    if expected_type == "array":
        return isinstance(value, list)
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "boolean":
        return isinstance(value, bool)
    if expected_type == "integer":
        return isinstance(value, int) and not isinstance(value, bool)
    if expected_type == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    if expected_type == "null":
        return value is None
    return True


def _validate_node(
    value: Any,
    schema: Dict[str, Any],
    root_schema: Dict[str, Any],
    path: str,
    errors: List[str],
) -> None:
    if "$ref" in schema:
        target = _resolve_ref(schema["$ref"], root_schema)
        _validate_node(value, target, root_schema, path, errors)
        return

    expected_type = schema.get("type")
    if isinstance(expected_type, str):
        if not _check_type(value, expected_type):
            errors.append(f"{path}: tipo inválido (esperado {expected_type}, recebido {type(value).__name__})")
            return
    elif isinstance(expected_type, list):
        if not any(_check_type(value, t) for t in expected_type):
            errors.append(f"{path}: tipo inválido (esperado um de {expected_type})")
            return

    if "enum" in schema and value not in schema["enum"]:
        errors.append(f"{path}: valor '{value}' fora do enum permitido {schema['enum']}")
        return

    if isinstance(value, str):
        if "minLength" in schema and len(value) < int(schema["minLength"]):
            errors.append(f"{path}: texto curto demais (mínimo {schema['minLength']} caractere(s))")
        if "maxLength" in schema and len(value) > int(schema["maxLength"]):
            errors.append(f"{path}: texto longo demais (máximo {schema['maxLength']} caracteres)")
        if "pattern" in schema and not re.match(schema["pattern"], value):
            errors.append(f"{path}: valor '{value}' não atende ao padrão '{schema['pattern']}'")

    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{path}: valor {value} abaixo do mínimo {schema['minimum']}")
        if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
            errors.append(f"{path}: valor {value} deve ser maior que {schema['exclusiveMinimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{path}: valor {value} acima do máximo {schema['maximum']}")

    if isinstance(value, list):
        if "minItems" in schema and len(value) < int(schema["minItems"]):
            errors.append(f"{path}: lista exige no mínimo {schema['minItems']} item(ns)")
        if "maxItems" in schema and len(value) > int(schema["maxItems"]):
            errors.append(f"{path}: lista excede o máximo de {schema['maxItems']} item(ns)")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for idx, item in enumerate(value):
                _validate_node(item, item_schema, root_schema, f"{path}[{idx}]", errors)

    if isinstance(value, dict):
        required = schema.get("required", [])
        for req_key in required:
            if req_key not in value:
                errors.append(f"{path}.{req_key}: campo obrigatório ausente")

        props = schema.get("properties", {})
        additional = schema.get("additionalProperties", True)
        if additional is False:
            unknown = sorted(set(value.keys()) - set(props.keys()))
            for unk in unknown:
                errors.append(f"{path}.{unk}: propriedade não permitida pelo schema")

        for k, v in value.items():
            if k in props:
                _validate_node(v, props[k], root_schema, f"{path}.{k}", errors)


def validate_against_schema(payload: Any, schema_filename: str) -> List[str]:
    schema = load_schema(schema_filename)
    errors: List[str] = []
    _validate_node(payload, schema, schema, "$", errors)
    return errors


def assert_valid_schema(payload: Any, schema_filename: str) -> None:
    errors = validate_against_schema(payload, schema_filename)
    if errors:
        raise ContractValidationError(errors)
