"""Utilitários determinísticos de conversão temporal (segundos <-> frames) e espacial (normalizado <-> px).

Política oficial de arredondamento e intervalos:
- Todos os intervalos temporais usam convenção semiaberta `[start_frame, end_frame)` com inteiros `>= 0` e `end_frame > start_frame`.
- `seconds_to_frames(seconds, fps)` usa arredondamento simétrico `int(math.floor(seconds * fps + 0.5))` para marcas pontuais.
- Para duração total da composição, `duration_seconds_to_total_frames(seconds, fps)` usa `max(1, math.ceil(seconds * fps))` (paridade com `Root.tsx` `calculateMetadata`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Sequence, Tuple


def validate_fps(fps: int) -> None:
    if not isinstance(fps, int) or isinstance(fps, bool) or fps <= 0:
        raise ValueError(f"FPS deve ser um inteiro positivo, recebido: {fps!r}")


def seconds_to_frames(seconds: float, fps: int) -> int:
    """Converte um instante em segundos para frame inteiro determinístico (>= 0)."""
    validate_fps(fps)
    if seconds < 0:
        raise ValueError(f"Instante em segundos não pode ser negativo: {seconds}")
    return int(math.floor(float(seconds) * fps + 0.5))


def duration_seconds_to_total_frames(duration_sec: float, fps: int, min_seconds: float = 0.0) -> int:
    """Converte duração total em segundos para contagem total de quadros usando teto determinístico."""
    validate_fps(fps)
    if duration_sec <= 0:
        raise ValueError(f"Duração total deve ser positiva: {duration_sec}")
    effective_sec = max(float(min_seconds), float(duration_sec))
    # Evita artefato de ponto flutuante (ex: 18.6 * 30 = 558.0000000000001)
    exact = round(effective_sec * fps, 6)
    return max(1, int(math.ceil(exact)))


def frames_to_seconds(frames: int, fps: int) -> float:
    """Converte quantidade de quadros inteiros para segundos."""
    validate_fps(fps)
    if not isinstance(frames, int) or isinstance(frames, bool) or frames < 0:
        raise ValueError(f"Frames deve ser inteiro >= 0, recebido: {frames!r}")
    return round(frames / float(fps), 6)


@dataclass(frozen=True)
class FrameInterval:
    """Intervalo semiaberto `[start_frame, end_frame)`."""

    start_frame: int
    end_frame: int

    def __post_init__(self) -> None:
        if (
            not isinstance(self.start_frame, int)
            or isinstance(self.start_frame, bool)
            or not isinstance(self.end_frame, int)
            or isinstance(self.end_frame, bool)
        ):
            raise ValueError("FrameInterval exige inteiros para start_frame e end_frame.")
        if self.start_frame < 0:
            raise ValueError(f"start_frame deve ser >= 0 (recebido {self.start_frame}).")
        if self.end_frame <= self.start_frame:
            raise ValueError(
                f"Intervalo inválido [{self.start_frame}, {self.end_frame}): end_frame deve ser > start_frame."
            )

    @property
    def duration_frames(self) -> int:
        return self.end_frame - self.start_frame

    def contains(self, frame: int) -> bool:
        return self.start_frame <= frame < self.end_frame

    def overlaps(self, other: "FrameInterval") -> bool:
        return self.start_frame < other.end_frame and other.start_frame < self.end_frame

    def is_within(self, outer: "FrameInterval") -> bool:
        return outer.start_frame <= self.start_frame and self.end_frame <= outer.end_frame


def find_overlapping_intervals(intervals: Sequence[FrameInterval]) -> List[Tuple[int, int]]:
    """Retorna pares de índices `(i, j)` que possuem sobreposição em intervalos semiabertos."""
    overlaps: List[Tuple[int, int]] = []
    for i in range(len(intervals)):
        for j in range(i + 1, len(intervals)):
            if intervals[i].overlaps(intervals[j]):
                overlaps.append((i, j))
    return overlaps


def build_contiguous_scene_intervals(
    timed_beats: Sequence[Dict[str, object]],
    total_duration_sec: float,
    fps: int,
) -> Tuple[int, List[FrameInterval]]:
    """Constrói intervalos `[start_frame, end_frame)` contíguos e sem lacunas a partir dos tempos pós-TTS.

    Preserva paridade exata com a regra histórica de `ViralComposition.tsx`:
    - `total_frames = max(fps * 2, ceil(total_duration_sec * fps))` quando `total_duration_sec >= 2`,
      ou `duration_seconds_to_total_frames(total_duration_sec, fps)`.
    - Cada beat inicia em `seconds_to_frames(startSec, fps)` (ajustado para contiguidade se houver empate de arredondamento)
      e o último beat encerra exatamente em `total_frames`.
    """
    validate_fps(fps)
    if not timed_beats:
        raise ValueError("É necessário ao menos um beat temporizado para construir a timeline.")

    total_frames = duration_seconds_to_total_frames(total_duration_sec, fps, min_seconds=2.0)
    intervals: List[FrameInterval] = []
    n = len(timed_beats)

    cursor = 0
    for idx, beat in enumerate(timed_beats):
        raw_start = float(beat.get("startSec", 0.0))  # type: ignore[arg-type]
        raw_end = float(beat.get("endSec", total_duration_sec))  # type: ignore[arg-type]

        start_f = 0 if idx == 0 else max(cursor, seconds_to_frames(raw_start, fps))
        # Reserva no mínimo 1 frame para cada cena subsequente
        max_allowed_start = max(0, total_frames - (n - idx))
        start_f = min(start_f, max_allowed_start)

        if idx == n - 1:
            end_f = total_frames
        else:
            proposed_end = max(start_f + 1, seconds_to_frames(raw_end, fps))
            max_allowed_end = total_frames - (n - 1 - idx)
            end_f = min(proposed_end, max_allowed_end)

        intervals.append(FrameInterval(start_frame=start_f, end_frame=end_f))
        cursor = end_f

    return total_frames, intervals


def normalized_to_px(norm_x: float, norm_y: float, canvas_width: int, canvas_height: int) -> Tuple[float, float]:
    """Converte coordenadas normalizadas `[0.0, 1.0]` explicitamente para pixels do canvas."""
    if not (0.0 <= norm_x <= 1.0 and 0.0 <= norm_y <= 1.0):
        raise ValueError(
            f"Coordenadas normalizadas devem estar em [0.0, 1.0], recebido ({norm_x}, {norm_y})."
        )
    if canvas_width <= 0 or canvas_height <= 0:
        raise ValueError("Dimensões do canvas devem ser positivas.")
    return round(norm_x * canvas_width, 2), round(norm_y * canvas_height, 2)


def normalized_rect_to_px(
    norm_x: float,
    norm_y: float,
    norm_w: float,
    norm_h: float,
    canvas_width: int,
    canvas_height: int,
) -> Dict[str, float]:
    """Converte um retângulo normalizado `[0.0, 1.0]` para coordenadas absolutas em pixels."""
    if not (0.0 <= norm_x <= 1.0 and 0.0 <= norm_y <= 1.0):
        raise ValueError("Posição normalizada fora de [0.0, 1.0].")
    if not (0.0 < norm_w <= 1.0 and 0.0 < norm_h <= 1.0):
        raise ValueError("Largura/altura normalizadas devem estar em (0.0, 1.0].")
    x_px, y_px = normalized_to_px(norm_x, norm_y, canvas_width, canvas_height)
    return {
        "x": x_px,
        "y": y_px,
        "width": round(norm_w * canvas_width, 2),
        "height": round(norm_h * canvas_height, 2),
    }
