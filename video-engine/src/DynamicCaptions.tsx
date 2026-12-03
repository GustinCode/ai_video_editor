import React, { useMemo } from 'react';
import { createTikTokStyleCaptions, type Caption } from '@remotion/captions';
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import type { PaletteConfig, PresetConfig } from './types';

interface DynamicCaptionsProps {
  captions: Caption[];
  preset: PresetConfig;
  palette: PaletteConfig;
}

export const DynamicCaptions: React.FC<DynamicCaptionsProps> = ({
  captions,
  preset,
  palette,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const currentTimeMs = (frame / fps) * 1000;

  const { pages } = useMemo(() => {
    if (!captions || captions.length === 0) {
      return { pages: [] };
    }
    const windowMs = preset.aspect_ratio === '16:9' ? 1600 : 1050;
    return createTikTokStyleCaptions({
      captions,
      combineTokensWithinMilliseconds: windowMs,
    });
  }, [captions, preset.aspect_ratio]);

  const activePage = pages.find((page, index) => {
    const nextPage = pages[index + 1];
    const pageEndMs = nextPage ? Math.min(page.startMs + page.durationMs + 180, nextPage.startMs) : page.startMs + page.durationMs + 250;
    return currentTimeMs >= page.startMs && currentTimeMs < pageEndMs;
  });

  if (!activePage) {
    return null;
  }

  const pageAgeFrames = Math.max(0, frame - (activePage.startMs / 1000) * fps);
  const containerOpacity = frame === 0
    ? 1
    : interpolate(pageAgeFrames, [0, Math.max(2, Math.round(0.09 * fps))], [0.65, 1], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
        easing: Easing.bezier(0.16, 1, 0.3, 1),
      });

  return (
    <div
      style={{
        position: 'absolute',
        left: preset.safe_zones.left,
        right: preset.safe_zones.right,
        bottom: preset.safe_zones.bottom + 18,
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        pointerEvents: 'none',
        zIndex: 40,
        opacity: containerOpacity,
      }}
    >
      <div
        style={{
          backgroundColor: palette.caption_bg,
          border: `2px solid ${palette.surface_alt}`,
          borderRadius: 20,
          padding: '16px 28px',
          maxWidth: preset.content_box.width - 24,
          boxShadow: '0 16px 38px rgba(0, 0, 0, 0.48)',
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'center',
          alignItems: 'baseline',
          gap: '10px 12px',
        }}
      >
        {activePage.tokens.map((token, idx) => {
          const isActive = currentTimeMs >= token.fromMs && currentTimeMs < token.toMs;
          const isPast = currentTimeMs >= token.toMs;
          const tokenAgeFrames = Math.max(0, frame - (token.fromMs / 1000) * fps);
          const popScale = isActive
            ? interpolate(tokenAgeFrames, [0, Math.max(2, Math.round(0.1 * fps))], [0.96, 1.06], {
                extrapolateLeft: 'clamp',
                extrapolateRight: 'clamp',
                easing: Easing.bezier(0.16, 1, 0.3, 1),
              })
            : 1;

          return (
            <span
              key={`${token.fromMs}-${idx}`}
              style={{
                display: 'inline-block',
                fontFamily: "'Plus Jakarta Sans', 'Inter', system-ui, sans-serif",
                fontWeight: 800,
                fontSize: preset.typography.caption_px,
                lineHeight: 1.18,
                letterSpacing: '-0.02em',
                color: isActive
                  ? palette.caption_active
                  : isPast
                    ? palette.ink
                    : palette.muted,
                backgroundColor: isActive ? 'rgba(255, 255, 255, 0.08)' : 'transparent',
                borderRadius: 10,
                padding: isActive ? '2px 10px' : '2px 2px',
                scale: `${popScale}`,
              }}
            >
              {token.text.trim()}
            </span>
          );
        })}
      </div>
    </div>
  );
};
