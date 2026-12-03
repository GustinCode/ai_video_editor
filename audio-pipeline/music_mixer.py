#!/usr/bin/env python3
"""Módulo de Seleção de Trilha Sonora e Mixagem Inteligente com FFmpeg Auto-Ducking.

Responsabilidades (100% determinístico via Python + FFmpeg, zero consumo de LLM):
1. Resolver `--music` (caminho direto, categoria específica ou `auto` baseado no tema/paleta).
2. Garantir fallback seguro (somente narração) quando `/assets/music` estiver vazio ou omitido.
3. Aplicar loop contínuo (`-stream_loop -1`) ou corte exato (`atrim`), volume base (`--music-volume`),
   `afade` de entrada (0.5s) e saída (1.8s), `sidechaincompress` (auto-ducking guiado pela voz)
   e normalização integrada em `-14 LUFS` sem clipping.
"""

from __future__ import annotations

import argparse
import json
import random
import subprocess
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MUSIC_DIR = PROJECT_ROOT / "assets" / "music"

MUSIC_CATEGORIES = ("energetic", "tech-lo-fi", "cinematic", "viral-beat")
SUPPORTED_AUDIO_EXTS = {".mp3", ".wav", ".flac", ".m4a", ".ogg", ".aac"}

# Mapeia o estilo de direção de arte (Impeccable) para a ordem ideal de categorias musicais no modo `auto`
PALETTE_TO_CATEGORY_ORDER: Dict[str, List[str]] = {
    "Carbon Signal": ["tech-lo-fi", "viral-beat", "cinematic", "energetic"],
    "Ledger Espresso": ["cinematic", "energetic", "viral-beat", "tech-lo-fi"],
    "Editorial Slate": ["cinematic", "tech-lo-fi", "energetic", "viral-beat"],
}


def emit_progress(pct: float, msg: str) -> None:
    print(f"PROGRESS:{json.dumps({'pct': round(pct, 1), 'msg': msg}, ensure_ascii=False)}", flush=True)


def list_tracks_in_category(category_dir: Path) -> List[Path]:
    if not category_dir.exists() or not category_dir.is_dir():
        return []
    return sorted(
        p
        for p in category_dir.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_AUDIO_EXTS and p.stat().st_size > 256
    )


def resolve_music_track(
    music_arg: Optional[str],
    storyboard: Optional[Dict[str, Any]] = None,
    music_root: Path = DEFAULT_MUSIC_DIR,
    seed: Optional[int] = None,
) -> Dict[str, Any]:
    """Resolve a trilha sonora solicitada ou aciona fallback seguro para somente narração."""
    if not music_arg or music_arg.strip().lower() in ("none", "off", "false", "sem", "no"):
        return {
            "selected_track": None,
            "category": None,
            "mode": "voice_only",
            "reason": "Trilha sonora não solicitada (somente narração).",
        }

    raw = music_arg.strip()
    candidate_path = Path(raw).expanduser()
    if not candidate_path.is_absolute():
        rel_from_root = PROJECT_ROOT / candidate_path
        if rel_from_root.is_file():
            candidate_path = rel_from_root

    if candidate_path.is_file() and candidate_path.suffix.lower() in SUPPORTED_AUDIO_EXTS:
        return {
            "selected_track": candidate_path.resolve(),
            "category": candidate_path.parent.name,
            "mode": "direct_file",
            "reason": f"Faixa direta: {candidate_path.name}",
        }

    rng = random.Random(seed)
    normalized_cat = raw.lower()

    # Modo automático: escolhe categoria compatível com a direção de arte do tema
    if normalized_cat == "auto":
        palette_name = ""
        if storyboard:
            palette_name = storyboard.get("art_direction", {}).get("palette", {}).get("name", "")
        preferred_order = PALETTE_TO_CATEGORY_ORDER.get(palette_name, list(MUSIC_CATEGORIES))
        for cat in preferred_order:
            tracks = list_tracks_in_category(music_root / cat)
            if tracks:
                chosen = rng.choice(tracks)
                return {
                    "selected_track": chosen.resolve(),
                    "category": cat,
                    "mode": "auto_category",
                    "reason": f"Sorteada em '{cat}': {chosen.name}",
                }
        # Verifica quaisquer outros arquivos soltos em /assets/music
        any_tracks = [
            p
            for p in music_root.rglob("*")
            if p.is_file() and p.suffix.lower() in SUPPORTED_AUDIO_EXTS and p.stat().st_size > 256
        ]
        if any_tracks:
            chosen = rng.choice(sorted(any_tracks))
            return {
                "selected_track": chosen.resolve(),
                "category": chosen.parent.name,
                "mode": "auto_fallback_pool",
                "reason": f"Sorteada no acervo geral: {chosen.name}",
            }
        return {
            "selected_track": None,
            "category": None,
            "mode": "fallback_empty",
            "reason": "Biblioteca /assets/music vazia — seguindo apenas com a narração.",
        }

    # Categoria específica (ex: tech-lo-fi, energetic, cinematic, viral-beat)
    cat_dir = music_root / normalized_cat
    if cat_dir.is_dir():
        tracks = list_tracks_in_category(cat_dir)
        if tracks:
            chosen = rng.choice(tracks)
            return {
                "selected_track": chosen.resolve(),
                "category": normalized_cat,
                "mode": "category_random",
                "reason": f"Sorteada em '{normalized_cat}': {chosen.name}",
            }
        return {
            "selected_track": None,
            "category": normalized_cat,
            "mode": "fallback_empty_category",
            "reason": f"Pasta '/assets/music/{normalized_cat}' vazia — seguindo apenas com a narração.",
        }

    return {
        "selected_track": None,
        "category": None,
        "mode": "fallback_not_found",
        "reason": f"Trilha ou categoria '{raw}' não encontrada — seguindo apenas com a narração.",
    }


def probe_audio_duration(audio_path: Path) -> float:
    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(audio_path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return max(0.5, float(proc.stdout.strip()))


def mix_voice_with_autoducking(
    voice_wav: Path,
    music_track: Path,
    output_wav: Path,
    music_volume: float = 0.15,
    on_progress: Optional[Callable[[float, str], None]] = None,
) -> Dict[str, Any]:
    """Mixa locução + trilha sonora via FFmpeg sidechaincompress + afade + loudnorm (-14 LUFS)."""
    if on_progress:
        on_progress(20.0, "Calculando duração e envelopes de fade-in/fade-out...")

    voice_duration = probe_audio_duration(voice_wav)
    music_duration = probe_audio_duration(music_track)
    clamped_vol = min(1.0, max(0.01, float(music_volume)))

    fade_in_sec = min(0.5, voice_duration * 0.15)
    # Fade-out entre 1.5s e 2.0s conforme especificação (adaptado caso o áudio seja muito curto)
    fade_out_sec = min(1.8, max(0.6, voice_duration * 0.25)) if voice_duration < 7.0 else 1.8
    fade_out_start = max(0.0, voice_duration - fade_out_sec)

    # Grafo FFmpeg determinístico:
    # - [0:a] Voz limpa dividida em dois barramentos: [vo_mix] (áudio principal) e [vo_sc] (detector sidechain)
    # - [1:a] Música em loop infinito (-stream_loop -1), cortada em voice_duration, volume base, fade-in 0.5s e fade-out 1.8s
    # - sidechaincompress reduz suavemente a música na presença da fala e retorna nas pausas
    # - amix(normalize=0) preserva o ganho nominal seguido de loudnorm EBU R128 (-14 LUFS, TP -1.5 dBTP) + alimiter anti-clipping
    filter_complex = (
        "[0:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,asplit=2[vo_mix][vo_sc];"
        f"[1:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
        f"atrim=0:{voice_duration:.3f},asetpts=PTS-STARTPTS,"
        f"volume={clamped_vol:.4f},"
        f"afade=t=in:st=0:d={fade_in_sec:.2f},"
        f"afade=t=out:st={fade_out_start:.3f}:d={fade_out_sec:.2f}[bg_faded];"
        "[bg_faded][vo_sc]sidechaincompress="
        "threshold=0.025:ratio=6:attack=35:release=320:knee=2.8:level_sc=1.5[bg_ducked];"
        "[vo_mix][bg_ducked]amix=inputs=2:duration=first:dropout_transition=0:normalize=0,"
        "loudnorm=I=-14:TP=-1.5:LRA=11,"
        "alimiter=limit=0.95:attack=5:release=50[out_a]"
    )

    if on_progress:
        on_progress(55.0, f"Mixando '{music_track.name}' com auto-ducking (-14 LUFS)...")

    output_wav.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(voice_wav),
        "-stream_loop",
        "-1",
        "-i",
        str(music_track),
        "-filter_complex",
        filter_complex,
        "-map",
        "[out_a]",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-c:a",
        "pcm_s16le",
        str(output_wav),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0 or not output_wav.exists():
        raise RuntimeError(
            f"Falha na mixagem FFmpeg sidechaincompress (exit {proc.returncode}):\n{proc.stderr[-600:]}"
        )

    if on_progress:
        on_progress(100.0, "Trilha sonora mixada e normalizada em -14 LUFS.")

    return {
        "mixed": True,
        "track_name": music_track.name,
        "track_path": str(music_track),
        "music_source_duration_sec": round(music_duration, 2),
        "looped": music_duration < voice_duration,
        "trimmed_to_sec": round(voice_duration, 2),
        "music_volume": clamped_vol,
        "fade_in_sec": round(fade_in_sec, 2),
        "fade_out_sec": round(fade_out_sec, 2),
        "target_lufs": -14.0,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="CLI de Mixagem com Auto-Ducking FFmpeg")
    parser.add_argument("--voice", required=True, type=Path, help="WAV limpo da locução")
    parser.add_argument("--storyboard", required=False, type=Path, default=None)
    parser.add_argument("--music", required=False, type=str, default=None)
    parser.add_argument("--music-volume", type=float, default=0.15)
    parser.add_argument("--out", required=True, type=Path, help="WAV final (mixado ou fallback)")
    parser.add_argument("--report", required=False, type=Path, default=None)
    args = parser.parse_args()

    storyboard = (
        json.loads(args.storyboard.read_text(encoding="utf-8"))
        if args.storyboard and args.storyboard.exists()
        else None
    )

    emit_progress(10.0, "Verificando biblioteca de trilha sonora...")
    resolution = resolve_music_track(args.music, storyboard=storyboard)
    selected_track: Optional[Path] = resolution["selected_track"]

    if selected_track is None:
        # Fallback seguro: normaliza apenas a voz em -14 LUFS ou preserva WAV limpo sem interromper o pipeline
        emit_progress(65.0, resolution["reason"])
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-i",
                str(args.voice),
                "-af",
                "loudnorm=I=-14:TP=-1.5:LRA=11",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-c:a",
                "pcm_s16le",
                str(args.out),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        report_data = {
            "mixed": False,
            "mode": resolution["mode"],
            "reason": resolution["reason"],
            "track_name": None,
            "music_volume": args.music_volume,
            "target_lufs": -14.0,
        }
    else:
        mix_info = mix_voice_with_autoducking(
            voice_wav=args.voice,
            music_track=selected_track,
            output_wav=args.out,
            music_volume=args.music_volume,
            on_progress=emit_progress,
        )
        report_data = {
            **mix_info,
            "mode": resolution["mode"],
            "category": resolution["category"],
            "reason": resolution["reason"],
        }

    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report_data, ensure_ascii=False, indent=2), encoding="utf-8")

    emit_progress(100.0, report_data["reason"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
