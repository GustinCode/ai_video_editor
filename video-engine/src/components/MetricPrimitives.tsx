import React from 'react';
import { interpolate, useCurrentFrame, useVideoConfig } from 'remotion';
import { ARRIVAL_EASE } from '../animations/motion';
import type { PaletteConfig } from '../types';

export interface GlassCardProps {
  palette: PaletteConfig;
  active?: boolean;
  accentColor?: string;
  padding?: string | number;
  style?: React.CSSProperties;
  children: React.ReactNode;
}

export const GlassCard: React.FC<GlassCardProps> = ({
  palette,
  active = false,
  accentColor,
  padding = 20,
  style,
  children,
}) => {
  const borderCol = active ? accentColor || palette.accent : palette.surface_alt;
  return (
    <div
      style={{
        backgroundColor: active ? palette.surface_alt : palette.background,
        borderRadius: 20,
        border: `2px solid ${borderCol}`,
        padding,
        boxShadow: active ? '0 14px 32px rgba(0, 0, 0, 0.28)' : 'none',
        ...style,
      }}
    >
      {children}
    </div>
  );
};

export interface IconLabelProps {
  label: string;
  iconText?: string;
  palette: PaletteConfig;
  accentColor?: string;
  fontSize?: number;
}

export const IconLabel: React.FC<IconLabelProps> = ({
  label,
  iconText,
  palette,
  accentColor,
  fontSize = 22,
}) => {
  const dotCol = accentColor || palette.accent;
  return (
    <div
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        gap: 10,
        padding: '8px 16px',
        borderRadius: 999,
        backgroundColor: palette.surface_alt,
        border: `1.5px solid ${dotCol}66`,
      }}
    >
      {iconText ? (
        <span
          style={{
            fontFamily: "'JetBrains Mono', monospace",
            fontWeight: 900,
            fontSize,
            color: dotCol,
          }}
        >
          {iconText}
        </span>
      ) : (
        <span
          style={{
            width: 10,
            height: 10,
            borderRadius: '50%',
            backgroundColor: dotCol,
            flexShrink: 0,
          }}
        />
      )}
      <span
        style={{
          fontFamily: "'JetBrains Mono', monospace",
          fontSize,
          fontWeight: 700,
          letterSpacing: '0.05em',
          color: palette.ink,
          textTransform: 'uppercase',
        }}
      >
        {label}
      </span>
    </div>
  );
};

export interface ProgressBarProps {
  progressRatio: number;
  palette: PaletteConfig;
  fillColor?: string;
  height?: number;
}

export const ProgressBar: React.FC<ProgressBarProps> = ({
  progressRatio,
  palette,
  fillColor,
  height = 8,
}) => {
  const clamped = Math.min(1, Math.max(0, progressRatio));
  return (
    <div
      style={{
        width: '100%',
        height,
        borderRadius: 999,
        backgroundColor: palette.surface_alt,
        overflow: 'hidden',
      }}
    >
      <div
        style={{
          width: `${(clamped * 100).toFixed(2)}%`,
          height: '100%',
          backgroundColor: fillColor || palette.accent,
          borderRadius: 999,
        }}
      />
    </div>
  );
};

export interface NumberCounterProps {
  targetValue?: number;
  fallbackText: string;
  unit?: string;
  fontSize: number;
  color: string;
  isFirstBeat?: boolean;
}

export const NumberCounter: React.FC<NumberCounterProps> = ({
  targetValue,
  fallbackText,
  unit = '',
  fontSize,
  color,
  isFirstBeat = false,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  if (typeof targetValue !== 'number' || Number.isNaN(targetValue)) {
    return (
      <span
        style={{
          fontFamily: "'JetBrains Mono', monospace",
          fontWeight: 900,
          fontSize,
          color,
        }}
      >
        {fallbackText}
      </span>
    );
  }

  const animFrames = Math.max(6, Math.round(0.55 * fps));
  const val = isFirstBeat
    ? targetValue
    : interpolate(frame, [0, animFrames], [0, targetValue], {
        extrapolateLeft: 'clamp',
        extrapolateRight: 'clamp',
        easing: ARRIVAL_EASE,
      });

  const formatted = Number.isInteger(targetValue) ? `${Math.round(val)}` : val.toFixed(1);

  return (
    <span
      style={{
        fontFamily: "'JetBrains Mono', monospace",
        fontWeight: 900,
        fontSize,
        color,
      }}
    >
      {formatted}
      {unit}
    </span>
  );
};
