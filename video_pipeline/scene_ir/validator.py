"""Validação estrutural e semântica do Scene IR v1.0.0 antes da compilação e renderização."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from ..json_schema_validator import ContractValidationError, validate_against_schema
from ..versioning import migrate_contract_payload
from .timing import FrameInterval, find_overlapping_intervals

_EXPECTED_ASSET_TYPE_BY_ELEMENT: Dict[str, str] = {
    "image": "image",
    "video": "video",
    "manim_video": "manim_video",
}


def validate_scene_ir_dict(
    payload: Dict[str, Any],
    verify_files_exist: bool = False,
) -> None:
    """Valida JSON Schema, IDs únicos, referências de assets, intervalos de frames e limites do canvas."""
    migrated = migrate_contract_payload(payload, "SceneIRDocument")
    errors: List[str] = validate_against_schema(migrated, "scene-ir.schema.json")
    if errors:
        raise ContractValidationError(errors)

    total_frames = int(migrated["total_frames"])
    canvas = migrated["canvas"]
    canvas_w = int(canvas["width"])
    canvas_h = int(canvas["height"])
    sz = canvas["safe_zones"]
    if sz["left"] + sz["right"] >= canvas_w or sz["top"] + sz["bottom"] >= canvas_h:
        errors.append("$.canvas.safe_zones: margens excedem as dimensões totais do canvas")

    # 1. Valida Assets únicos e paths (se solicitado)
    asset_map: Dict[str, Dict[str, Any]] = {}
    for idx, asset in enumerate(migrated.get("assets", [])):
        aid = asset["asset_id"]
        if aid in asset_map:
            errors.append(f"$.assets[{idx}].asset_id: ID de asset duplicado '{aid}'")
        asset_map[aid] = asset
        if verify_files_exist:
            p = Path(asset["path"])
            if not p.exists() or not p.is_file():
                errors.append(f"$.assets[{idx}].path: arquivo de asset não encontrado '{p}'")

    # 2. Valida Cenas, Intervalos `[start_frame, end_frame)`, Elementos e Animações
    seen_scene_ids = set()
    seen_element_ids = set()
    scene_intervals: List[FrameInterval] = []

    for s_idx, scene in enumerate(migrated.get("scenes", [])):
        sid = scene["scene_id"]
        if sid in seen_scene_ids:
            errors.append(f"$.scenes[{s_idx}].scene_id: ID de cena duplicado '{sid}'")
        seen_scene_ids.add(sid)

        s_start = int(scene["start_frame"])
        s_end = int(scene["end_frame"])
        if s_end <= s_start:
            errors.append(
                f"$.scenes[{s_idx}]: intervalo inválido [{s_start}, {s_end}) — end_frame deve ser > start_frame"
            )
            continue
        if s_end > total_frames:
            errors.append(
                f"$.scenes[{s_idx}]: end_frame ({s_end}) excede total_frames ({total_frames})"
            )

        s_interval = FrameInterval(s_start, s_end)
        scene_intervals.append(s_interval)

        local_elements: Dict[str, Dict[str, Any]] = {}
        for e_idx, elem in enumerate(scene.get("elements", [])):
            eid = elem["element_id"]
            if eid in seen_element_ids:
                errors.append(f"$.scenes[{s_idx}].elements[{e_idx}].element_id: ID duplicado '{eid}'")
            seen_element_ids.add(eid)
            local_elements[eid] = elem

            e_start = int(elem["start_frame"])
            e_end = int(elem["end_frame"])
            if e_end <= e_start:
                errors.append(
                    f"$.scenes[{s_idx}].elements[{e_idx}]: intervalo inválido [{e_start}, {e_end})"
                )
            elif e_start < s_start or e_end > s_end:
                errors.append(
                    f"$.scenes[{s_idx}].elements[{e_idx}]: intervalo [{e_start}, {e_end}) "
                    f"extrapola limites da cena [{s_start}, {s_end})"
                )

            # Bounds espaciais no canvas
            tf = elem["transform"]
            x, y, w, h = float(tf["x"]), float(tf["y"]), float(tf["width"]), float(tf["height"])
            if x < -canvas_w or y < -canvas_h or x > canvas_w * 2 or y > canvas_h * 2:
                errors.append(
                    f"$.scenes[{s_idx}].elements[{e_idx}].transform: coordenadas ({x}, {y}) fora dos limites razoáveis do canvas"
                )
            if w > canvas_w * 2 or h > canvas_h * 2:
                errors.append(
                    f"$.scenes[{s_idx}].elements[{e_idx}].transform: dimensões ({w}x{h}) inválidas para o canvas"
                )

            etype = elem["type"]
            props = elem.get("props", {})
            asset_ref = elem.get("asset_ref")

            if etype == "text":
                text_val = props.get("text")
                if not isinstance(text_val, str) or not text_val.strip():
                    errors.append(
                        f"$.scenes[{s_idx}].elements[{e_idx}].props.text: elemento 'text' exige texto não vazio"
                    )
            elif etype in _EXPECTED_ASSET_TYPE_BY_ELEMENT:
                if not asset_ref:
                    errors.append(
                        f"$.scenes[{s_idx}].elements[{e_idx}].asset_ref: elemento '{etype}' exige referência de asset"
                    )
                elif asset_ref not in asset_map:
                    errors.append(
                        f"$.scenes[{s_idx}].elements[{e_idx}].asset_ref: referência inexistente '{asset_ref}'"
                    )
                else:
                    expected_media = _EXPECTED_ASSET_TYPE_BY_ELEMENT[etype]
                    actual_media = asset_map[asset_ref]["media_type"]
                    if actual_media != expected_media:
                        errors.append(
                            f"$.scenes[{s_idx}].elements[{e_idx}].asset_ref: incompatibilidade de mídia "
                            f"para '{asset_ref}' (esperado '{expected_media}', registrado '{actual_media}')"
                        )
            elif etype == "group":
                children = elem.get("children", [])
                if not isinstance(children, list) or not children:
                    errors.append(
                        f"$.scenes[{s_idx}].elements[{e_idx}].children: elemento 'group' exige lista de filhos não vazia"
                    )

        # Valida referências de children em groups dentro da cena
        for e_idx, elem in enumerate(scene.get("elements", [])):
            if elem["type"] == "group":
                for child_id in elem.get("children", []):
                    if child_id == elem["element_id"] or child_id not in local_elements:
                        errors.append(
                            f"$.scenes[{s_idx}].elements[{e_idx}].children: filho inválido '{child_id}'"
                        )

        # Valida animações da cena
        seen_anim_ids = set()
        for a_idx, anim in enumerate(scene.get("animations", [])):
            aid = anim["animation_id"]
            if aid in seen_anim_ids:
                errors.append(f"$.scenes[{s_idx}].animations[{a_idx}].animation_id: ID duplicado '{aid}'")
            seen_anim_ids.add(aid)

            target_id = anim["target_element_id"]
            if target_id not in local_elements:
                errors.append(
                    f"$.scenes[{s_idx}].animations[{a_idx}].target_element_id: elemento '{target_id}' não existe na cena"
                )
            a_start = int(anim["start_frame"])
            a_end = int(anim["end_frame"])
            if a_end <= a_start:
                errors.append(
                    f"$.scenes[{s_idx}].animations[{a_idx}]: intervalo inválido [{a_start}, {a_end})"
                )
            elif a_start < s_start or a_end > s_end:
                errors.append(
                    f"$.scenes[{s_idx}].animations[{a_idx}]: intervalo [{a_start}, {a_end}) fora da cena [{s_start}, {s_end})"
                )

            keyframes = anim.get("keyframes", [])
            prev_kf = -1
            for kf_idx, kf in enumerate(keyframes):
                kf_f = int(kf["frame"])
                if kf_f < a_start or kf_f > a_end:
                    errors.append(
                        f"$.scenes[{s_idx}].animations[{a_idx}].keyframes[{kf_idx}]: frame {kf_f} fora de [{a_start}, {a_end}]"
                    )
                if kf_f < prev_kf:
                    errors.append(
                        f"$.scenes[{s_idx}].animations[{a_idx}].keyframes[{kf_idx}]: keyframes fora de ordem crescente"
                    )
                prev_kf = kf_f

    # 3. Cenas principais da sequência não podem sobrepor
    overlaps = find_overlapping_intervals(scene_intervals)
    for i, j in overlaps:
        errors.append(
            f"$.scenes: sobreposição temporal detectada entre scenes[{i}] e scenes[{j}]"
        )

    # 4. Faixas de áudio devem referenciar assets de áudio válidos e respeitar total_frames
    seen_tracks = set()
    for t_idx, track in enumerate(migrated.get("audio_tracks", [])):
        tid = track["track_id"]
        if tid in seen_tracks:
            errors.append(f"$.audio_tracks[{t_idx}].track_id: ID duplicado '{tid}'")
        seen_tracks.add(tid)

        aref = track["asset_ref"]
        if aref not in asset_map:
            errors.append(f"$.audio_tracks[{t_idx}].asset_ref: referência de áudio inexistente '{aref}'")
        elif asset_map[aref]["media_type"] != "audio":
            errors.append(
                f"$.audio_tracks[{t_idx}].asset_ref: asset '{aref}' deve ser 'audio' "
                f"(registrado '{asset_map[aref]['media_type']}')"
            )

        t_start = int(track["start_frame"])
        t_end = int(track["end_frame"])
        if t_end <= t_start or t_end > total_frames:
            errors.append(
                f"$.audio_tracks[{t_idx}]: intervalo [{t_start}, {t_end}) inválido para total_frames={total_frames}"
            )

    # 5. Marcadores de legenda
    for c_idx, cap in enumerate(migrated.get("caption_markers", [])):
        if float(cap["end_ms"]) < float(cap["start_ms"]):
            errors.append(f"$.caption_markers[{c_idx}]: end_ms menor que start_ms")
        if int(cap["end_frame"]) < int(cap["start_frame"]):
            errors.append(f"$.caption_markers[{c_idx}]: end_frame menor que start_frame")

    if errors:
        raise ContractValidationError(errors)
