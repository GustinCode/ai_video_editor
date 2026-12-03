#!/usr/bin/env python3
"""Etapa [2/5] Síntese de Voz Local (Piper / Kokoro ONNX) + Corte de Silêncios (Auto-Editor).

Executa no ambiente isolado ./audio-pipeline/.venv/bin/python.
Emite eventos JSON de progresso com prefixo PROGRESS: para integração com a CLI principal.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import requests
import soundfile as sf

PIPELINE_DIR = Path(__file__).resolve().parent
MODELS_DIR = PIPELINE_DIR / "models" / "piper"
AUTO_EDITOR_BIN = PIPELINE_DIR / ".venv" / "bin" / "auto-editor"

PIPER_VOICE_NAME = "pt_BR-faber-medium"
PIPER_ONNX_URL = (
    "https://huggingface.co/rhasspy/piper-voices/resolve/main/"
    "pt/pt_BR/faber/medium/pt_BR-faber-medium.onnx"
)
PIPER_JSON_URL = (
    "https://huggingface.co/rhasspy/piper-voices/resolve/main/"
    "pt/pt_BR/faber/medium/pt_BR-faber-medium.onnx.json"
)


def emit_progress(pct: float, msg: str) -> None:
    print(f"PROGRESS:{json.dumps({'pct': round(pct, 1), 'msg': msg}, ensure_ascii=False)}", flush=True)


def _download_file(url: str, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with requests.get(url, stream=True, timeout=60) as resp:
        resp.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in resp.iter_content(chunk_size=1024 * 256):
                if chunk:
                    f.write(chunk)
    tmp.replace(dest)


def ensure_piper_model() -> Path:
    onnx_path = MODELS_DIR / f"{PIPER_VOICE_NAME}.onnx"
    json_path = MODELS_DIR / f"{PIPER_VOICE_NAME}.onnx.json"
    if not onnx_path.exists() or onnx_path.stat().st_size < 1_000_000:
        emit_progress(8.0, f"Baixando voz neural local Piper ({PIPER_VOICE_NAME})...")
        _download_file(PIPER_ONNX_URL, onnx_path)
    if not json_path.exists() or json_path.stat().st_size < 100:
        _download_file(PIPER_JSON_URL, json_path)
    return onnx_path


def synthesize_piper_wav(voice: Any, text: str, out_wav: Path) -> None:
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_wav), "wb") as wav_file:
        # Compatível tanto com piper-tts >= 1.3 (synthesize_wav) quanto versões anteriores (synthesize)
        if hasattr(voice, "synthesize_wav"):
            voice.synthesize_wav(text, wav_file)
        else:
            voice.synthesize(text, wav_file)


def clean_silence_with_auto_editor(raw_wav: Path, clean_wav: Path) -> None:
    """Usa o Auto-Editor para cortar silêncios/respirações longas preservando naturalidade."""
    cmd = [
        str(AUTO_EDITOR_BIN),
        str(raw_wav),
        "--edit",
        "audio:threshold=3.5%",
        "--margin",
        "0.10sec",
        "--no-open",
        "--output",
        str(clean_wav),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 or not clean_wav.exists() or clean_wav.stat().st_size < 512:
        # Fallback determinístico com filtro silenceremove do FFmpeg caso o clipe seja curto demais
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(raw_wav),
                "-af",
                "silenceremove=start_periods=1:start_silence=0.08:start_threshold=-42dB,"
                "areverse,silenceremove=start_periods=1:start_silence=0.10:start_threshold=-42dB,areverse",
                str(clean_wav),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )


def resample_48k_stereo(in_wav: Path, out_wav: Path) -> float:
    subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(in_wav),
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(out_wav),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    info = sf.info(str(out_wav))
    return float(info.duration)


def main() -> int:
    parser = argparse.ArgumentParser(description="Piper TTS + Auto-Editor Audio Pipeline")
    parser.add_argument("--storyboard", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    args = parser.parse_args()

    storyboard = json.loads(args.storyboard.read_text(encoding="utf-8"))
    beats: List[Dict[str, Any]] = storyboard["beats"]
    args.out_dir.mkdir(parents=True, exist_ok=True)

    emit_progress(5.0, "Inicializando motor TTS Neural Local (Piper ONNX)...")
    from piper.voice import PiperVoice

    model_path = ensure_piper_model()
    voice = PiperVoice.load(str(model_path))

    beat_segments: List[np.ndarray] = []
    beat_timings: List[Dict[str, Any]] = []
    cursor_sec = 0.0
    pause_between_beats_sec = 0.16
    sample_rate = 48000
    pause_samples = np.zeros((int(pause_between_beats_sec * sample_rate), 2), dtype=np.float32)

    total_beats = len(beats)
    for idx, beat in enumerate(beats):
        base_pct = 15.0 + (idx / max(1, total_beats)) * 70.0
        emit_progress(base_pct, f"Sintetizando e limpando cena {idx + 1}/{total_beats} ({beat['id']})...")

        raw_wav = args.out_dir / f"beat_{idx:02d}_raw.wav"
        trimmed_wav = args.out_dir / f"beat_{idx:02d}_trimmed.wav"
        norm_wav = args.out_dir / f"beat_{idx:02d}_48k.wav"

        synthesize_piper_wav(voice, beat["narration"], raw_wav)
        clean_silence_with_auto_editor(raw_wav, trimmed_wav)
        dur = resample_48k_stereo(trimmed_wav, norm_wav)

        audio_data, _ = sf.read(str(norm_wav), dtype="float32", always_2d=True)
        start_sec = cursor_sec
        end_sec = start_sec + dur + (pause_between_beats_sec if idx < total_beats - 1 else 0.22)

        beat_segments.append(audio_data)
        if idx < total_beats - 1:
            beat_segments.append(pause_samples)
        else:
            beat_segments.append(np.zeros((int(0.22 * sample_rate), 2), dtype=np.float32))

        beat_timings.append(
            {
                **beat,
                "startSec": round(start_sec, 3),
                "endSec": round(end_sec, 3),
                "durationSec": round(end_sec - start_sec, 3),
            }
        )
        cursor_sec = end_sec

    emit_progress(90.0, "Consolidando master de voz limpo em 48 kHz estéreo...")
    master_audio = np.concatenate(beat_segments, axis=0)
    final_wav = args.out_dir / "voiceover_clean.wav"
    sf.write(str(final_wav), master_audio, sample_rate, subtype="PCM_16")

    timings_json = args.out_dir / "beat_timings.json"
    timings_payload = {
        "audio_path": str(final_wav),
        "total_duration_sec": round(float(len(master_audio) / sample_rate), 3),
        "beats": beat_timings,
    }
    timings_json.write_text(json.dumps(timings_payload, ensure_ascii=False, indent=2), encoding="utf-8")

    # Limpa WAVs brutos intermediários por beat
    for p in args.out_dir.glob("beat_*_*.wav"):
        p.unlink(missing_ok=True)

    emit_progress(100.0, "Narração sintetizada e otimizada com Auto-Editor.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
