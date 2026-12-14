#!/usr/bin/env python3
"""Aplicação CLI Orquestradora Single-Agent para Geração Automatizada de Vídeos Virais (IG & FB).

Integra linearmente:
  [1/5] Impeccable + StoryboardPlan v1.0.0 (Roteiro, templates IG/FB, referências locais e anti-slop)
  [2/5] Piper TTS Local + Auto-Editor + Mixer Auto-Ducking (Narração PT-BR, corte de silêncios e trilha sonora)
  [3/5] WhisperX / Faster-Whisper (Timestamps exatos por palavra sobre a voz limpa)
  [4/5] Manim Community + Scene IR v1.0.0 + Remotion (Validação IR, diagramas técnicos e composição React)
  [5/5] Taste Skill + FFmpeg (QA visual multi-frame WCAG/Safe Zones e encoding H.264 High yuv420p -14 LUFS)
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
from skills.impeccable_director import SCRIPT_TEMPLATES, generate_storyboard
from skills.taste_qa import run_taste_qa_and_export
from video_pipeline.reference_analyzer import AnalyzedReference, analyze_references
from video_pipeline.scene_ir.models import SceneIRDocument
from video_pipeline.storyboard_models import StoryboardPlan
from video_pipeline.structural_review import review_storyboard_and_scene_ir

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
        "[green]impeccable[/green]  [green]storyboard-plan[/green]  [green]scene-ir[/green]  "
        "[green]piper-tts[/green]  [green]auto-editor[/green]  [green]music-autoduck[/green]  "
        "[green]whisperx[/green]  [green]manim[/green]  [green]remotion[/green]  [green]taste-skill[/green]\n"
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


def _write_result_json(result_path: Optional[Path], payload: Dict[str, Any]) -> None:
    if result_path is None:
        return
    resolved = result_path.expanduser().resolve()
    resolved.parent.mkdir(parents=True, exist_ok=True)
    resolved.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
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
        "--brief",
        type=Path,
        default=None,
        help="Arquivo JSON com público, objetivo, template, referências, pontos-chave e CTA",
    )
    parser.add_argument(
        "--template",
        choices=SCRIPT_TEMPLATES,
        default=None,
        help=(
            "Estrutura do roteiro (educational, listicle, myth_busting, "
            "product_promo, before_after ou commercial_showcase)"
        ),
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
        "--plan-only",
        action="store_true",
        help="Gera e valida apenas o StoryboardPlan v1.0.0 e a revisão estrutural em ./temp sem renderizar",
    )
    parser.add_argument(
        "--keep-temp",
        action="store_true",
        help="Mantém os arquivos intermediários em ./temp para inspeção",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Caminho explícito opcional para o arquivo .mp4 final exportado",
    )
    parser.add_argument(
        "--result-json",
        type=Path,
        default=None,
        help="Caminho opcional para salvar metadados estruturados da execução em JSON (integração multi-agente)",
    )
    return parser.parse_args(argv)


def load_video_brief(path: Optional[Path]) -> Dict[str, Any]:
    if path is None:
        return {}

    try:
        brief = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Não foi possível ler o briefing JSON '{path}': {exc}") from exc

    if not isinstance(brief, dict):
        raise ValueError("O briefing deve ser um objeto JSON.")

    allowed_fields = {
        "topic",
        "ratio",
        "duration_sec",
        "template",
        "theme_ref",
        "platform",
        "audience",
        "objective",
        "tone",
        "key_points",
        "proof_points",
        "benefits",
        "before_points",
        "after_points",
        "cta",
        "cta_button",
        "myth",
        "correction",
        "product",
        "brand_colors",
        "references",
        "requested_assets",
        "enable_multimodal_analysis",
    }
    unknown_fields = sorted(set(brief) - allowed_fields)
    if unknown_fields:
        raise ValueError(f"Campos desconhecidos no briefing: {', '.join(unknown_fields)}.")
    if not isinstance(brief.get("topic"), str) or not brief["topic"].strip():
        raise ValueError("O briefing deve incluir 'topic' como texto não vazio.")

    string_fields = (
        "topic",
        "ratio",
        "template",
        "theme_ref",
        "platform",
        "objective",
        "audience",
        "tone",
        "cta",
        "cta_button",
        "myth",
        "correction",
        "product",
    )
    for field in string_fields:
        value = brief.get(field)
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise ValueError(f"O campo '{field}' deve ser um texto não vazio.")

    list_fields = (
        "key_points",
        "proof_points",
        "benefits",
        "before_points",
        "after_points",
        "brand_colors",
        "requested_assets",
    )
    for field in list_fields:
        value = brief.get(field)
        if value is not None and (
            not isinstance(value, list)
            or any(not isinstance(item, str) or not item.strip() for item in value)
        ):
            raise ValueError(f"O campo '{field}' deve ser uma lista de textos não vazios.")

    refs = brief.get("references")
    if refs is not None:
        if not isinstance(refs, list) or any(not isinstance(item, dict) for item in refs):
            raise ValueError("O campo 'references' deve ser uma lista de objetos JSON.")

    enable_mm = brief.get("enable_multimodal_analysis")
    if enable_mm is not None and not isinstance(enable_mm, bool):
        raise ValueError("O campo 'enable_multimodal_analysis' deve ser booleano.")

    duration = brief.get("duration_sec")
    if duration is not None and (not isinstance(duration, int) or isinstance(duration, bool) or duration <= 0):
        raise ValueError("O campo 'duration_sec' deve ser um inteiro positivo.")

    brief_template = brief.get("template")
    if brief_template and brief_template not in SCRIPT_TEMPLATES:
        raise ValueError(f"Template inválido '{brief_template}'. Escolha entre: {', '.join(SCRIPT_TEMPLATES)}.")

    return brief


def main(argv: Optional[List[str]] = None) -> int:
    args = parse_args(argv)
    print_arch_header()

    try:
        brief = load_video_brief(args.brief)
    except ValueError as exc:
        console.print(f"[bold red]Briefing inválido:[/bold red] {exc}")
        return 2

    topic_arg = args.topic or brief.get("topic")
    ratio_arg = args.ratio or brief.get("ratio")
    duration_override = args.duration or brief.get("duration_sec")
    template = args.template or brief.get("template", "educational")

    if template == "myth_busting" and (
        not brief.get("myth") or not (brief.get("correction") or brief.get("key_points"))
    ):
        console.print("[bold red]Briefing inválido:[/bold red] myth_busting exige 'myth' e 'correction' ou 'key_points'.")
        return 2
    if template == "product_promo" and (
        not brief.get("product") or not (brief.get("benefits") or brief.get("key_points") or brief.get("objective"))
    ):
        console.print(
            "[bold red]Briefing inválido:[/bold red] product_promo exige 'product' e um benefício ou objetivo."
        )
        return 2

    topic, preset, music_choice = interactive_select_inputs(topic_arg, ratio_arg, args.music)
    effective_brief = dict(brief)
    if effective_brief:
        effective_brief["topic"] = topic
        effective_brief["ratio"] = preset.aspect_ratio
        if duration_override is not None:
            effective_brief["duration_sec"] = duration_override

    fps = args.fps if args.fps in preset.allowed_fps else preset.default_fps
    if args.fps and args.fps not in preset.allowed_fps:
        console.print(
            f"[yellow]Aviso:[/yellow] O formato {preset.aspect_ratio} exige {preset.default_fps} FPS. Ajustado automaticamente."
        )

    run_id = uuid.uuid4().hex[:8]
    run_temp_dir = PROJECT_ROOT / "temp" / f"run_{run_id}"
    run_temp_dir.mkdir(parents=True, exist_ok=True)
    output_dir = PROJECT_ROOT / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    analyzed_refs: List[AnalyzedReference] = []
    if effective_brief.get("references"):
        brief_base_dir = args.brief.resolve().parent if args.brief else PROJECT_ROOT
        try:
            analyzed_refs = analyze_references(
                raw_references=effective_brief["references"],
                base_dir=brief_base_dir,
                enable_multimodal=bool(effective_brief.get("enable_multimodal_analysis", False)),
                sample_video_dir=run_temp_dir / "ref_samples",
            )
        except (ValueError, FileNotFoundError) as exc:
            console.print(f"[bold red]Erro em referências locais:[/bold red] {exc}")
            if not args.keep_temp:
                shutil.rmtree(run_temp_dir, ignore_errors=True)
            return 2

    if args.plan_only:
        storyboard_path = run_temp_dir / "storyboard.json"
        storyboard = generate_storyboard(
            topic=topic,
            preset=preset,
            fps=fps,
            output_json_path=storyboard_path,
            duration_override=duration_override,
            brief=effective_brief,
            template=template,
            references=analyzed_refs,
        )
        plan = StoryboardPlan.from_dict(storyboard["storyboard_plan"])
        review = review_storyboard_and_scene_ir(
            plan=plan,
            preset=preset,
            allow_extended_duration=duration_override is not None,
        )
        review_path = run_temp_dir / "structural_review.json"
        review_path.write_text(json.dumps(review, ensure_ascii=False, indent=2), encoding="utf-8")
        _write_result_json(
            args.result_json,
            {
                "mode": "plan_only",
                "status": "completed" if review["passed"] else "review_required",
                "passed": bool(review["passed"]),
                "topic": topic,
                "slug": storyboard["slug"],
                "template": template,
                "aspect_ratio": preset.aspect_ratio,
                "width": preset.width,
                "height": preset.height,
                "fps": fps,
                "storyboard_schema_version": plan.schema_version,
                "scene_count": len(plan.scenes),
                "unique_templates": list(review["scene_diversity"]["unique_templates"]),
                "effective_duration_sec": review["runtime"]["effective_duration_sec"],
                "storyboard_plan_path": str(run_temp_dir / "storyboard_plan.json") if args.keep_temp else None,
                "structural_review": review,
            },
        )
        if not args.keep_temp and run_temp_dir.exists():
            shutil.rmtree(run_temp_dir, ignore_errors=True)
        console.print(
            Panel(
                f"[bold green]StoryboardPlan v{plan.schema_version} validado![/bold green]\n"
                f"Arquivo: [cyan]{run_temp_dir / 'storyboard_plan.json'}[/cyan]\n"
                f"Cenas: {len(plan.scenes)} • Templates únicos: {review['scene_diversity']['unique_count']} "
                f"({', '.join(review['scene_diversity']['unique_templates'])})\n"
                f"Duração planejada: ~{review['runtime']['effective_duration_sec']}s • "
                f"Revisão estrutural: {'APROVADO' if review['passed'] else 'REVISAR'}",
                title="[bold cyan]Planejamento Concluído (--plan-only)[/bold cyan]",
                border_style="green" if review["passed"] else "yellow",
            )
        )
        return 0 if review["passed"] else 1

    target_dur_est = float(duration_override or preset.target_script_duration_sec)
    has_music_req = bool(music_choice and music_choice.strip().lower() not in ("none", "off", "sem"))
    avg_est = estimate_average_render_seconds(
        preset=preset,
        fps=fps,
        target_video_sec=target_dur_est,
        has_music=has_music_req,
    )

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
        "[1/5] Gerando StoryboardPlan v1.0.0 e direção de arte (Impeccable)...",
        "[2/5] Sintetizando voz e limpando silêncios (TTS + Auto-Editor)...",
        "[3/5] Extraindo timestamps de legenda por palavra (WhisperX)...",
        "[4/5] Compilando Scene IR v1.0.0 e renderizando (Manim + Remotion)...",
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
            # ETAPA 1/5: IMPECCABLE DIRECTOR + STORYBOARD PLAN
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
                duration_override=duration_override,
                brief=effective_brief,
                template=template,
                references=analyzed_refs,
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
            # ETAPA 4/5: MANIM + SCENE IR v1.0.0 + REMOTION
            # ------------------------------------------------------------------
            progress.start_task(tasks[3])
            manim_beat = next(
                (b for b in timings_data["beats"] if b.get("visual_type") == "manim_diagram"),
                None,
            )
            manim_mp4_path: Optional[Path] = None

            if manim_beat is not None:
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
            else:
                progress.update(tasks[3], completed=35.0)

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
                references=analyzed_refs,
                on_progress=_on_remotion,
            )
            progress.update(tasks[3], completed=100.0)

            # Revisão estrutural sobre o Scene IR compilado
            scene_ir_doc = SceneIRDocument.from_dict(
                json.loads((run_temp_dir / "scene_ir.json").read_text(encoding="utf-8"))
            )
            plan_obj = StoryboardPlan.from_dict(storyboard["storyboard_plan"])
            structural_report = review_storyboard_and_scene_ir(
                plan=plan_obj,
                preset=preset,
                scene_ir=scene_ir_doc,
                allow_extended_duration=duration_override is not None,
            )
            (run_temp_dir / "structural_review.json").write_text(
                json.dumps(structural_report, ensure_ascii=False, indent=2),
                encoding="utf-8",
            )

            # ------------------------------------------------------------------
            # ETAPA 5/5: TASTE SKILL QA + FFMPEG EXPORT
            # ------------------------------------------------------------------
            progress.start_task(tasks[4])
            timestamp_str = dt.datetime.now().strftime("%Y-%m-%d_%H-%M")
            final_filename = f"{timestamp_str}_{storyboard['slug']}_{preset.file_slug}.mp4"
            if args.output is not None:
                final_output_path = args.output.expanduser().resolve()
                final_output_path.parent.mkdir(parents=True, exist_ok=True)
            else:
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
        _write_result_json(
            args.result_json,
            {
                "mode": "render",
                "status": "completed",
                "output_path": str(final_output_path.resolve()),
                "topic": topic,
                "slug": storyboard["slug"],
                "template": template,
                "aspect_ratio": preset.aspect_ratio,
                "width": int(streams["width"]),
                "height": int(streams["height"]),
                "fps": fps,
                "duration_sec": float(streams["duration_sec"]),
                "size_mb": float(streams["size_mb"]),
                "video_codec": str(streams["video_codec"]),
                "video_profile": str(streams.get("profile", "")),
                "pix_fmt": str(streams.get("pix_fmt", "")),
                "audio_codec": str(streams["audio_codec"]),
                "sample_rate": int(streams["sample_rate"]),
                "channels": int(streams["channels"]),
                "scene_ir_version": scene_ir_doc.schema_version,
                "total_frames": scene_ir_doc.total_frames,
                "scene_count": len(scene_ir_doc.scenes),
                "unique_templates": list(structural_report["scene_diversity"]["unique_templates"]),
                "word_count": len(captions),
                "elapsed_render_sec": round(total_elapsed, 2),
                "structural_review_passed": bool(structural_report["passed"]),
                "spec_compliant": bool(qa_report["spec_compliant"]),
                "wcag_ink_contrast": qa_report["wcag_ink_contrast"],
                "all_sampled_frames_visible": bool(qa_report["all_sampled_frames_visible"]),
                "music": music_report,
            },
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
        summary.add_row(
            "Scene IR / Templates:",
            f"Scene IR v{scene_ir_doc.schema_version} ({scene_ir_doc.total_frames} quadros, "
            f"{len(scene_ir_doc.scenes)} cenas, "
            f"{structural_report['scene_diversity']['unique_count']} templates distintos)",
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
            f"Frames Ativos: {'SIM' if qa_report['all_sampled_frames_visible'] else 'VERIFICAR'} • "
            f"Revisão IR: {'OK' if structural_report['passed'] else 'REVISAR'} • "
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
