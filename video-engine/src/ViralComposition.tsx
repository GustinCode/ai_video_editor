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
import { TransitionOverlay } from './components';
import { BeatStageShell } from './composition/BeatStageShell';
import { StageHeader } from './composition/StageHeader';
import { DynamicCaptions } from './DynamicCaptions';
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
  brandLogoFileName,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const progressRatio = Math.min(1, Math.max(0, frame / Math.max(1, durationInFrames - 1)));
  const gridDrift = interpolate(frame, [0, durationInFrames], [0, -48], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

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
      <AbsoluteFill
        style={{
          backgroundImage: `radial-gradient(${palette.surface_alt} 1.5px, transparent 1.5px)`,
          backgroundSize: '36px 36px',
          translate: `0px ${gridDrift.toFixed(1)}px`,
          opacity: 0.55,
        }}
      />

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

      {audioFileName ? <Audio src={staticFile(audioFileName)} /> : null}

      <StageHeader
        preset={preset}
        palette={palette}
        progressRatio={progressRatio}
        remainingSec={Math.ceil((durationInFrames - frame) / fps)}
        brandLogoFileName={brandLogoFileName}
      />

      {beats.map((beat, idx) => {
        const hasIrFrames =
          typeof beat.startFrame === 'number' && typeof beat.endFrame === 'number';
        const fromFrame = hasIrFrames
          ? Math.max(0, beat.startFrame!)
          : Math.max(0, Math.round(beat.startSec * fps));
        const endFrame = hasIrFrames
          ? Math.min(durationInFrames, Math.max(fromFrame + 1, beat.endFrame!))
          : idx === beats.length - 1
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
            <BeatStageShell
              beat={beat}
              beatIndex={idx}
              totalBeats={beats.length}
              durationInFrames={beatDurationFrames}
              preset={preset}
              palette={palette}
              nodes={nodes}
              subtitles={subtitles}
              manimFileName={manimFileName}
              brandLogoFileName={brandLogoFileName}
              topic={topic}
            />
          </Sequence>
        );
      })}

      <DynamicCaptions captions={captions} preset={preset} palette={palette} />

      <TransitionOverlay floodColor={palette.accent} floodOpacity={floodOpacity} />
    </AbsoluteFill>
  );
};
