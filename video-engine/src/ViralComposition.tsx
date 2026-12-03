import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Easing,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { DynamicCaptions } from './DynamicCaptions';
import { BeatStage } from './HyperFramesMotion';
import type { ViralCompositionProps } from './types';

export const ViralComposition: React.FC<ViralCompositionProps> = ({
  topic,
  preset,
  palette,
  nodes,
  subtitles,
  beats,
  captions,
  audioFileName,
  manimFileName,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const progressRatio = Math.min(1, Math.max(0, frame / Math.max(1, durationInFrames - 1)));
  const gridDrift = interpolate(frame, [0, durationInFrames], [0, -48], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  // Flash sutil de colour_flood nos últimos quadros de payoff
  const floodOpacity = interpolate(
    frame,
    [Math.max(0, durationInFrames - Math.round(0.35 * fps)), durationInFrames],
    [0, 0.08],
    {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: Easing.inOut(Easing.quad),
    }
  );

  return (
    <AbsoluteFill
      style={{
        backgroundColor: palette.background,
        overflow: 'hidden',
      }}
    >
      {/* Textura geométrica editorial discreta (zero gradiente roxo/azul genérico) */}
      <AbsoluteFill
        style={{
          backgroundImage: `radial-gradient(${palette.surface_alt} 1.5px, transparent 1.5px)`,
          backgroundSize: '36px 36px',
          translate: `0px ${gridDrift.toFixed(1)}px`,
          opacity: 0.55,
        }}
      />

      {/* Luz de recorte editorial no canto superior */}
      <div
        style={{
          position: 'absolute',
          top: -preset.height * 0.15,
          right: -preset.width * 0.2,
          width: preset.width * 0.75,
          height: preset.width * 0.75,
          borderRadius: '50%',
          background: `radial-gradient(circle, ${palette.accent}22 0%, transparent 70%)`,
          pointerEvents: 'none',
        }}
      />

      {/* Áudio narrado sincronizado */}
      {audioFileName ? <Audio src={staticFile(audioFileName)} /> : null}

      {/* Barra superior dentro da Safe Zone (progresso + tag do tema) */}
      <div
        style={{
          position: 'absolute',
          left: preset.content_box.x,
          top: preset.content_box.y,
          width: preset.content_box.width,
          display: 'flex',
          flexDirection: 'column',
          gap: 14,
          zIndex: 30,
        }}
      >
        <div
          style={{
            width: '100%',
            height: 6,
            borderRadius: 999,
            backgroundColor: palette.surface_alt,
            overflow: 'hidden',
          }}
        >
          <div
            style={{
              width: `${(progressRatio * 100).toFixed(2)}%`,
              height: '100%',
              backgroundColor: palette.accent,
              borderRadius: 999,
            }}
          />
        </div>

        <div
          style={{
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
          }}
        >
          <span
            style={{
              fontFamily: "'JetBrains Mono', monospace",
              fontSize: preset.typography.badge_px - 4,
              fontWeight: 700,
              color: palette.muted,
              letterSpacing: '0.05em',
              textTransform: 'uppercase',
            }}
          >
            {preset.aspect_ratio} • {palette.name.toUpperCase()}
          </span>
          <span
            style={{
              fontFamily: "'JetBrains Mono', monospace",
              fontSize: preset.typography.badge_px - 4,
              fontWeight: 700,
              color: palette.accent_secondary,
            }}
          >
            {Math.ceil((durationInFrames - frame) / fps)}s
          </span>
        </div>
      </div>

      {/* Sequenciamento exato de cenas (Beats) */}
      {beats.map((beat, idx) => {
        const fromFrame = Math.max(0, Math.round(beat.startSec * fps));
        const endFrame =
          idx === beats.length - 1
            ? durationInFrames
            : Math.max(fromFrame + 1, Math.round(beat.endSec * fps));
        const beatDurationFrames = Math.max(1, endFrame - fromFrame);

        return (
          <Sequence
            key={`${beat.id}-${idx}`}
            from={fromFrame}
            durationInFrames={beatDurationFrames}
            name={beat.id}
          >
            <BeatStage
              beat={beat}
              beatIndex={idx}
              totalBeats={beats.length}
              durationInFrames={beatDurationFrames}
              preset={preset}
              palette={palette}
              nodes={nodes}
              subtitles={subtitles}
              manimFileName={manimFileName}
              topic={topic}
            />
          </Sequence>
        );
      })}

      {/* Legendas Dinâmicas por Palavra (WhisperX + @remotion/captions) */}
      <DynamicCaptions captions={captions} preset={preset} palette={palette} />

      {floodOpacity > 0.005 && (
        <AbsoluteFill
          style={{
            backgroundColor: palette.accent,
            opacity: floodOpacity,
            pointerEvents: 'none',
          }}
        />
      )}
    </AbsoluteFill>
  );
};
