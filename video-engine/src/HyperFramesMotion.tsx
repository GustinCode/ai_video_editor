import React from 'react';
import {
  Easing,
  OffthreadVideo,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import type { BeatItem, PaletteConfig, PresetConfig } from './types';

interface WordBlurTitleProps {
  headline: string;
  highlightWord: string;
  fontSize: number;
  palette: PaletteConfig;
  isFirstBeat: boolean;
}

export const WordBlurTitle: React.FC<WordBlurTitleProps> = ({
  headline,
  highlightWord,
  fontSize,
  palette,
  isFirstBeat,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const words = headline.split(/\s+/).filter(Boolean);
  const cleanHighlight = highlightWord.replace(/[^A-Za-zÀ-ÿ0-9]/g, '').toUpperCase();

  return (
    <div
      style={{
        display: 'flex',
        flexWrap: 'wrap',
        gap: '8px 14px',
        alignItems: 'baseline',
      }}
    >
      {words.map((word, idx) => {
        const cleanWord = word.replace(/[^A-Za-zÀ-ÿ0-9]/g, '').toUpperCase();
        const isHighlighted = cleanHighlight.length > 0 && cleanWord.includes(cleanHighlight);

        // Regra HyperFrames: Frame 0 já tem o título principal presente e nítido na cena 0
        const staggerFrames = Math.round(idx * 0.067 * fps);
        const durationFrames = Math.max(3, Math.round(0.14 * fps));

        const opacity = isFirstBeat
          ? 1
          : interpolate(frame, [staggerFrames, staggerFrames + durationFrames], [0, 1], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
              easing: Easing.bezier(0.16, 1, 0.3, 1),
            });

        const blurPx = isFirstBeat
          ? 0
          : interpolate(frame, [staggerFrames, staggerFrames + durationFrames], [6, 0], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
              easing: Easing.bezier(0.16, 1, 0.3, 1),
            });

        return (
          <span
            key={`${word}-${idx}`}
            style={{
              fontFamily: "'Syne', 'Space Grotesk', 'Inter', system-ui, sans-serif",
              fontWeight: 900,
              fontSize,
              lineHeight: 1.06,
              letterSpacing: '-0.03em',
              color: isHighlighted ? palette.accent : palette.ink,
              opacity,
              filter: blurPx > 0.15 ? `blur(${blurPx.toFixed(1)}px)` : 'none',
            }}
          >
            {word}
          </span>
        );
      })}
    </div>
  );
};

interface BeatStageProps {
  beat: BeatItem;
  beatIndex: number;
  totalBeats: number;
  durationInFrames: number;
  preset: PresetConfig;
  palette: PaletteConfig;
  nodes: string[];
  subtitles: string[];
  manimFileName: string;
  topic: string;
}

export const BeatStage: React.FC<BeatStageProps> = ({
  beat,
  beatIndex,
  totalBeats,
  durationInFrames,
  preset,
  palette,
  nodes,
  subtitles,
  manimFileName,
  topic,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const isFirstBeat = beatIndex === 0;
  const isLandscape = preset.aspect_ratio === '16:9';

  const arrivalFrames = Math.max(5, Math.round(0.28 * fps));
  const exitStart = Math.max(arrivalFrames + 2, durationInFrames - Math.round(0.16 * fps));

  const cardScale = isFirstBeat
    ? 1
    : interpolate(frame, [0, arrivalFrames], [0.95, 1], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
        easing: Easing.bezier(0.16, 1, 0.3, 1),
      });

  const cardOpacity = isFirstBeat
    ? 1
    : interpolate(frame, [0, Math.round(0.16 * fps)], [0, 1], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
        easing: Easing.bezier(0.16, 1, 0.3, 1),
      });

  // Transição motivada no final do beat (HyperFrames dip_cut / blur_swap)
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
          easing: Easing.in(Easing.cubic),
        })
      : 0;

  // Reserva espaço na parte inferior da Safe Zone para as legendas dinâmicas
  const captionReservedHeight = preset.typography.caption_px * 2.9;
  const headerReservedHeight = 76;
  const availableStageHeight =
    preset.content_box.height - captionReservedHeight - headerReservedHeight;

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
      {/* Bloco Tipográfico Principal */}
      <div
        style={{
          flex: isLandscape ? '0 0 44%' : '0 0 auto',
          display: 'flex',
          flexDirection: 'column',
          justifyContent: isLandscape ? 'center' : 'flex-start',
          gap: 16,
        }}
      >
        <div
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            alignSelf: 'flex-start',
            gap: 10,
            padding: '8px 16px',
            borderRadius: 999,
            backgroundColor: palette.surface_alt,
            border: `1.5px solid ${palette.accent}55`,
          }}
        >
          <span
            style={{
              width: 10,
              height: 10,
              borderRadius: '50%',
              backgroundColor: palette.accent,
            }}
          />
          <span
            style={{
              fontFamily: "'JetBrains Mono', monospace",
              fontSize: preset.typography.badge_px - 2,
              fontWeight: 700,
              letterSpacing: '0.06em',
              color: palette.ink,
              textTransform: 'uppercase',
            }}
          >
            ETAPA 0{beatIndex + 1} / 0{totalBeats}
          </span>
        </div>

        <WordBlurTitle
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

      {/* Área Visual de Alto Impacto (Manim ou Cartões Cinéticos HyperFrames) */}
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
        {beat.visual_type === 'manim_diagram' && manimFileName ? (
          <div
            style={{
              width: '100%',
              height: '100%',
              borderRadius: 18,
              overflow: 'hidden',
              position: 'relative',
              backgroundColor: palette.surface,
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
            }}
          >
            <OffthreadVideo
              src={staticFile(manimFileName)}
              muted
              style={{
                width: '100%',
                height: '100%',
                objectFit: 'cover',
              }}
            />
            <div
              style={{
                position: 'absolute',
                bottom: 14,
                right: 14,
                padding: '6px 14px',
                borderRadius: 999,
                backgroundColor: 'rgba(11, 15, 20, 0.82)',
                border: `1px solid ${palette.accent_secondary}`,
                fontFamily: "'JetBrains Mono', monospace",
                fontSize: preset.typography.badge_px - 4,
                color: palette.accent_secondary,
                fontWeight: 700,
              }}
            >
              MANIM ENGINE
            </div>
          </div>
        ) : beat.visual_type === 'hero_kinetic' ? (
          <div
            style={{
              display: 'flex',
              flexDirection: 'column',
              gap: 18,
              width: '100%',
            }}
          >
            <div
              style={{
                fontFamily: "'Plus Jakarta Sans', 'Inter', system-ui, sans-serif",
                fontSize: preset.typography.body_px,
                fontWeight: 700,
                color: palette.muted,
                lineHeight: 1.35,
              }}
            >
              {topic}
            </div>
            <div
              style={{
                display: 'grid',
                gridTemplateColumns: preset.aspect_ratio === '9:16' ? '1fr 1fr' : 'repeat(2, 1fr)',
                gap: 14,
              }}
            >
              {nodes.slice(0, 4).map((node, idx) => {
                const delay = isFirstBeat ? 0 : idx * 3;
                const itemProgress = isFirstBeat
                  ? 1
                  : interpolate(frame, [delay, delay + 10], [0, 1], {
                      extrapolateLeft: 'clamp',
                      extrapolateRight: 'clamp',
                      easing: Easing.bezier(0.16, 1, 0.3, 1),
                    });

                return (
                  <div
                    key={node}
                    style={{
                      backgroundColor: palette.surface_alt,
                      borderRadius: 18,
                      padding: '18px 20px',
                      borderLeft: `5px solid ${idx % 2 === 0 ? palette.accent : palette.accent_secondary}`,
                      opacity: itemProgress,
                    }}
                  >
                    <div
                      style={{
                        fontFamily: "'JetBrains Mono', monospace",
                        fontSize: preset.typography.badge_px - 4,
                        color: idx % 2 === 0 ? palette.accent : palette.accent_secondary,
                        fontWeight: 700,
                        marginBottom: 6,
                      }}
                    >
                      0{idx + 1}
                    </div>
                    <div
                      style={{
                        fontFamily: "'Plus Jakarta Sans', 'Inter', system-ui, sans-serif",
                        fontSize: preset.typography.body_px - 2,
                        fontWeight: 800,
                        color: palette.ink,
                      }}
                    >
                      {node}
                    </div>
                    <div
                      style={{
                        fontFamily: "'Plus Jakarta Sans', 'Inter', system-ui, sans-serif",
                        fontSize: preset.typography.badge_px - 2,
                        color: palette.muted,
                        marginTop: 4,
                      }}
                    >
                      {subtitles[idx] || ''}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        ) : beat.visual_type === 'payoff_cta' ? (
          <div
            style={{
              display: 'flex',
              flexDirection: 'column',
              alignItems: 'center',
              justifyContent: 'center',
              gap: 22,
              textAlign: 'center',
            }}
          >
            <div
              style={{
                padding: '20px 34px',
                borderRadius: 22,
                backgroundColor: palette.accent,
                color: '#0B0F14',
                fontFamily: "'Syne', 'Space Grotesk', system-ui, sans-serif",
                fontWeight: 900,
                fontSize: preset.typography.body_px + 4,
                letterSpacing: '-0.02em',
              }}
            >
              SALVE PARA CONSULTAR DEPOIS
            </div>
            <div
              style={{
                display: 'flex',
                gap: 16,
                flexWrap: 'wrap',
                justifyContent: 'center',
              }}
            >
              {['RESUMO DIRETO', 'PASSO A PASSO', 'COMPARTILHE'].map((pill) => (
                <div
                  key={pill}
                  style={{
                    padding: '10px 20px',
                    borderRadius: 999,
                    backgroundColor: palette.surface_alt,
                    border: `1.5px solid ${palette.accent_secondary}`,
                    color: palette.ink,
                    fontFamily: "'JetBrains Mono', monospace",
                    fontSize: preset.typography.badge_px - 3,
                    fontWeight: 700,
                  }}
                >
                  {pill}
                </div>
              ))}
            </div>
          </div>
        ) : (
          <div
            style={{
              display: 'flex',
              flexDirection: 'column',
              gap: 16,
              width: '100%',
            }}
          >
            {nodes.map((node, idx) => {
              const activeIdx = Math.min(
                nodes.length - 1,
                Math.floor((frame / Math.max(1, durationInFrames)) * nodes.length)
              );
              const isCurrent = idx === activeIdx;
              return (
                <div
                  key={node}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    padding: '16px 22px',
                    borderRadius: 18,
                    backgroundColor: isCurrent ? palette.surface_alt : palette.background,
                    border: `2px solid ${isCurrent ? palette.accent : palette.surface_alt}`,
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
                    <div
                      style={{
                        width: 38,
                        height: 38,
                        borderRadius: 10,
                        backgroundColor: isCurrent ? palette.accent : palette.surface_alt,
                        color: isCurrent ? '#0B0F14' : palette.ink,
                        display: 'flex',
                        alignItems: 'center',
                        justifyContent: 'center',
                        fontFamily: "'JetBrains Mono', monospace",
                        fontWeight: 800,
                        fontSize: preset.typography.badge_px - 2,
                      }}
                    >
                      {idx + 1}
                    </div>
                    <div>
                      <div
                        style={{
                          fontFamily: "'Plus Jakarta Sans', system-ui, sans-serif",
                          fontWeight: 800,
                          fontSize: preset.typography.body_px - 2,
                          color: palette.ink,
                        }}
                      >
                        {node}
                      </div>
                      <div
                        style={{
                          fontFamily: "'Plus Jakarta Sans', system-ui, sans-serif",
                          fontSize: preset.typography.badge_px - 3,
                          color: palette.muted,
                        }}
                      >
                        {subtitles[idx] || ''}
                      </div>
                    </div>
                  </div>
                  <div
                    style={{
                      width: 14,
                      height: 14,
                      borderRadius: '50%',
                      backgroundColor: isCurrent ? palette.accent_secondary : palette.surface_alt,
                    }}
                  />
                </div>
              );
            })}
          </div>
        )}
      </div>

      {dipDarken > 0.01 && (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            backgroundColor: `rgba(0, 0, 0, ${dipDarken.toFixed(2)})`,
            pointerEvents: 'none',
          }}
        />
      )}
    </div>
  );
};
