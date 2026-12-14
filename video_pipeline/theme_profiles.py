"""Perfis formais de identidade visual (Theme Profiles) desacoplados de copy e motion (Add-on C).

Inclui os três perfis exigidos pelo Addendum:
- `technology`: fundo escuro profundo + acentos ciano/laranja técnico de alto contraste.
- `educational`: contraste tipográfico limpo e leitura clara de infográficos.
- `documentary`: ardósia cinematográfica quente e ritmo contemplativo para fotografia/B-roll.
Além dos perfis editoriais `business` e `science` para compatibilidade total.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Dict


@dataclass(frozen=True)
class ThemeProfile:
    theme_id: str
    display_name: str
    visual_language: str
    default_editing_pace: str
    palette: Dict[str, str]
    font_display: str
    font_body: str
    font_mono: str

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


THEME_PROFILES: Dict[str, ThemeProfile] = {
    "gr_informatica": ThemeProfile(
        theme_id="gr_informatica",
        display_name="GR Informática 3D",
        visual_language="navy-cobalt-3d-commercial-editorial",
        default_editing_pace="fast_social",
        palette={
            "name": "GR Informática Studio",
            "mode": "Read",
            "background": "#0B1D33",
            "surface": "#163B66",
            "surface_alt": "#243447",
            "ink": "#FFFFFF",
            "muted": "#F4F6F9",
            "accent": "#F5CF86",
            "accent_secondary": "#FFFFFF",
            "caption_bg": "rgba(11, 29, 51, 0.92)",
            "caption_active": "#F5CF86",
        },
        font_display="'Syne', 'Space Grotesk', 'Inter', system-ui, sans-serif",
        font_body="'Plus Jakarta Sans', 'Inter', system-ui, sans-serif",
        font_mono="'JetBrains Mono', monospace",
    ),
    "technology": ThemeProfile(
        theme_id="technology",
        display_name="Dark Cyan Signal",
        visual_language="dark-cyan-technical-precision",
        default_editing_pace="fast_social",
        palette={
            "name": "Carbon Signal",
            "mode": "Read",
            "background": "#0B0F14",
            "surface": "#141B24",
            "surface_alt": "#1B2532",
            "ink": "#F5F2EB",
            "muted": "#9AA8B8",
            "accent": "#00D4FF",
            "accent_secondary": "#FF5A36",
            "caption_bg": "rgba(11, 15, 20, 0.88)",
            "caption_active": "#00D4FF",
        },
        font_display="'Syne', 'Space Grotesk', 'Inter', system-ui, sans-serif",
        font_body="'Plus Jakarta Sans', 'Inter', system-ui, sans-serif",
        font_mono="'JetBrains Mono', monospace",
    ),
    "educational": ThemeProfile(
        theme_id="educational",
        display_name="Clear Infographic Slate",
        visual_language="clear-infographic-typography",
        default_editing_pace="educational_clear",
        palette={
            "name": "Infographic Clarity",
            "mode": "Read",
            "background": "#0D131A",
            "surface": "#16202C",
            "surface_alt": "#213042",
            "ink": "#F8FAFC",
            "muted": "#A3B8CC",
            "accent": "#FFD166",
            "accent_secondary": "#38BDF8",
            "caption_bg": "rgba(13, 19, 26, 0.90)",
            "caption_active": "#FFD166",
        },
        font_display="'Space Grotesk', 'Syne', 'Inter', system-ui, sans-serif",
        font_body="'Plus Jakarta Sans', 'Inter', system-ui, sans-serif",
        font_mono="'JetBrains Mono', monospace",
    ),
    "documentary": ThemeProfile(
        theme_id="documentary",
        display_name="Cinema Warm Amber",
        visual_language="documentary-photography-cinematic",
        default_editing_pace="cinematic_documentary",
        palette={
            "name": "Cinema Archive",
            "mode": "Persuade",
            "background": "#100F0D",
            "surface": "#1B1916",
            "surface_alt": "#282520",
            "ink": "#F6F2EA",
            "muted": "#B5ADA0",
            "accent": "#F59E0B",
            "accent_secondary": "#34D399",
            "caption_bg": "rgba(16, 15, 13, 0.88)",
            "caption_active": "#F59E0B",
        },
        font_display="'Syne', 'Georgia', serif",
        font_body="'Plus Jakarta Sans', 'Inter', system-ui, sans-serif",
        font_mono="'JetBrains Mono', monospace",
    ),
    "business": ThemeProfile(
        theme_id="business",
        display_name="Ledger Espresso",
        visual_language="editorial-business-authority",
        default_editing_pace="editorial_dynamic",
        palette={
            "name": "Ledger Espresso",
            "mode": "Persuade",
            "background": "#0F1210",
            "surface": "#181E1A",
            "surface_alt": "#222B25",
            "ink": "#F7F4ED",
            "muted": "#A3B1A8",
            "accent": "#19C37D",
            "accent_secondary": "#F5A524",
            "caption_bg": "rgba(15, 18, 16, 0.88)",
            "caption_active": "#19C37D",
        },
        font_display="'Syne', 'Space Grotesk', 'Inter', system-ui, sans-serif",
        font_body="'Plus Jakarta Sans', 'Inter', system-ui, sans-serif",
        font_mono="'JetBrains Mono', monospace",
    ),
    "science": ThemeProfile(
        theme_id="science",
        display_name="Editorial Slate",
        visual_language="scientific-diagrammatic-clarity",
        default_editing_pace="educational_clear",
        palette={
            "name": "Editorial Slate",
            "mode": "Read",
            "background": "#0D1117",
            "surface": "#161D27",
            "surface_alt": "#1F2937",
            "ink": "#F4F6F8",
            "muted": "#9CA3AF",
            "accent": "#FF5E5B",
            "accent_secondary": "#4EA8DE",
            "caption_bg": "rgba(13, 17, 23, 0.88)",
            "caption_active": "#FFD166",
        },
        font_display="'Syne', 'Space Grotesk', 'Inter', system-ui, sans-serif",
        font_body="'Plus Jakarta Sans', 'Inter', system-ui, sans-serif",
        font_mono="'JetBrains Mono', monospace",
    ),
}

_DOMAIN_TO_THEME = {
    "gr": "gr_informatica",
    "gr_informatica": "gr_informatica",
    "assistencia_tecnica": "gr_informatica",
    "tech": "technology",
    "technology": "technology",
    "educational": "educational",
    "documentary": "documentary",
    "business": "business",
    "science": "science",
}


def resolve_theme_profile(theme_or_domain: str | None, has_photography_focus: bool = False) -> ThemeProfile:
    if theme_or_domain:
        norm = theme_or_domain.strip().lower()
        if norm in _DOMAIN_TO_THEME:
            return THEME_PROFILES[_DOMAIN_TO_THEME[norm]]
    if has_photography_focus:
        return THEME_PROFILES["documentary"]
    return THEME_PROFILES["technology"]
