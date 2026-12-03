#!/usr/bin/env python3
"""Gerador opcional de faixas instrumentais sintéticas livres de direitos autorais em /assets/music.

Útil para validar imediatamente o mixer de trilha sonora (--music auto / categoria)
antes de adicionar arquivos .mp3/.wav externos.
"""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path
import numpy as np

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MUSIC_ROOT = PROJECT_ROOT / "assets" / "music"

SAMPLE_SPECS = {
    "tech-lo-fi": {
        "filename": "synthetic_tech_lofi_pulse.mp3",
        "chords": [(220.0, 261.63, 329.63, 392.0), (196.0, 246.94, 293.66, 369.99)],
        "bpm": 86,
        "duration": 14.0,
    },
    "energetic": {
        "filename": "synthetic_energetic_drive.mp3",
        "chords": [(261.63, 329.63, 392.0, 523.25), (293.66, 369.99, 440.0, 587.33)],
        "bpm": 124,
        "duration": 14.0,
    },
    "cinematic": {
        "filename": "synthetic_cinematic_horizon.mp3",
        "chords": [(146.83, 220.0, 293.66, 349.23), (130.81, 196.0, 261.63, 329.63)],
        "bpm": 68,
        "duration": 16.0,
    },
    "viral-beat": {
        "filename": "synthetic_viral_hook_beat.mp3",
        "chords": [(164.81, 246.94, 329.63, 392.0), (146.83, 220.0, 293.66, 369.99)],
        "bpm": 112,
        "duration": 12.0,
    },
}


def _render_track_pcm(chords: list[tuple[float, ...]], bpm: int, duration: float, sr: int = 48000) -> bytes:
    t = np.linspace(0.0, duration, int(sr * duration), endpoint=False, dtype=np.float32)
    beat_sec = 60.0 / bpm
    bar_sec = beat_sec * 4.0

    left = np.zeros_like(t)
    right = np.zeros_like(t)

    # Progressão harmônica suave com leve detune estéreo
    for idx, chord in enumerate(chords):
        mask = ((t // bar_sec).astype(int) % len(chords)) == idx
        env = 0.5 + 0.5 * np.sin(2 * np.pi * (t / bar_sec))
        chord_l = np.zeros_like(t)
        chord_r = np.zeros_like(t)
        for f in chord:
            chord_l += 0.16 * np.sin(2 * np.pi * f * t)
            chord_r += 0.16 * np.sin(2 * np.pi * (f * 1.002) * t)
        left += np.where(mask, chord_l * (0.65 + 0.35 * env), 0.0)
        right += np.where(mask, chord_r * (0.65 + 0.35 * env), 0.0)

    # Pulso rítmico grave suave no tempo do BPM
    beat_phase = (t % beat_sec) / beat_sec
    kick_env = np.exp(-beat_phase * 9.5)
    kick_freq = 58.0 + 42.0 * np.exp(-beat_phase * 18.0)
    kick = 0.28 * kick_env * np.sin(2 * np.pi * kick_freq * beat_phase * beat_sec)

    stereo = np.stack([left + kick, right + kick], axis=1)
    peak = max(1e-6, float(np.max(np.abs(stereo))))
    stereo = (stereo / peak) * 0.72
    return stereo.astype(np.float32).tobytes()


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera ou limpa trilhas sintéticas de demonstração.")
    parser.add_argument("--clean", action="store_true", help="Remove as trilhas sintéticas geradas")
    args = parser.parse_args()

    if args.clean:
        removed = 0
        for cat, spec in SAMPLE_SPECS.items():
            target = MUSIC_ROOT / cat / spec["filename"]
            if target.exists():
                target.unlink()
                removed += 1
        print(f":: {removed} trilha(s) sintética(s) removida(s) de {MUSIC_ROOT}")
        return 0

    for cat, spec in SAMPLE_SPECS.items():
        cat_dir = MUSIC_ROOT / cat
        cat_dir.mkdir(parents=True, exist_ok=True)
        out_mp3 = cat_dir / spec["filename"]
        pcm_bytes = _render_track_pcm(spec["chords"], spec["bpm"], spec["duration"])
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-f",
                "f32le",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-i",
                "-",
                "-c:a",
                "libmp3lame",
                "-b:a",
                "192k",
                str(out_mp3),
            ],
            input=pcm_bytes,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        print(f":: Gerada trilha royalty-free -> {out_mp3.relative_to(PROJECT_ROOT)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
