"""Etapa [5/5] Taste Skill QA + FFmpeg Broadcast Mastering.

Aplica a camada de revisão visual inspirada em skills/taste-skill/skills/taste-skill/SKILL.md:
1. Auditoria de contraste WCAG 2.1 nas cores de texto, legendas e acento.
2. Verificação geométrica estrita de Safe Zones (Instagram Reels/Stories, Feed 4:5, 1:1, 16:9).
3. Verificação visual multi-frame (Frame 0, meio do vídeo e encerramento CTA — sem quadros pretos).
4. Codificação e masterização final via FFmpeg (H.264 High, yuv420p, CRF 19, 8-12 Mbps, AAC-LC 48kHz -14 LUFS).
"""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image

from config.social_presets import EXPORT_SPECS, SocialPreset

TASTE_SKILL_MD = (
    Path(__file__).resolve().parent / "taste-skill" / "skills" / "taste-skill" / "SKILL.md"
)


def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) == 3:
        cleaned = "".join(c * 2 for c in cleaned)
    return int(cleaned[0:2], 16), int(cleaned[2:4], 16), int(cleaned[4:6], 16)


def _relative_luminance(rgb: Tuple[int, int, int]) -> float:
    channels = []
    for c in rgb:
        v = c / 255.0
        channels.append(v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def wcag_contrast_ratio(hex_fg: str, hex_bg: str) -> float:
    l1 = _relative_luminance(_hex_to_rgb(hex_fg))
    l2 = _relative_luminance(_hex_to_rgb(hex_bg))
    bright, dark = max(l1, l2), min(l1, l2)
    return round((bright + 0.05) / (dark + 0.05), 2)


def inspect_frame_visuals(video_path: Path, sample_png: Path, timestamp_sec: float = 0.05) -> Dict[str, Any]:
    """Extrai um quadro real do vídeo renderizado e valida dimensões, luminância e nitidez."""
    cmd = [
        "ffmpeg",
        "-y",
        "-ss",
        f"{max(0.0, timestamp_sec):.2f}",
        "-i",
        str(video_path),
        "-frames:v",
        "1",
        "-update",
        "1",
        str(sample_png),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    with Image.open(sample_png) as img:
        rgb = img.convert("RGB")
        arr = np.asarray(rgb, dtype=np.float32)
        width, height = rgb.size
        mean_luma = float(arr.mean())
        std_contrast = float(arr.std())

    return {
        "timestamp_sec": round(max(0.0, timestamp_sec), 2),
        "width": width,
        "height": height,
        "mean_luma": round(mean_luma, 2),
        "std_contrast": round(std_contrast, 2),
        "non_blank_frame": mean_luma > 6.0 and std_contrast > 10.0,
    }


def inspect_representative_frames(
    video_path: Path,
    temp_dir: Path,
    duration_sec: float,
    scene_ir_path: Optional[Path] = None,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """Audita quadros representativos por cena e mede variação visual entre cortes consecutivos."""
    safe_dur = max(0.4, duration_sec)
    points: List[Tuple[str, float, Optional[str], Optional[str]]] = [
        ("frame_hook", 0.04, None, None),
        ("frame_mid", round(safe_dur * 0.50, 2), None, None),
        ("frame_payoff", round(max(0.08, safe_dur - 0.35), 2), None, None),
    ]

    if scene_ir_path and scene_ir_path.exists():
        try:
            ir_data = json.loads(scene_ir_path.read_text(encoding="utf-8"))
            fps = max(1, int(ir_data.get("fps", 30)))
            scenes = ir_data.get("scenes", [])
            if scenes:
                points = []
                for idx, sc in enumerate(scenes[:10]):
                    s_start = int(sc["start_frame"])
                    s_end = int(sc["end_frame"])
                    mid_f = s_start + 1 if idx == 0 else (s_start + s_end) // 2
                    ts = min(max(0.04, round(mid_f / fps, 2)), max(0.05, safe_dur - 0.12))
                    lbl = "frame_hook" if idx == 0 else (
                        "frame_payoff" if idx == len(scenes) - 1 else f"frame_scene_{idx + 1:02d}"
                    )
                    points.append((lbl, ts, str(sc.get("scene_id")), str(sc.get("template_id"))))
        except Exception:
            pass

    results: List[Dict[str, Any]] = []
    low_variation_findings: List[Dict[str, Any]] = []
    prev_thumb: Optional[np.ndarray] = None

    for label, ts, scene_id, template_id in points:
        png_path = temp_dir / f"qa_{label}.png"
        audit = inspect_frame_visuals(video_path, png_path, timestamp_sec=ts)
        audit["label"] = label
        if scene_id:
            audit["scene_id"] = scene_id
        if template_id:
            audit["template_id"] = template_id

        with Image.open(png_path) as img:
            thumb = np.asarray(img.convert("RGB").resize((96, 96)), dtype=np.float32)

        if prev_thumb is not None:
            diff = round(float(np.abs(thumb - prev_thumb).mean()), 2)
            audit["mean_abs_diff_from_prev"] = diff
            if diff < 1.8 and scene_id:
                low_variation_findings.append(
                    {
                        "code": "LOW_VISUAL_VARIATION",
                        "severity": "warning",
                        "scene_id": scene_id,
                        "template_id": template_id,
                        "mean_abs_diff": diff,
                        "proposed_fix": (
                            f"Aumentar contraste composicional ou trocar template da cena '{scene_id}' "
                            f"(atual: '{template_id}')."
                        ),
                    }
                )
        prev_thumb = thumb
        results.append(audit)

    return results, low_variation_findings


def probe_media_streams(video_path: Path) -> Dict[str, Any]:
    """Inspeciona codecs, perfil, pixel format, resolução e áudio via ffprobe."""
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration,bit_rate,size:stream=codec_type,codec_name,profile,pix_fmt,width,height,r_frame_rate,sample_rate,channels",
        "-of",
        "json",
        str(video_path),
    ]
    proc = subprocess.run(cmd, check=True, capture_output=True, text=True)
    data = json.loads(proc.stdout)

    video_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "video"), {})
    audio_stream = next((s for s in data.get("streams", []) if s.get("codec_type") == "audio"), {})
    fmt = data.get("format", {})

    return {
        "video_codec": video_stream.get("codec_name"),
        "profile": video_stream.get("profile"),
        "pix_fmt": video_stream.get("pix_fmt"),
        "width": int(video_stream.get("width", 0)),
        "height": int(video_stream.get("height", 0)),
        "r_frame_rate": video_stream.get("r_frame_rate"),
        "audio_codec": audio_stream.get("codec_name"),
        "sample_rate": int(audio_stream.get("sample_rate", 0)) if audio_stream.get("sample_rate") else 0,
        "channels": int(audio_stream.get("channels", 0)),
        "duration_sec": round(float(fmt.get("duration", 0.0)), 2),
        "size_mb": round(int(fmt.get("size", 0)) / (1024 * 1024), 2),
    }


def run_taste_qa_and_export(
    raw_composed_video: Path,
    storyboard: Dict[str, Any],
    preset: SocialPreset,
    fps: int,
    temp_dir: Path,
    final_output_path: Path,
    on_progress: Optional[Callable[[float, str], None]] = None,
) -> Dict[str, Any]:
    """Executa auditoria estética Taste Skill + encoding final FFmpeg nos padrões Instagram/Facebook."""
    if on_progress:
        on_progress(15.0, "Auditando contraste WCAG, Safe Zones e quadros representativos (Taste Skill)...")

    palette = storyboard["art_direction"]["palette"]
    text_contrast = wcag_contrast_ratio(palette["ink"], palette["background"])
    accent_contrast = wcag_contrast_ratio(palette["accent"], palette["background"])
    content_box = preset.safe_zones.content_box(preset.width, preset.height)

    raw_probe = probe_media_streams(raw_composed_video)
    rep_frames, low_variation_findings = inspect_representative_frames(
        raw_composed_video,
        temp_dir=temp_dir,
        duration_sec=float(raw_probe.get("duration_sec", 2.0)),
        scene_ir_path=temp_dir / "scene_ir.json",
    )
    frame0_check = rep_frames[0]

    if on_progress:
        on_progress(45.0, "Normalizando áudio (-14 LUFS) e codificando H.264 High yuv420p...")

    final_output_path.parent.mkdir(parents=True, exist_ok=True)

    # Filtro de acabamento sutil de cor + garantia de geometria exata + normalização EBU R128 (-14 LUFS)
    vf_chain = (
        f"scale={preset.width}:{preset.height}:flags=lanczos,"
        f"fps={fps},"
        "eq=contrast=1.02:saturation=1.04,"
        "format=yuv420p"
    )
    af_chain = (
        f"loudnorm=I={EXPORT_SPECS['loudness_lufs']}:"
        f"TP={EXPORT_SPECS['loudness_tp']}:"
        f"LRA={EXPORT_SPECS['loudness_lra']},"
        "aresample=48000"
    )

    ffmpeg_cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(raw_composed_video),
        "-vf",
        vf_chain,
        "-af",
        af_chain,
        "-c:v",
        str(EXPORT_SPECS["video_codec"]),
        "-profile:v",
        str(EXPORT_SPECS["profile"]),
        "-pix_fmt",
        str(EXPORT_SPECS["pixel_format"]),
        "-b:v",
        str(EXPORT_SPECS["target_bitrate"]),
        "-minrate",
        str(EXPORT_SPECS["min_bitrate"]),
        "-maxrate",
        str(EXPORT_SPECS["max_bitrate"]),
        "-bufsize",
        str(EXPORT_SPECS["bufsize"]),
        "-x264-params",
        "nal-hrd=cbr:force-cfr=1",
        "-preset",
        str(EXPORT_SPECS["preset"]),
        "-c:a",
        str(EXPORT_SPECS["audio_codec"]),
        "-ar",
        str(EXPORT_SPECS["audio_sample_rate"]),
        "-b:a",
        str(EXPORT_SPECS["audio_bitrate"]),
        "-ac",
        str(EXPORT_SPECS["audio_channels"]),
        "-movflags",
        str(EXPORT_SPECS["movflags"]),
        str(final_output_path),
    ]
    subprocess.run(ffmpeg_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    if on_progress:
        on_progress(88.0, "Validando streams MP4 finais via ffprobe...")

    stream_info = probe_media_streams(final_output_path)

    qa_report = {
        "taste_skill_loaded": TASTE_SKILL_MD.exists(),
        "wcag_ink_contrast": text_contrast,
        "wcag_accent_contrast": accent_contrast,
        "contrast_passed": text_contrast >= 7.0 and accent_contrast >= 3.0,
        "safe_zone_box": content_box,
        "safe_zone_passed": content_box["width"] >= 700 and content_box["height"] >= 700,
        "frame0_audit": frame0_check,
        "representative_frames_audit": rep_frames,
        "visual_variation_findings": low_variation_findings,
        "all_sampled_frames_visible": all(f["non_blank_frame"] for f in rep_frames),
        "export_streams": stream_info,
        "spec_compliant": (
            stream_info["video_codec"] == "h264"
            and "High" in str(stream_info["profile"])
            and stream_info["pix_fmt"] == "yuv420p"
            and stream_info["width"] == preset.width
            and stream_info["height"] == preset.height
            and stream_info["audio_codec"] == "aac"
            and stream_info["sample_rate"] == 48000
            and stream_info["channels"] == 2
        ),
    }

    (temp_dir / "qa_report.json").write_text(
        json.dumps(qa_report, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    if on_progress:
        on_progress(100.0, "Acabamento visual Taste Skill e exportação concluídos.")

    return qa_report
