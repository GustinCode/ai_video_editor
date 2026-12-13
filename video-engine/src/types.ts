import type { Caption } from '@remotion/captions';
import type {
  SceneSyncActionId,
  ThemeRefId,
  TransitionKind,
  VisualTemplateId,
} from './generated_contracts';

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

export interface MetricCardData {
  label: string;
  value_text: string;
  numeric_target?: number;
  unit?: string;
  progress_pct?: number;
}

export interface UiPanelRowData {
  label: string;
  status: string;
  severity?: 'ok' | 'warn' | 'critical' | 'info';
  load_pct?: number;
}

export interface SyncMarkerItem {
  marker_id: string;
  label: string;
  frame: number;
  local_frame: number;
  action: SceneSyncActionId;
  step_index?: number;
}

export interface BeatItem {
  id: string;
  role: string;
  headline: string;
  highlight_word: string;
  narration: string;
  visual_type: VisualTemplateId;
  template_version?: string;
  selection_rationale?: string;
  transition: TransitionKind;
  entrance_ease: string;
  startSec: number;
  endSec: number;
  startFrame?: number;
  endFrame?: number;
  mediaFileName?: string;
  mediaType?: 'image' | 'video';
  kicker?: string;
  secondary?: string;
  bullets?: string[];
  leftLabel?: string;
  leftPoints?: string[];
  rightLabel?: string;
  rightPoints?: string[];
  ctaButton?: string;
  pills?: string[];
  metricItems?: MetricCardData[];
  uiTitle?: string;
  uiRows?: UiPanelRowData[];
  syncMarkers?: SyncMarkerItem[];
}

export interface ViralCompositionProps {
  topic: string;
  preset: PresetConfig;
  palette: PaletteConfig;
  themeRef?: ThemeRefId;
  nodes: string[];
  subtitles: string[];
  beats: BeatItem[];
  captions: Caption[];
  audioFileName: string;
  manimFileName: string;
  totalDurationSec: number;
  totalFrames?: number;
  irSchemaVersion?: string;
  brandLogoFileName?: string;
}
