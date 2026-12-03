"""Especificações técnicas, Safe Zones e Presets de Vídeo para Instagram & Facebook."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List, Tuple


@dataclass(frozen=True)
class SafeZones:
    top: int
    bottom: int
    left: int
    right: int

    def content_box(self, width: int, height: int) -> Dict[str, int]:
        """Retorna a caixa útil de conteúdo respeitando as margens de segurança."""
        return {
            "x": self.left,
            "y": self.top,
            "width": width - self.left - self.right,
            "height": height - self.top - self.bottom,
        }


@dataclass(frozen=True)
class TypographyScale:
    hero_title_px: int
    section_title_px: int
    body_px: int
    caption_px: int
    badge_px: int
    max_words_per_caption_page: int


@dataclass(frozen=True)
class SocialPreset:
    key: str
    option_number: str
    name: str
    description: str
    aspect_ratio: str
    file_slug: str
    width: int
    height: int
    default_fps: int
    allowed_fps: Tuple[int, ...]
    duration_range_sec: Tuple[int, int]
    max_duration_sec: int
    target_script_duration_sec: int
    safe_zones: SafeZones
    typography: TypographyScale
    manim_frame_size: Tuple[float, float]

    def to_dict(self, fps: int | None = None) -> Dict[str, object]:
        chosen_fps = fps if fps in self.allowed_fps else self.default_fps
        data = asdict(self)
        data["fps"] = chosen_fps
        data["content_box"] = self.safe_zones.content_box(self.width, self.height)
        return data


EXPORT_SPECS: Dict[str, object] = {
    "container": "mp4",
    "video_codec": "libx264",
    "profile": "high",
    "pixel_format": "yuv420p",
    "crf": 19,
    "crf_range": (18, 20),
    "target_bitrate": "10M",
    "min_bitrate": "8M",
    "max_bitrate": "12M",
    "bufsize": "20M",
    "preset": "medium",
    "movflags": "+faststart",
    "audio_codec": "aac",
    "audio_profile": "aac_low",
    "audio_sample_rate": 48000,
    "audio_bitrate": "256k",
    "audio_channels": 2,
    "loudness_lufs": -14.0,
    "loudness_tp": -1.5,
    "loudness_lra": 11.0,
}


SOCIAL_PRESETS: Dict[str, SocialPreset] = {
    "9:16": SocialPreset(
        key="9:16",
        option_number="1",
        name="Reels / Stories (Vertical - Padrão Viral)",
        description="Instagram Reels, Stories e Facebook Reels com alta retenção mobile.",
        aspect_ratio="9:16",
        file_slug="9x16",
        width=1080,
        height=1920,
        default_fps=30,
        allowed_fps=(30, 60),
        duration_range_sec=(15, 60),
        max_duration_sec=90,
        target_script_duration_sec=28,
        safe_zones=SafeZones(top=250, bottom=380, left=60, right=60),
        typography=TypographyScale(
            hero_title_px=74,
            section_title_px=54,
            body_px=36,
            caption_px=52,
            badge_px=28,
            max_words_per_caption_page=4,
        ),
        manim_frame_size=(9.0, 16.0),
    ),
    "4:5": SocialPreset(
        key="4:5",
        option_number="2",
        name="Feed Retrato (Alta Performance Feed IG/FB)",
        description="Ocupação máxima vertical no feed do Instagram e Facebook.",
        aspect_ratio="4:5",
        file_slug="4x5",
        width=1080,
        height=1350,
        default_fps=30,
        allowed_fps=(30, 60),
        duration_range_sec=(15, 60),
        max_duration_sec=60,
        target_script_duration_sec=28,
        safe_zones=SafeZones(top=60, bottom=60, left=60, right=60),
        typography=TypographyScale(
            hero_title_px=66,
            section_title_px=48,
            body_px=34,
            caption_px=46,
            badge_px=26,
            max_words_per_caption_page=5,
        ),
        manim_frame_size=(8.0, 10.0),
    ),
    "1:1": SocialPreset(
        key="1:1",
        option_number="3",
        name="Feed Quadrado (Cross-posting Universal)",
        description="Formato universal compatível com feeds clássicos e carrosséis.",
        aspect_ratio="1:1",
        file_slug="1x1",
        width=1080,
        height=1080,
        default_fps=30,
        allowed_fps=(30,),
        duration_range_sec=(15, 45),
        max_duration_sec=45,
        target_script_duration_sec=24,
        safe_zones=SafeZones(top=50, bottom=50, left=50, right=50),
        typography=TypographyScale(
            hero_title_px=58,
            section_title_px=44,
            body_px=32,
            caption_px=42,
            badge_px=24,
            max_words_per_caption_page=5,
        ),
        manim_frame_size=(10.0, 10.0),
    ),
    "16:9": SocialPreset(
        key="16:9",
        option_number="4",
        name="Vídeo Horizontal (Facebook Watch / YouTube)",
        description="Widescreen cinematográfico e educacional para Watch e YouTube.",
        aspect_ratio="16:9",
        file_slug="16x9",
        width=1920,
        height=1080,
        default_fps=30,
        allowed_fps=(30, 60),
        duration_range_sec=(60, 180),
        max_duration_sec=300,
        target_script_duration_sec=62,
        safe_zones=SafeZones(top=80, bottom=80, left=80, right=80),
        typography=TypographyScale(
            hero_title_px=68,
            section_title_px=48,
            body_px=32,
            caption_px=44,
            badge_px=24,
            max_words_per_caption_page=7,
        ),
        manim_frame_size=(16.0, 9.0),
    ),
}

_OPTION_LOOKUP: Dict[str, str] = {
    "1": "9:16",
    "9:16": "9:16",
    "9x16": "9:16",
    "reels": "9:16",
    "stories": "9:16",
    "2": "4:5",
    "4:5": "4:5",
    "4x5": "4:5",
    "retrato": "4:5",
    "3": "1:1",
    "1:1": "1:1",
    "1x1": "1:1",
    "quadrado": "1:1",
    "4": "16:9",
    "16:9": "16:9",
    "16x9": "16:9",
    "horizontal": "16:9",
}


def get_preset(choice: str) -> SocialPreset:
    """Resolve um preset por número ('1'..'4'), razão ('9:16') ou slug ('9x16')."""
    normalized = choice.strip().lower()
    key = _OPTION_LOOKUP.get(normalized)
    if not key:
        valid = ", ".join(SOCIAL_PRESETS.keys())
        raise ValueError(f"Proporção inválida '{choice}'. Escolha entre: {valid} (ou 1-4).")
    return SOCIAL_PRESETS[key]


def list_presets() -> List[SocialPreset]:
    """Retorna os presets na ordem oficial do menu CLI."""
    return [SOCIAL_PRESETS["9:16"], SOCIAL_PRESETS["4:5"], SOCIAL_PRESETS["1:1"], SOCIAL_PRESETS["16:9"]]
