import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import { ARRIVAL_EASE } from '../animations/motion';
import type { PaletteConfig } from '../types';

export interface HighlightedWordProps {
  word: string;
  isHighlighted: boolean;
  fontSize: number;
  palette: PaletteConfig;
  opacity?: number;
  blurPx?: number;
  pillHighlight?: boolean;
}

export const HighlightedWord: React.FC<HighlightedWordProps> = ({
  word,
  isHighlighted,
  fontSize,
  palette,
  opacity = 1,
  blurPx = 0,
  pillHighlight = false,
}) => {
  return (
    <span
      style={{
        fontFamily: "'Syne', 'Space Grotesk', 'Inter', system-ui, sans-serif",
        fontWeight: 900,
        fontSize,
        lineHeight: 1.06,
        letterSpacing: '-0.03em',
        color: isHighlighted
          ? pillHighlight
            ? '#0B0F14'
            : palette.accent
          : palette.ink,
        backgroundColor: isHighlighted && pillHighlight ? palette.accent : 'transparent',
        padding: isHighlighted && pillHighlight ? '2px 14px' : 0,
        borderRadius: isHighlighted && pillHighlight ? 12 : 0,
        opacity,
        filter: blurPx > 0.15 ? `blur(${blurPx.toFixed(1)}px)` : 'none',
      }}
    >
      {word}
    </span>
  );
};

export interface AnimatedTitleProps {
  headline: string;
  highlightWord: string;
  fontSize: number;
  palette: PaletteConfig;
  isFirstBeat: boolean;
  pillHighlight?: boolean;
}

export const AnimatedTitle: React.FC<AnimatedTitleProps> = ({
  headline,
  highlightWord,
  fontSize,
  palette,
  isFirstBeat,
  pillHighlight = false,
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

        const staggerFrames = Math.round(idx * 0.067 * fps);
        const durationFrames = Math.max(3, Math.round(0.14 * fps));

        const opacity = isFirstBeat
          ? 1
          : interpolate(frame, [staggerFrames, staggerFrames + durationFrames], [0, 1], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
              easing: ARRIVAL_EASE,
            });

        const blurPx = isFirstBeat
          ? 0
          : interpolate(frame, [staggerFrames, staggerFrames + durationFrames], [6, 0], {
              extrapolateLeft: 'clamp',
              extrapolateRight: 'clamp',
              easing: ARRIVAL_EASE,
            });

        return (
          <HighlightedWord
            key={`${word}-${idx}`}
            word={word}
            isHighlighted={isHighlighted}
            fontSize={fontSize}
            palette={palette}
            opacity={opacity}
            blurPx={blurPx}
            pillHighlight={pillHighlight}
          />
        );
      })}
    </div>
  );
};
