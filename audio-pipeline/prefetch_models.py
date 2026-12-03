#!/usr/bin/env python3
"""Baixa e armazena em cache local os modelos neurais de voz (Piper PT-BR) e transcrição (Whisper int8)."""

from __future__ import annotations

from pathlib import Path
from faster_whisper import WhisperModel
from tts_and_clean import ensure_piper_model

PIPELINE_DIR = Path(__file__).resolve().parent
WHISPER_DIR = PIPELINE_DIR / "models" / "whisper"


def main() -> int:
    print(":: Verificando/baixando modelo neural Piper PT-BR...", flush=True)
    onnx_path = ensure_piper_model()
    print(f"   OK -> {onnx_path}", flush=True)

    print(":: Verificando/baixando modelo Whisper base (CPU int8)...", flush=True)
    WHISPER_DIR.mkdir(parents=True, exist_ok=True)
    WhisperModel("base", device="cpu", compute_type="int8", download_root=str(WHISPER_DIR))
    print(f"   OK -> {WHISPER_DIR}", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
