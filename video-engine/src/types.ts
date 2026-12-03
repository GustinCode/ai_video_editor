import type { Caption } from '@remotion/captions';

export interface SafeZonesConfig {
  top: number;
  bottom: number;
  left: number;
  right: number;
}

export interface TypographyConfig {
  hero_title_px: number;
  section_title_px: number;
  body_px: number;
  caption_px: number;
  badge_px: number;
  max_words_per_caption_page: number;
}

export interface PresetConfig {
  key: string;
  name: string;
  aspect_ratio: string;
  file_slug: string;
  width: number;
  height: number;
  fps: number;
  safe_zones: SafeZonesConfig;
  typography: TypographyConfig;
  content_box: {
    x: number;
    y: number;
    width: number;
    height: number;
  };
}

export interface PaletteConfig {
  name: string;
  mode: string;
  background: string;
  surface: string;
  surface_alt: string;
  ink: string;
  muted: string;
  accent: string;
  accent_secondary: string;
  caption_bg: string;
  caption_active: string;
}

export interface BeatItem {
  id: string;
  role: string;
  headline: string;
  highlight_word: string;
  narration: string;
  visual_type: 'hero_kinetic' | 'split_cards' | 'manim_diagram' | 'metrics_grid' | 'payoff_cta';
  transition: 'dip_cut' | 'morph' | 'blur_swap' | 'colour_flood';
  entrance_ease: string;
  startSec: number;
  endSec: number;
}

export interface ViralCompositionProps {
  topic: string;
  preset: PresetConfig;
  palette: PaletteConfig;
  nodes: string[];
  subtitles: string[];
  beats: BeatItem[];
  captions: Caption[];
  audioFileName: string;
  manimFileName: string;
  totalDurationSec: number;
}
