#!/usr/bin/env python3
"""Aplicação CLI Orquestradora Single-Agent para Geração Automatizada de Vídeos Virais (IG & FB).

Integra linearmente:
  [1/5] Impeccable (Roteiro viral, copy, direção de arte e anti-slop)
  [2/5] Piper TTS Local + Auto-Editor + Mixer Auto-Ducking (Narração PT-BR, corte de silêncios e trilha sonora)
  [3/5] WhisperX / Faster-Whisper (Timestamps exatos por palavra sobre a voz limpa)
  [4/5] Manim Community + HyperFrames + Remotion (Diagramas técnicos e composição React)
  [5/5] Taste Skill + FFmpeg (QA visual WCAG/Safe Zones e encoding H.264 High yuv420p -14 LUFS)
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from rich import box
from rich.console import Console, ConsoleOptions, Group, RenderResult
from rich.live import Live
from rich.panel import Panel
from rich.progress import (
    Progress,
    ProgressColumn,
    Task,
    TaskProgressColumn,
    TextColumn,
    TimeElapsedColumn,
    TimeRemainingColumn,
)
from rich.prompt import Prompt
from rich.table import Column, Table
from rich.text import Text

from config.render_telemetry import (
    compute_dynamic_eta,
    estimate_average_render_seconds,
    format_duration_mmss,
    record_render_run,
)
from config.social_presets import SocialPreset, get_preset, list_presets
from skills.impeccable_director import generate_storyboard
from skills.taste_qa import run_taste_qa_and_export

PROJECT_ROOT = Path(__file__).resolve().parent
AUDIO_PYTHON = PROJECT_ROOT / "audio-pipeline" / ".venv" / "bin" / "python"
MANIM_PYTHON = PROJECT_ROOT / "manim-scenes" / ".venv" / "bin" / "python"
TTS_SCRIPT = PROJECT_ROOT / "audio-pipeline" / "tts_and_clean.py"
MIXER_SCRIPT = PROJECT_ROOT / "audio-pipeline" / "music_mixer.py"
WHISPER_SCRIPT = PROJECT_ROOT / "audio-pipeline" / "transcribe_words.py"
MANIM_SCRIPT = PROJECT_ROOT / "manim-scenes" / "render_diagram.py"

sys.path.insert(0, str(PROJECT_ROOT / "video-engine"))
from render_composition import render_with_remotion  # noqa: E402

console = Console(width=132 if not sys.stdout.isatty() else None)

SPINNER_FRAMES = ("⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏")


class PacmanBarColumn(ProgressColumn):
    """Barra de progresso estilo Arch Linux / Pacman com preenchimento '#' e '-'."""

    def __init__(self, bar_width: int = 18) -> None:
        super().__init__(table_column=Column(no_wrap=True, min_width=bar_width + 2))
        self.bar_width = bar_width

    def render(self, task: Task) -> Text:
        total = task.total or 100.0
        completed = min(total, max(0.0, task.completed))
        ratio = completed / total if total > 0 else 0.0
        filled = int(round(ratio * self.bar_width))
        remaining = max(0, self.bar_width - filled)

        txt = Text("[", style="bold white")
        if task.finished:
            txt.append("#" * self.bar_width, style="bold green")
        else:
            if filled > 0:
                txt.append("#" * max(0, filled - 1), style="bold cyan")
                txt.append("C" if int(time.time() * 4) % 2 == 0 else "c", style="bold yellow")
            if remaining > 0:
                txt.append("-" * remaining, style="dim white")
        txt.append("]", style="bold white")
        return txt


class DynamicPipelineLoader:
    """Painel dinâmico em tempo real com spinner animado, tempo médio estimado e ETA adaptativo."""

    def __init__(
        self,
        progress: Progress,
        task_ids: List[Any],
        prior_avg_sec: float,
        avg_source: str,
        preset: SocialPreset,
        fps: int,
        music_label: str,
    ) -> None:
        self.progress = progress
        self.task_ids = task_ids
        self.prior_avg_sec = prior_avg_sec
        self.avg_source = avg_source
        self.preset = preset
        self.fps = fps
        self.music_label = music_label
        self.start_ts = time.monotonic()
        self.current_detail = "Inicializando pipeline single-agent..."
        self.finished = False

    def set_detail(self, msg: str) -> None:
        if msg:
            self.current_detail = msg

    def mark_finished(self) -> None:
        self.finished = True
        self.current_detail = "Vídeo finalizado e validado com sucesso!"

    def _build_global_wave_bar(self, overall_pct: float, width: int = 34) -> Text:
        ratio = min(1.0, max(0.0, overall_pct / 100.0))
        filled = int(round(ratio * width))
        pulse_pos = int(time.monotonic() * 10) % max(1, width)

        bar = Text("[", style="bold white")
        for i in range(width):
            if self.finished or i < filled:
                bar.append("━", style="bold green" if self.finished else "bold cyan")
            elif i == pulse_pos and not self.finished:
                bar.append("●", style="bold yellow")
            else:
                bar.append("─", style="dim white")
        bar.append("]", style="bold white")
        return bar

    def __rich_console__(self, _console: Console, _options: ConsoleOptions) -> RenderResult:
        elapsed = time.monotonic() - self.start_ts
        completions = [float(self.progress.tasks[tid].completed) for tid in self.task_ids]

        if self.finished:
            overall_pct = 100.0
            remaining_sec = 0.0
            spinner = "✔"
            spinner_style = "bold green"
        else:
            eta_info = compute_dynamic_eta(completions, elapsed, self.prior_avg_sec)
            overall_pct = eta_info["overall_pct"]
            remaining_sec = eta_info["remaining_sec"]
            frame_idx = int(time.monotonic() * 10) % len(SPINNER_FRAMES)
            spinner = SPINNER_FRAMES[frame_idx]
            spinner_style = "bold yellow"

        header_line = Text()
        header_line.append(f" {spinner} ", style=spinner_style)
        header_line.append("GERANDO VÍDEO ", style="bold white")
        header_line.append_text(self._build_global_wave_bar(overall_pct))
        header_line.append(f" {overall_pct:5.1f}%", style="bold cyan" if not self.finished else "bold green")

        metrics_line = Text("   ")
        metrics_line.append("Tempo Médio p/ Vídeo: ", style="dim")
        metrics_line.append(f"~{format_duration_mmss(self.prior_avg_sec)}", style="bold magenta")
        metrics_line.append(f" ({self.avg_source})", style="dim")
        metrics_line.append("  •  Decorrido: ", style="dim")
        metrics_line.append(format_duration_mmss(elapsed), style="bold white")
        metrics_line.append("  •  Restante Dinâmico: ", style="dim")
        metrics_line.append(
            "00m 00s" if self.finished else f"~{format_duration_mmss(remaining_sec)}",
            style="bold green" if self.finished else "bold yellow",
        )

        status_line = Text("   ")
        status_line.append("Status ao vivo: ", style="dim")
        status_line.append(self.current_detail, style="italic cyan" if not self.finished else "bold green")
        status_line.append(f"  •  Trilha: {self.music_label}", style="dim")

        loader_panel = Panel(
            Group(header_line, metrics_line, status_line),
            title=(
                f"[bold cyan]⚡ Loading Dinâmico • {self.preset.aspect_ratio} "
                f"({self.preset.width}x{self.preset.height} @ {self.fps}fps)[/bold cyan]"
            ),
            border_style="green" if self.finished else "cyan",
            padding=(0, 1),
        )

        yield Group(loader_panel, Text(""), self.progress)


def run_isolated_step(
    python_bin: Path,
    script_path: Path,
    cli_args: List[str],
    on_progress: Callable[[float, str], None],
) -> None:
    """Executa um script em seu venv isolado capturando eventos PROGRESS:{...} em tempo real."""
    cmd = [str(python_bin), str(script_path), *cli_args]
    proc = subprocess.Popen(
        cmd,
        cwd=str(PROJECT_ROOT),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    logs: List[str] = []
    assert proc.stdout is not None
    for raw_line in proc.stdout:
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith("PROGRESS:"):
            try:
                payload = json.loads(line[len("PROGRESS:") :])
                on_progress(float(payload.get("pct", 0.0)), str(payload.get("msg", "")))
            except Exception:
                pass
        else:
            logs.append(line)

    ret = proc.wait()
    if ret != 0:
        tail = "\n".join(logs[-25:])
        raise RuntimeError(f"Erro ao executar {script_path.name} (código {ret}):\n{tail}")


def print_arch_header() -> None:
    console.print(
        "\n[bold cyan]::[/bold cyan] [bold white]VIDEO EDITOR AI — Orquestrador Single-Agent (IG & FB Viral Engine)[/bold white]"
    )
    console.print(
        "[bold cyan]::[/bold cyan] [dim]Módulos carregados:[/dim] "
        "[green]impeccable[/green]  [green]piper-tts[/green]  [green]auto-editor[/green]  "
        "[green]music-autoduck[/green]  [green]whisperx[/green]  [green]manim[/green]  "
        "[green]hyperframes[/green]  [green]remotion[/green]  [green]taste-skill[/green]\n"
    )


def interactive_select_inputs(
    topic_arg: Optional[str],
    ratio_arg: Optional[str],
    music_arg: Optional[str],
) -> tuple[str, SocialPreset, Optional[str]]:
    is_interactive = topic_arg is None and ratio_arg is None

    if not topic_arg:
        topic = Prompt.ask(
            "[bold cyan]::[/bold cyan] [bold white]Digite o tema ou contexto do vídeo[/bold white]",
            default="Como funciona o DNS na prática",
        ).strip()
    else:
        topic = topic_arg.strip()

    if not ratio_arg:
        table = Table(
            title="Perfis Oficiais de Exportação (Instagram & Facebook)",
            box=box.SIMPLE_HEAVY,
            header_style="bold cyan",
        )
        table.add_column("Opção", justify="center", style="bold yellow")
        table.add_column("Formato / Perfil", style="bold white")
        table.add_column("Proporção", justify="center", style="green")
        table.add_column("Resolução", justify="center")
        table.add_column("FPS", justify="center")
        table.add_column("Safe Zones", style="dim")

        for p in list_presets():
            sz = p.safe_zones
            sz_txt = (
                f"T:{sz.top}px B:{sz.bottom}px L/R:{sz.left}px"
                if sz.top != sz.bottom
                else f"Uniforme {sz.top}px"
            )
            fps_txt = " ou ".join(str(f) for f in p.allowed_fps)
            table.add_row(p.option_number, p.name, p.aspect_ratio, f"{p.width}x{p.height}", fps_txt, sz_txt)

        console.print(table)
        choice = Prompt.ask(
            "[bold cyan]::[/bold cyan] [bold white]Escolha a proporção desejada[/bold white]",
            choices=["1", "2", "3", "4", "9:16", "4:5", "1:1", "16:9"],
            default="1",
        )
        preset = get_preset(choice)
    else:
        preset = get_preset(ratio_arg)

    selected_music = music_arg
    if is_interactive and selected_music is None:
        music_prompt = Prompt.ask(
            "[bold cyan]::[/bold cyan] [bold white]Trilha sonora (auto, tech-lo-fi, energetic, cinematic, viral-beat, caminho ou none)[/bold white]",
            default="auto",
        ).strip()
        selected_music = None if music_prompt.lower() == "none" else music_prompt

    return topic, preset, selected_music


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Gerador CLI de vídeos virais para Instagram e Facebook."
    )
    parser.add_argument(
        "-t",
        "--topic",
        type=str,
        default=None,
        help="Tema ou contexto do vídeo (ex: 'Como funciona o DNS')",
    )
    parser.add_argument(
        "-r",
        "--ratio",
        type=str,
        default=None,
        help="Proporção desejada: 1 (9:16), 2 (4:5), 3 (1:1) ou 4 (16:9)",
    )
    parser.add_argument(
        "--fps",
        type=int,
        choices=[30, 60],
        default=None,
        help="Taxa de quadros (30 ou 60, conforme suporte do formato)",
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=None,
        help="Meta opcional de duração do roteiro em segundos",
    )
    parser.add_argument(
        "--music",
        type=str,
        default=None,
        help="Caminho de faixa (.mp3/.wav), categoria (energetic, tech-lo-fi, cinematic, viral-beat) ou 'auto'",
    )
    parser.add_argument(
        "--music-volume",
        type=float,
        default=0.15,
        help="Volume base da trilha sonora (padrão: 0.15 = 15%%)",
    )
    parser.add_argument(
        "--keep-temp",
        action="store_true",
        help="Mantém os arquivos intermediários em ./temp para inspeção",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    print_arch_header()

    topic, preset, music_choice = interactive_select_inputs(args.topic, args.ratio, args.music)
    fps = args.fps if args.fps in preset.allowed_fps else preset.default_fps
    if args.fps and args.fps not in preset.allowed_fps:
        console.print(
            f"[yellow]Aviso:[/yellow] O formato {preset.aspect_ratio} exige {preset.default_fps} FPS. Ajustado automaticamente."
        )

    target_dur_est = float(args.duration or preset.target_script_duration_sec)
    has_music_req = bool(music_choice and music_choice.strip().lower() not in ("none", "off", "sem"))
    avg_est = estimate_average_render_seconds(
        preset=preset,
        fps=fps,
        target_video_sec=target_dur_est,
        has_music=has_music_req,
    )

    run_id = uuid.uuid4().hex[:8]
    run_temp_dir = PROJECT_ROOT / "temp" / f"run_{run_id}"
    run_temp_dir.mkdir(parents=True, exist_ok=True)
    output_dir = PROJECT_ROOT / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    music_label = f"{music_choice} ({int(round(args.music_volume * 100))}%)" if has_music_req else "somente narração"
    console.print(
        f"[bold cyan]::[/bold cyan] Alvo selecionado: [bold white]{preset.name}[/bold white] "
        f"([green]{preset.width}x{preset.height} @ {fps}fps[/green])"
    )
    console.print(
        f"[bold cyan]::[/bold cyan] Tempo médio estimado de produção: "
        f"[bold magenta]~{format_duration_mmss(avg_est['average_seconds'])}[/bold magenta] "
        f"[dim]({avg_est['source']})[/dim]\n"
    )

    step_titles = [
        "[1/5] Gerando roteiro e direção de arte (Impeccable)...",
        "[2/5] Sintetizando voz e limpando silêncios (TTS + Auto-Editor)...",
        "[3/5] Extraindo timestamps de legenda por palavra (WhisperX)...",
        "[4/5] Renderizando animações e composição (Manim + HyperFrames + Remotion)...",
        "[5/5] Aplicando acabamento visual e exportando MP4 (Taste Skill + FFmpeg)...",
    ]

    progress = Progress(
        TextColumn(
            "{task.description}",
            style="bold white",
            table_column=Column(ratio=1, no_wrap=True, overflow="ellipsis", min_width=32),
        ),
        PacmanBarColumn(bar_width=18),
        TaskProgressColumn(table_column=Column(no_wrap=True, min_width=4, justify="right")),
        TimeElapsedColumn(),
        TextColumn("ETA", style="dim"),
        TimeRemainingColumn(),
        console=console,
        expand=True,
        auto_refresh=False,
    )

    tasks = [progress.add_task(title, total=100.0, start=False) for title in step_titles]
    loader_view = DynamicPipelineLoader(
        progress=progress,
        task_ids=tasks,
        prior_avg_sec=avg_est["average_seconds"],
        avg_source=avg_est["source"],
        preset=preset,
        fps=fps,
        music_label=music_label,
    )

    pipeline_start_ts = time.monotonic()
    refresh_hz = 8 if sys.stdout.isatty() else 2

    try:
        with Live(loader_view, console=console, refresh_per_second=refresh_hz):
            # ------------------------------------------------------------------
            # ETAPA 1/5: IMPECCABLE DIRECTOR
            # ------------------------------------------------------------------
            progress.start_task(tasks[0])

            def _on_step1(pct: float, msg: str) -> None:
                progress.update(tasks[0], completed=pct)
                loader_view.set_detail(msg)

            storyboard_path = run_temp_dir / "storyboard.json"
            storyboard = generate_storyboard(
                topic=topic,
                preset=preset,
                fps=fps,
                output_json_path=storyboard_path,
                duration_override=args.duration,
                on_progress=_on_step1,
            )
            progress.update(tasks[0], completed=100.0)

            # ------------------------------------------------------------------
            # ETAPA 2/5: TTS LOCAL + AUTO-EDITOR + MIXAGEM AUTO-DUCKING
            # ------------------------------------------------------------------
            progress.start_task(tasks[1])
            audio_dir = run_temp_dir / "audio"

            def _on_tts(pct: float, msg: str) -> None:
                progress.update(tasks[1], completed=pct * 0.68)
                loader_view.set_detail(msg)

            run_isolated_step(
                python_bin=AUDIO_PYTHON,
                script_path=TTS_SCRIPT,
                cli_args=["--storyboard", str(storyboard_path), "--out-dir", str(audio_dir)],
                on_progress=_on_tts,
            )

            timings_path = audio_dir / "beat_timings.json"
            timings_data = json.loads(timings_path.read_text(encoding="utf-8"))
            clean_voice_wav = Path(timings_data["audio_path"])

            # Atualiza descrição da Etapa 2 para refletir a mixagem da trilha com auto-ducking
            progress.update(
                tasks[1],
                description="[2/5] Mixando trilha sonora com auto-ducking...",
                completed=70.0,
            )
            loader_view.set_detail("Mixando trilha sonora com auto-ducking...")

            mixed_audio_wav = audio_dir / "audio_master_mixed.wav"
            music_report_path = audio_dir / "music_report.json"

            mixer_args = [
                "--voice",
                str(clean_voice_wav),
                "--storyboard",
                str(storyboard_path),
                "--music-volume",
                str(args.music_volume),
                "--out",
                str(mixed_audio_wav),
                "--report",
                str(music_report_path),
            ]
            if music_choice:
                mixer_args.extend(["--music", music_choice])

            def _on_mix(pct: float, msg: str) -> None:
                progress.update(tasks[1], completed=70.0 + pct * 0.30)
                loader_view.set_detail(msg)

            run_isolated_step(
                python_bin=AUDIO_PYTHON,
                script_path=MIXER_SCRIPT,
                cli_args=mixer_args,
                on_progress=_on_mix,
            )
            music_report: Dict[str, Any] = json.loads(music_report_path.read_text(encoding="utf-8"))
            if music_report.get("mixed"):
                loader_view.music_label = (
                    f"{music_report['track_name']} ({int(round(args.music_volume * 100))}% auto-duck)"
                )
            else:
                loader_view.music_label = "fallback somente narração"

            progress.update(tasks[1], completed=100.0)

            # ------------------------------------------------------------------
            # ETAPA 3/5: WHISPERX WORD TIMESTAMPS (sobre a voz pura!)
            # ------------------------------------------------------------------
            progress.start_task(tasks[2])
            captions_path = run_temp_dir / "captions.json"

            def _on_whisper(pct: float, msg: str) -> None:
                progress.update(tasks[2], completed=pct)
                loader_view.set_detail(msg)

            run_isolated_step(
                python_bin=AUDIO_PYTHON,
                script_path=WHISPER_SCRIPT,
                cli_args=[
                    "--audio",
                    str(clean_voice_wav),
                    "--timings",
                    str(timings_path),
                    "--out",
                    str(captions_path),
                ],
                on_progress=_on_whisper,
            )
            progress.update(tasks[2], completed=100.0)
            captions = json.loads(captions_path.read_text(encoding="utf-8"))

            # ------------------------------------------------------------------
            # ETAPA 4/5: MANIM + HYPERFRAMES + REMOTION
            # ------------------------------------------------------------------
            progress.start_task(tasks[3])
            manim_beat = next(
                (b for b in timings_data["beats"] if b.get("visual_type") == "manim_diagram"),
                timings_data["beats"][min(2, len(timings_data["beats"]) - 1)],
            )
            manim_mp4_path = run_temp_dir / "manim" / "diagram.mp4"

            def _on_manim(pct: float, msg: str) -> None:
                progress.update(tasks[3], completed=pct * 0.35)
                loader_view.set_detail(msg)

            run_isolated_step(
                python_bin=MANIM_PYTHON,
                script_path=MANIM_SCRIPT,
                cli_args=[
                    "--storyboard",
                    str(storyboard_path),
                    "--duration",
                    str(manim_beat["durationSec"]),
                    "--out",
                    str(manim_mp4_path),
                ],
                on_progress=_on_manim,
            )

            raw_composed_mp4 = run_temp_dir / "composed_remotion.mp4"

            def _on_remotion(pct: float, msg: str) -> None:
                progress.update(tasks[3], completed=35.0 + pct * 0.65)
                loader_view.set_detail(msg)

            render_with_remotion(
                run_id=run_id,
                storyboard=storyboard,
                timings_data=timings_data,
                captions=captions,
                audio_wav=mixed_audio_wav,
                manim_mp4=manim_mp4_path,
                output_mp4=raw_composed_mp4,
                temp_dir=run_temp_dir,
                on_progress=_on_remotion,
            )
            progress.update(tasks[3], completed=100.0)

            # ------------------------------------------------------------------
            # ETAPA 5/5: TASTE SKILL QA + FFMPEG EXPORT
            # ------------------------------------------------------------------
            progress.start_task(tasks[4])
            timestamp_str = dt.datetime.now().strftime("%Y-%m-%d_%H-%M")
            final_filename = f"{timestamp_str}_{storyboard['slug']}_{preset.file_slug}.mp4"
            final_output_path = output_dir / final_filename

            def _on_qa(pct: float, msg: str) -> None:
                progress.update(tasks[4], completed=pct)
                loader_view.set_detail(msg)

            qa_report = run_taste_qa_and_export(
                raw_composed_video=raw_composed_mp4,
                storyboard=storyboard,
                preset=preset,
                fps=fps,
                temp_dir=run_temp_dir,
                final_output_path=final_output_path,
                on_progress=_on_qa,
            )
            progress.update(tasks[4], completed=100.0)
            loader_view.mark_finished()

        total_elapsed = time.monotonic() - pipeline_start_ts
        streams = qa_report["export_streams"]
        record_render_run(
            aspect_ratio=preset.aspect_ratio,
            fps=fps,
            video_duration_sec=float(streams["duration_sec"]),
            elapsed_render_sec=total_elapsed,
            mixed_music=bool(music_report.get("mixed")),
        )

        summary = Table.grid(padding=(0, 2))
        summary.add_column(style="bold cyan")
        summary.add_column(style="white")
        summary.add_row("Arquivo Exportado:", f"[bold green]{final_output_path}[/bold green]")
        summary.add_row(
            "Vídeo / Perfil:",
            f"{streams['width']}x{streams['height']} ({preset.aspect_ratio}) • "
            f"{streams['video_codec'].upper()} {streams['profile']} • {streams['pix_fmt']} • {fps} FPS",
        )
        summary.add_row(
            "Áudio / Loudness:",
            f"{streams['audio_codec'].upper()} • {streams['sample_rate']} Hz • "
            f"{streams['channels']} canais (Estéreo) • -14 LUFS",
        )
        if music_report.get("mixed"):
            summary.add_row(
                "Trilha Sonora:",
                f"[green]{music_report['track_name']}[/green] (cat: {music_report.get('category')}, "
                f"vol: {music_report['music_volume']}, fade-in {music_report['fade_in_sec']}s / "
                f"fade-out {music_report['fade_out_sec']}s, auto-ducking ativo)",
            )
        else:
            summary.add_row("Trilha Sonora:", f"[dim]{music_report['reason']}[/dim]")

        summary.add_row(
            "Duração / Tempo Real:",
            f"{streams['duration_sec']}s ({streams['size_mb']} MB) • "
            f"Renderizado em {format_duration_mmss(total_elapsed)} ({len(captions)} palavras)",
        )
        summary.add_row(
            "Auditoria Taste QA:",
            f"Contraste WCAG {qa_report['wcag_ink_contrast']}:1 • "
            f"Frame 0 Ativo: {'SIM' if qa_report['frame0_audit']['non_blank_frame'] else 'VERIFICAR'} • "
            f"Conformidade IG/FB: {'APROVADO' if qa_report['spec_compliant'] else 'REVISAR'}",
        )

        console.print()
        console.print(
            Panel(
                summary,
                title="[bold green]✔ Pipeline Finalizado com Sucesso[/bold green]",
                border_style="green",
                expand=False,
            )
        )
        return 0
    finally:
        if not args.keep_temp and run_temp_dir.exists():
            shutil.rmtree(run_temp_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
