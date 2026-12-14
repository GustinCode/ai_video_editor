#!/usr/bin/env python3
"""Etapa [4/5 - Parte B] Orquestrador Python para Renderização Remotion via Scene IR v1.0.0."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence

VIDEO_ENGINE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = VIDEO_ENGINE_DIR.parent
REMOTION_BIN = VIDEO_ENGINE_DIR / "node_modules" / ".bin" / "remotion"

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from video_pipeline.converter import convert_storyboard_to_scene_ir  # noqa: E402
from video_pipeline.reference_analyzer import AnalyzedReference  # noqa: E402
from video_pipeline.renderers.remotion_adapter import RemotionAdapter  # noqa: E402
from video_pipeline.scene_ir.assets import AssetManifest  # noqa: E402


def find_local_browser() -> Optional[str]:
    """Localiza o binário Chrome Headless Shell baixado localmente pelo Remotion."""
    search_roots = [
        PROJECT_ROOT / ".remotion",
        VIDEO_ENGINE_DIR / ".remotion",
        VIDEO_ENGINE_DIR / "node_modules" / ".remotion",
    ]
    for root in search_roots:
        if root.exists():
            matches = list(root.rglob("chrome-headless-shell"))
            for m in matches:
                if m.is_file():
                    return str(m)
    return None


def build_validated_remotion_job(
    run_id: str,
    storyboard: Dict[str, Any],
    timings_data: Dict[str, Any],
    captions: List[Dict[str, Any]],
    audio_wav: Optional[Path] = None,
    manim_mp4: Optional[Path] = None,
    references: Optional[Sequence[AnalyzedReference]] = None,
    asset_manifest: Optional[AssetManifest] = None,
    verify_files_exist: bool = True,
) -> Dict[str, Any]:
    """Constrói e valida o `SceneIRDocument`, compila com `RemotionAdapter` e retorna props + plano de assets."""
    manifest = asset_manifest or AssetManifest()

    audio_asset_id: Optional[str] = None
    if audio_wav is not None and (not verify_files_exist or audio_wav.exists()):
        if not manifest.has("audio_master") and audio_wav.exists():
            manifest.register_local_file(
                asset_id="audio_master",
                path=audio_wav,
                media_type="audio",
                source="pipeline_generated",
                duration_sec=float(timings_data.get("total_duration_sec", 0.0)),
                role="master_mix",
            )
        if manifest.has("audio_master"):
            audio_asset_id = "audio_master"

    manim_asset_id: Optional[str] = None
    if manim_mp4 is not None and (not verify_files_exist or manim_mp4.exists()):
        if not manifest.has("manim_diagram_01") and manim_mp4.exists():
            manifest.register_local_file(
                asset_id="manim_diagram_01",
                path=manim_mp4,
                media_type="manim_video",
                source="pipeline_generated",
                role="manim_diagram",
            )
        if manifest.has("manim_diagram_01"):
            manim_asset_id = "manim_diagram_01"

    if references:
        for ref in references:
            if (
                ref.usage == "include"
                and ref.media_type in ("image", "video", "audio")
                and not manifest.has(ref.ref_id)
            ):
                manifest.register_included_references([ref])

    scene_ir = convert_storyboard_to_scene_ir(
        storyboard=storyboard,
        timings_data=timings_data,
        captions=captions,
        asset_manifest=manifest,
        audio_asset_id=audio_asset_id,
        manim_asset_id=manim_asset_id,
        ir_id=f"ir_{run_id}",
    )

    adapter = RemotionAdapter()
    compiled = adapter.compile(scene_ir, verify_files_exist=verify_files_exist)
    props_payload = adapter.build_render_payload(compiled, run_id=run_id)
    _, copy_plan = adapter.plan_staged_assets(compiled, run_id=run_id)

    return {
        "scene_ir": scene_ir,
        "compiled": compiled,
        "props_payload": props_payload,
        "copy_plan": copy_plan,
    }


def render_with_remotion(
    run_id: str,
    storyboard: Dict[str, Any],
    timings_data: Dict[str, Any],
    captions: List[Dict[str, Any]],
    audio_wav: Path,
    manim_mp4: Optional[Path],
    output_mp4: Path,
    temp_dir: Path,
    references: Optional[Sequence[AnalyzedReference]] = None,
    asset_manifest: Optional[AssetManifest] = None,
    on_progress: Optional[Callable[[float, str], None]] = None,
) -> Path:
    """Converte para Scene IR v1.0.0, valida capacidades, prepara assets e renderiza via Remotion CLI."""
    assets_rel_dir = Path("render_assets") / run_id
    public_assets_dir = VIDEO_ENGINE_DIR / "public" / assets_rel_dir
    public_assets_dir.mkdir(parents=True, exist_ok=True)

    try:
        if on_progress:
            on_progress(3.0, "Compilando e validando Scene IR v1.0.0 para Remotion...")

        job = build_validated_remotion_job(
            run_id=run_id,
            storyboard=storyboard,
            timings_data=timings_data,
            captions=captions,
            audio_wav=audio_wav,
            manim_mp4=manim_mp4,
            references=references,
            asset_manifest=asset_manifest,
            verify_files_exist=True,
        )

        # Persiste Scene IR validado no diretório da execução para inspeção e auditoria QA
        scene_ir_path = temp_dir / "scene_ir.json"
        scene_ir_path.write_text(
            json.dumps(job["scene_ir"].to_dict(), ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        # Copia todos os assets resolvidos do Scene IR para public/render_assets/<run_id>/
        for asset_record, rel_path in job["copy_plan"]:
            dest_file = VIDEO_ENGINE_DIR / "public" / rel_path
            dest_file.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(asset_record.path, dest_file)

        props_json_path = temp_dir / "remotion_props.json"
        props_json_path.write_text(
            json.dumps(job["props_payload"], ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

        cmd = [
            str(REMOTION_BIN),
            "render",
            "src/index.ts",
            "ViralComposition",
            str(output_mp4.resolve()),
            f"--props={props_json_path.resolve()}",
            "--pixel-format=yuv420p",
            "--codec=h264",
            "--crf=19",
            "--log=info",
        ]
        remotion_concurrency = os.environ.get("VIDEO_EDITOR_REMOTION_CONCURRENCY", "").strip()
        if remotion_concurrency:
            cmd.append(f"--concurrency={remotion_concurrency}")

        browser_exec = find_local_browser()
        if browser_exec:
            cmd.append(f"--browser-executable={browser_exec}")

        if on_progress:
            on_progress(5.0, "Empacotando composição React (Remotion + HyperFrames + Scene IR)...")

        proc = subprocess.Popen(
            cmd,
            cwd=str(VIDEO_ENGINE_DIR),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )

        rendered_re = re.compile(r"Rendered\s+(\d+)/(\d+)")
        encoded_re = re.compile(r"Encoded\s+(\d+)/(\d+)")
        collected_logs: List[str] = []

        assert proc.stdout is not None
        for raw_line in proc.stdout:
            line = raw_line.strip()
            if not line:
                continue
            collected_logs.append(line)

            m_render = rendered_re.search(line)
            if m_render and on_progress:
                done_f, total_f = int(m_render.group(1)), max(1, int(m_render.group(2)))
                pct = 15.0 + (done_f / total_f) * 70.0
                on_progress(pct, f"Renderizando quadros Remotion ({done_f}/{total_f})...")
                continue

            m_enc = encoded_re.search(line)
            if m_enc and on_progress:
                done_e, total_e = int(m_enc.group(1)), max(1, int(m_enc.group(2)))
                pct = 85.0 + (done_e / total_e) * 14.0
                on_progress(pct, f"Codificando stream intermediário ({done_e}/{total_e})...")

        ret = proc.wait()
        if ret != 0 or not output_mp4.exists():
            tail = "\n".join(collected_logs[-20:])
            raise RuntimeError(f"Falha na renderização Remotion (exit {ret}):\n{tail}")

        if on_progress:
            on_progress(100.0, "Composição Remotion + Scene IR concluída.")

        return output_mp4
    finally:
        shutil.rmtree(public_assets_dir, ignore_errors=True)
