#!/usr/bin/env python3
"""Etapa [4/5 - Parte B] Orquestrador Python para Renderização Remotion + HyperFrames."""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

VIDEO_ENGINE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = VIDEO_ENGINE_DIR.parent
REMOTION_BIN = VIDEO_ENGINE_DIR / "node_modules" / ".bin" / "remotion"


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


def render_with_remotion(
    run_id: str,
    storyboard: Dict[str, Any],
    timings_data: Dict[str, Any],
    captions: List[Dict[str, Any]],
    audio_wav: Path,
    manim_mp4: Path,
    output_mp4: Path,
    temp_dir: Path,
    on_progress: Optional[Callable[[float, str], None]] = None,
) -> Path:
    """Prepara assets estáticos, injeta props dinâmicas e renderiza via Remotion CLI."""
    assets_rel_dir = Path("render_assets") / run_id
    public_assets_dir = VIDEO_ENGINE_DIR / "public" / assets_rel_dir
    public_assets_dir.mkdir(parents=True, exist_ok=True)

    try:
        audio_rel = str(assets_rel_dir / "voiceover.wav")
        manim_rel = str(assets_rel_dir / "diagram.mp4")
        shutil.copy2(audio_wav, public_assets_dir / "voiceover.wav")
        shutil.copy2(manim_mp4, public_assets_dir / "diagram.mp4")

        props_payload = {
            "topic": storyboard["topic"],
            "preset": storyboard["preset"],
            "palette": storyboard["art_direction"]["palette"],
            "nodes": storyboard["manim_spec"]["nodes"],
            "subtitles": storyboard["manim_spec"]["subtitles"],
            "beats": timings_data["beats"],
            "captions": captions,
            "audioFileName": audio_rel,
            "manimFileName": manim_rel,
            "totalDurationSec": timings_data["total_duration_sec"],
        }

        props_json_path = temp_dir / "remotion_props.json"
        props_json_path.write_text(
            json.dumps(props_payload, ensure_ascii=False, indent=2),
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

        browser_exec = find_local_browser()
        if browser_exec:
            cmd.append(f"--browser-executable={browser_exec}")

        if on_progress:
            on_progress(5.0, "Empacotando composição React (Remotion + HyperFrames)...")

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
            on_progress(100.0, "Composição Remotion + HyperFrames concluída.")

        return output_mp4
    finally:
        shutil.rmtree(public_assets_dir, ignore_errors=True)
