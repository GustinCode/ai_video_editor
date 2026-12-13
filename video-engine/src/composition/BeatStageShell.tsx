import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import { ARRIVAL_EASE, EXIT_EASE } from '../animations/motion';
import { AnimatedTitle, IconLabel, TransitionOverlay } from '../components';
import { TemplateRouter } from '../templates/TemplateRouter';
import type { SceneTemplateProps } from '../templates/SceneTemplates';

export const BeatStageShell: React.FC<SceneTemplateProps> = (props) => {
  const { beat, beatIndex, totalBeats, durationInFrames, preset, palette } = props;
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isFirstBeat = beatIndex === 0;
  const isLandscape = preset.aspect_ratio === '16:9';
  const hideLeftTitleColumn = beat.visual_type === 'kinetic_typography' && !isLandscape;

  const arrivalFrames = Math.max(5, Math.round(0.28 * fps));
  const exitStart = Math.max(arrivalFrames + 2, durationInFrames - Math.round(0.16 * fps));

  const cardScale = isFirstBeat
    ? 1
    : interpolate(frame, [0, arrivalFrames], [0.95, 1], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
        easing: ARRIVAL_EASE,
      });

  const cardOpacity = isFirstBeat
    ? 1
    : interpolate(frame, [0, Math.round(0.16 * fps)], [0, 1], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
        easing: ARRIVAL_EASE,
      });

  const dipDarken =
    beat.transition === 'dip_cut' && beatIndex < totalBeats - 1
      ? interpolate(frame, [durationInFrames - 4, durationInFrames], [0, 0.38], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
        })
      : 0;

  const exitBlur =
    beat.transition === 'blur_swap' && beatIndex < totalBeats - 1
      ? interpolate(frame, [exitStart, durationInFrames], [0, 7], {
          extrapolateLeft: 'clamp',
          extrapolateRight: 'clamp',
          easing: EXIT_EASE,
        })
      : 0;

  const captionReservedHeight = preset.typography.caption_px * 2.9;
  const headerReservedHeight = 76;
  const availableStageHeight =
    preset.content_box.height - captionReservedHeight - headerReservedHeight;

  const badgeLabel =
    beat.kicker ||
    `ETAPA ${String(beatIndex + 1).padStart(2, '0')} / ${String(totalBeats).padStart(2, '0')}`;

  return (
    <div
      style={{
        position: 'absolute',
        left: preset.content_box.x,
        top: preset.content_box.y + headerReservedHeight,
        width: preset.content_box.width,
        height: availableStageHeight,
        display: 'flex',
        flexDirection: isLandscape ? 'row' : 'column',
        justifyContent: 'space-between',
        alignItems: 'stretch',
        gap: isLandscape ? 36 : 24,
        opacity: cardOpacity,
        scale: `${cardScale}`,
        filter: exitBlur > 0.2 ? `blur(${exitBlur.toFixed(1)}px)` : 'none',
      }}
    >
      {hideLeftTitleColumn ? (
        <div style={{ flex: '0 0 auto' }}>
          <IconLabel
            label={badgeLabel}
            palette={palette}
            fontSize={preset.typography.badge_px - 2}
          />
        </div>
      ) : (
        <div
          style={{
            flex: isLandscape ? '0 0 42%' : '0 0 auto',
            display: 'flex',
            flexDirection: 'column',
            justifyContent: isLandscape ? 'center' : 'flex-start',
            gap: 16,
          }}
        >
          <div style={{ alignSelf: 'flex-start' }}>
            <IconLabel
              label={badgeLabel}
              palette={palette}
              fontSize={preset.typography.badge_px - 2}
            />
          </div>

          <AnimatedTitle
            headline={beat.headline}
            highlightWord={beat.highlight_word}
            fontSize={
              isFirstBeat
                ? preset.typography.hero_title_px
                : preset.typography.section_title_px
            }
            palette={palette}
            isFirstBeat={isFirstBeat}
          />

          <div
            style={{
              width: 88,
              height: 5,
              borderRadius: 4,
              backgroundColor: palette.accent_secondary,
            }}
          />
        </div>
      )}

      <div
        style={{
          flex: 1,
          minHeight: 0,
          backgroundColor: palette.surface,
          borderRadius: 28,
          border: `2px solid ${palette.surface_alt}`,
          padding: isLandscape ? 28 : 24,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          position: 'relative',
          overflow: 'hidden',
          boxShadow: '0 24px 56px rgba(0, 0, 0, 0.35)',
        }}
      >
        <TemplateRouter {...props} />
      </div>

      <TransitionOverlay dipDarkenOpacity={dipDarken} />
    </div>
  );
};
