#!/usr/bin/env python3
"""Etapa [4/5 - Parte A] Gerador Dinâmico de Animações Conceituais em Manim Community.

Executa no ambiente isolado ./manim-scenes/.venv/bin/python.
Renderiza um diagrama técnico de alta densidade que preenche perfeitamente o palco
visual do Remotion sem barras pretas laterais (seamless surface background).
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict

MANIM_DIR = Path(__file__).resolve().parent
MANIM_BIN = MANIM_DIR / ".venv" / "bin" / "manim"


def emit_progress(pct: float, msg: str) -> None:
    print(f"PROGRESS:{json.dumps({'pct': round(pct, 1), 'msg': msg}, ensure_ascii=False)}", flush=True)


SCENE_TEMPLATE = '''from manim import *
import json

SPEC = json.loads(r"""__SPEC_JSON__""")

config.pixel_width = SPEC["pixel_width"]
config.pixel_height = SPEC["pixel_height"]
config.frame_rate = SPEC["fps"]
config.frame_width = SPEC["frame_width"]
config.frame_height = SPEC["frame_height"]
config.background_color = SPEC["background_color"]


class DynamicConceptFlow(Scene):
    def construct(self):
        nodes_text = SPEC["nodes"][:4]
        subs_text = SPEC["subtitles"][:4]
        accent = SPEC["accent_color"]
        secondary = SPEC["secondary_color"]
        ink = SPEC["text_color"]
        total_dur = max(3.0, float(SPEC["duration_sec"]))

        title = Text(
            SPEC["title"][:40],
            font="Sans",
            weight=BOLD,
            color=ink,
            font_size=34,
        )
        underline = Line(LEFT * 2.6, RIGHT * 2.6, color=accent, stroke_width=5)
        header = VGroup(title, underline).arrange(DOWN, buff=0.16)
        header.to_edge(UP, buff=0.45)

        # Layout 2x2 serpenteado (01 -> 02 -> 03 -> 04) que preenche 100% da área útil
        cards = VGroup()
        box_w = 4.6
        box_h = 2.25
        for idx, (label, sub) in enumerate(zip(nodes_text, subs_text)):
            stroke_col = accent if idx % 2 == 0 else secondary
            rect = RoundedRectangle(
                corner_radius=0.24,
                width=box_w,
                height=box_h,
                fill_color="#0B0F14",
                fill_opacity=0.95,
                stroke_color=stroke_col,
                stroke_width=4.0,
            )
            badge = Text(
                f"ETAPA 0{idx + 1}",
                font="Monospace",
                weight=BOLD,
                color=stroke_col,
                font_size=20,
            )
            main_lbl = Text(label[:20], font="Sans", weight=BOLD, color=ink, font_size=28)
            sub_lbl = Text(sub[:24], font="Sans", color="#9AA8B8", font_size=20)

            inner = VGroup(badge, main_lbl, sub_lbl).arrange(DOWN, buff=0.16)
            if inner.width > box_w * 0.86:
                inner.scale_to_fit_width(box_w * 0.86)
            inner.move_to(rect.get_center())
            cards.add(VGroup(rect, inner))

        row_top = VGroup(cards[0], cards[1]).arrange(RIGHT, buff=1.15)
        # Serpenteia 01 -> 02 (topo), depois desce para 03 (direita) -> 04 (esquerda) ou 03 (esq) -> 04 (dir)
        row_bot = VGroup(cards[2], cards[3]).arrange(RIGHT, buff=1.15)
        grid = VGroup(row_top, row_bot).arrange(DOWN, buff=0.95)
        grid.next_to(header, DOWN, buff=0.55)

        arr1 = Arrow(cards[0].get_right(), cards[1].get_left(), buff=0.12, color=secondary, stroke_width=5)
        arr2 = Arrow(cards[1].get_bottom(), cards[2].get_top(), buff=0.14, color=accent, stroke_width=5)
        arr3 = Arrow(cards[2].get_right(), cards[3].get_left(), buff=0.12, color=secondary, stroke_width=5)
        arrows = VGroup(arr1, arr2, arr3)

        # Já inicia com estrutura visível e anima entrada rápida em 0.45s
        self.add(header)
        self.play(
            LaggedStart(*[FadeIn(c, scale=0.92) for c in cards], lag_ratio=0.12),
            LaggedStart(*[GrowArrow(a) for a in arrows], lag_ratio=0.18),
            run_time=0.55,
        )

        remaining = max(1.5, total_dur - 0.55)
        step_t = remaining / max(1, len(cards))
        packet = Dot(radius=0.12, color="#FFD166")
        anchor0 = cards[0][0].get_corner(UR) + LEFT * 0.35 + DOWN * 0.32
        packet_glow = Circle(radius=0.22, color=accent, stroke_width=3).move_to(anchor0)
        packet.move_to(anchor0)
        pulse_group = VGroup(packet_glow, packet)

        for idx, card in enumerate(cards):
            target_anchor = card[0].get_corner(UR) + LEFT * 0.35 + DOWN * 0.32
            highlight = SurroundingRectangle(
                card[0],
                color="#FFD166",
                buff=0.10,
                corner_radius=0.28,
                stroke_width=5,
            )
            if idx == 0:
                self.play(Create(highlight), FadeIn(pulse_group, scale=1.3), run_time=step_t * 0.45)
            else:
                self.play(
                    pulse_group.animate.move_to(target_anchor),
                    Create(highlight),
                    run_time=step_t * 0.45,
                )
            self.wait(max(0.08, step_t * 0.35))
            self.play(FadeOut(highlight), run_time=step_t * 0.20)
'''


def main() -> int:
    parser = argparse.ArgumentParser(description="Renderizador dinâmico Manim Community")
    parser.add_argument("--storyboard", required=True, type=Path)
    parser.add_argument("--duration", required=True, type=float)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    storyboard: Dict[str, Any] = json.loads(args.storyboard.read_text(encoding="utf-8"))
    preset = storyboard["preset"]
    manim_spec = storyboard["manim_spec"]

    # Proporção exata do card de palco do Remotion (~6:5 em 9:16/4:5/16:9, ~16:10 em 1:1)
    if preset["aspect_ratio"] == "1:1":
        pw, ph = 960, 600
        fw, fh = 12.8, 8.0
    else:
        pw, ph = 960, 800
        fw, fh = 12.0, 10.0

    render_spec = {
        "title": manim_spec["title"],
        "nodes": manim_spec["nodes"],
        "subtitles": manim_spec["subtitles"],
        "background_color": manim_spec["background_color"],
        "accent_color": manim_spec["accent_color"],
        "secondary_color": manim_spec["secondary_color"],
        "text_color": manim_spec["text_color"],
        "pixel_width": pw,
        "pixel_height": ph,
        "frame_width": fw,
        "frame_height": fh,
        "fps": int(preset["fps"]),
        "duration_sec": round(args.duration, 2),
    }

    emit_progress(10.0, f"Gerando cena Manim Community ({pw}x{ph} @ {preset['fps']}fps)...")

    with tempfile.TemporaryDirectory(prefix="manim_build_") as tmp_str:
        tmp_dir = Path(tmp_str)
        scene_py = tmp_dir / "dynamic_scene.py"
        code = SCENE_TEMPLATE.replace("__SPEC_JSON__", json.dumps(render_spec, ensure_ascii=False))
        scene_py.write_text(code, encoding="utf-8")

        cmd = [
            str(MANIM_BIN),
            "render",
            "-v",
            "WARNING",
            "--disable_caching",
            "--media_dir",
            str(tmp_dir / "media"),
            "-o",
            "diagram.mp4",
            str(scene_py),
            "DynamicConceptFlow",
        ]
        emit_progress(35.0, "Renderizando diagrama vetorial no Manim (Cairo/Pango)...")
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

        rendered_candidates = list((tmp_dir / "media").rglob("diagram.mp4"))
        if not rendered_candidates:
            raise RuntimeError("Manim não produziu o arquivo diagram.mp4 esperado.")

        args.out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(rendered_candidates[0], args.out)

    emit_progress(100.0, "Diagrama animado Manim concluído.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
