"""Telemetria histórica e estimador dinâmico de tempo médio para renderização de vídeo."""

from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Dict, List

from config.social_presets import SocialPreset

TELEMETRY_FILE = Path(__file__).resolve().parent / ".render_telemetry.json"

# Pesos reais de custo computacional por etapa (soma = 1.0)
STAGE_WEIGHTS: List[float] = [0.02, 0.07, 0.08, 0.68, 0.15]

# Baseline empírico calibrado em CPU (1080x1920 @ 30fps, ~28s de vídeo -> ~132s totais)
BASELINE_SECONDS_PER_VIDEO_SEC = 4.70


def format_duration_mmss(seconds: float) -> str:
    sec = max(0, int(round(seconds)))
    mins, rem = divmod(sec, 60)
    if mins >= 60:
        hrs, mins = divmod(mins, 60)
        return f"{hrs:02d}h {mins:02d}m {rem:02d}s"
    return f"{mins:02d}m {rem:02d}s"


def _load_history() -> List[Dict[str, Any]]:
    if not TELEMETRY_FILE.exists():
        return []
    try:
        data = json.loads(TELEMETRY_FILE.read_text(encoding="utf-8"))
        if isinstance(data, list):
            return data[-25:]
    except Exception:
        pass
    return []


def record_render_run(
    aspect_ratio: str,
    fps: int,
    video_duration_sec: float,
    elapsed_render_sec: float,
    mixed_music: bool,
) -> None:
    """Registra o tempo real gasto para refinar o cálculo de tempo médio nas próximas execuções."""
    if elapsed_render_sec < 3.0 or video_duration_sec < 1.0:
        return
    history = _load_history()
    history.append(
        {
            "ts": round(time.time(), 1),
            "aspect_ratio": aspect_ratio,
            "fps": fps,
            "video_duration_sec": round(video_duration_sec, 2),
            "elapsed_render_sec": round(elapsed_render_sec, 2),
            "sec_per_video_sec": round(elapsed_render_sec / max(1.0, video_duration_sec), 3),
            "mixed_music": mixed_music,
        }
    )
    try:
        TELEMETRY_FILE.write_text(json.dumps(history[-25:], indent=2), encoding="utf-8")
    except Exception:
        pass


def estimate_average_render_seconds(
    preset: SocialPreset,
    fps: int,
    target_video_sec: float,
    has_music: bool = False,
) -> Dict[str, Any]:
    """Calcula o tempo médio esperado combinando histórico real salvo e modelo de resolução/FPS."""
    history = _load_history()
    pixel_factor = (preset.width * preset.height) / (1080.0 * 1920.0)
    fps_factor = fps / 30.0
    complexity_scale = (0.35 + 0.65 * pixel_factor) * (0.25 + 0.75 * fps_factor)

    matching = [h for h in history if h.get("aspect_ratio") == preset.aspect_ratio and h.get("fps") == fps]
    if matching:
        avg_rate = sum(float(h["sec_per_video_sec"]) for h in matching) / len(matching)
        source = f"histórico real ({len(matching)} {'execução' if len(matching) == 1 else 'execuções'})"
        estimated = avg_rate * target_video_sec
    elif history:
        avg_rate = sum(float(h["sec_per_video_sec"]) for h in history) / len(history)
        source = f"média calibrada ({len(history)} exec.)"
        estimated = avg_rate * target_video_sec * complexity_scale
    else:
        estimated = BASELINE_SECONDS_PER_VIDEO_SEC * target_video_sec * complexity_scale
        source = "benchmark base CPU"

    if has_music:
        estimated += 2.5

    return {
        "average_seconds": round(max(15.0, estimated), 1),
        "source": source,
    }


def compute_dynamic_eta(
    stage_completions: List[float],
    elapsed_sec: float,
    prior_avg_sec: float,
) -> Dict[str, float]:
    """Combina o tempo médio histórico (prior Bayesiano) com a velocidade real observada."""
    weighted_pct = 0.0
    for pct, w in zip(stage_completions, STAGE_WEIGHTS):
        weighted_pct += (min(100.0, max(0.0, pct)) / 100.0) * w

    overall_pct = min(99.9, weighted_pct * 100.0)

    # Nos primeiros 12% usa mais o prior histórico; conforme avança, converge para a velocidade real medida
    if weighted_pct <= 0.03:
        dynamic_total = max(prior_avg_sec, elapsed_sec + 5.0)
    else:
        empirical_total = elapsed_sec / weighted_pct
        confidence = min(0.85, max(0.15, weighted_pct * 1.1))
        dynamic_total = (1.0 - confidence) * prior_avg_sec + confidence * empirical_total

    remaining_sec = max(0.0, dynamic_total - elapsed_sec)
    return {
        "overall_pct": round(overall_pct, 1),
        "dynamic_total_sec": round(dynamic_total, 1),
        "remaining_sec": round(remaining_sec, 1),
    }
