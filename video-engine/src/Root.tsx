import React from 'react';
import { Composition } from 'remotion';
import { ViralComposition } from './ViralComposition';
import type { ViralCompositionProps } from './types';

const DEFAULT_PROPS: ViralCompositionProps = {
  topic: 'Como funciona o DNS na prática',
  preset: {
    key: '9:16',
    name: 'Reels / Stories (Vertical - Padrão Viral)',
    aspect_ratio: '9:16',
    file_slug: '9x16',
    width: 1080,
    height: 1920,
    fps: 30,
    safe_zones: { top: 250, bottom: 380, left: 60, right: 60 },
    typography: {
      hero_title_px: 74,
      section_title_px: 54,
      body_px: 36,
      caption_px: 52,
      badge_px: 28,
      max_words_per_caption_page: 4,
    },
    content_box: { x: 60, y: 250, width: 960, height: 1290 },
  },
  palette: {
    name: 'Carbon Signal',
    mode: 'Read',
    background: '#0B0F14',
    surface: '#141B24',
    surface_alt: '#1B2532',
    ink: '#F5F2EB',
    muted: '#9AA8B8',
    accent: '#FF5A36',
    accent_secondary: '#2EE6D6',
    caption_bg: 'rgba(11, 15, 20, 0.88)',
    caption_active: '#FFD166',
  },
  nodes: ['Navegador', 'Resolver ISP', 'Root & TLD', 'IP Servidor'],
  subtitles: ['digita URL', 'cache local', '.com / .br', 'conecta em ms'],
  beats: [
    {
      id: 'hook',
      role: 'hook',
      headline: 'O SEGREDO POR TRÁS DE CADA CLIQUE',
      highlight_word: 'SEGREDO',
      narration: 'Quando você digita um site, o DNS traduz o nome em milissegundos.',
      visual_type: 'hero_kinetic',
      transition: 'dip_cut',
      entrance_ease: 'expo.out',
      startSec: 0,
      endSec: 4,
      startFrame: 0,
      endFrame: 120,
    },
  ],
  captions: [],
  audioFileName: '',
  manimFileName: '',
  totalDurationSec: 4,
  totalFrames: 120,
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="ViralComposition"
      component={ViralComposition as unknown as React.FC<Record<string, unknown>>}
      defaultProps={DEFAULT_PROPS as unknown as Record<string, unknown>}
      width={1080}
      height={1920}
      fps={30}
      durationInFrames={120}
      calculateMetadata={({ props }) => {
        const typed = props as unknown as ViralCompositionProps;
        const fps = typed.preset?.fps || 30;
        const width = typed.preset?.width || 1080;
        const height = typed.preset?.height || 1920;
        if (typeof typed.totalFrames === 'number' && typed.totalFrames > 0) {
          return {
            fps,
            width,
            height,
            durationInFrames: Math.max(fps * 2, Math.round(typed.totalFrames)),
          };
        }
        const durationSec = Math.max(2, typed.totalDurationSec || 10);
        return {
          fps,
          width,
          height,
          durationInFrames: Math.max(fps * 2, Math.ceil(durationSec * fps)),
        };
      }}
    />
  );
};
