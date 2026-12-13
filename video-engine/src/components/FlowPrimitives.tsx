import React from 'react';
import type { PaletteConfig } from '../types';
import { GlassCard } from './MetricPrimitives';

export interface ConnectorLineProps {
  active?: boolean;
  palette: PaletteConfig;
  orientation?: 'vertical' | 'horizontal';
  length?: number;
}

export const ConnectorLine: React.FC<ConnectorLineProps> = ({
  active = false,
  palette,
  orientation = 'vertical',
  length = 18,
}) => {
  const col = active ? palette.accent_secondary : palette.surface_alt;
  return (
    <div
      style={{
        width: orientation === 'vertical' ? 4 : length,
        height: orientation === 'vertical' ? length : 4,
        borderRadius: 999,
        backgroundColor: col,
        alignSelf: 'center',
      }}
    />
  );
};

export interface AnimatedArrowProps {
  active?: boolean;
  palette: PaletteConfig;
  size?: number;
}

export const AnimatedArrow: React.FC<AnimatedArrowProps> = ({
  active = false,
  palette,
  size = 22,
}) => {
  return (
    <span
      style={{
        fontFamily: "'JetBrains Mono', monospace",
        fontSize: size,
        fontWeight: 900,
        color: active ? palette.accent_secondary : palette.muted,
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
      }}
    >
      →
    </span>
  );
};

export interface ProcessStepProps {
  index: number;
  title: string;
  subtitle?: string;
  isCurrent: boolean;
  isCompleted: boolean;
  checkMode?: boolean;
  palette: PaletteConfig;
  bodyFontSize: number;
  badgeFontSize: number;
}

export const ProcessStep: React.FC<ProcessStepProps> = ({
  index,
  title,
  subtitle,
  isCurrent,
  isCompleted,
  checkMode = false,
  palette,
  bodyFontSize,
  badgeFontSize,
}) => {
  const highlighted = isCurrent || (checkMode && isCompleted);
  const badgeBg = checkMode
    ? isCompleted
      ? palette.accent_secondary
      : palette.surface
    : isCurrent
      ? palette.accent
      : palette.surface_alt;

  return (
    <GlassCard
      palette={palette}
      active={highlighted}
      accentColor={checkMode ? palette.accent_secondary : palette.accent}
      padding="15px 20px"
      style={{
        display: 'flex',
        alignItems: 'center',
        justifyContent: 'space-between',
        gap: 16,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 16 }}>
        <div
          style={{
            width: 38,
            height: 38,
            borderRadius: 11,
            backgroundColor: badgeBg,
            color: highlighted ? '#0B0F14' : palette.ink,
            display: 'flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontFamily: "'JetBrains Mono', monospace",
            fontWeight: 900,
            fontSize: badgeFontSize,
            flexShrink: 0,
          }}
        >
          {checkMode && isCompleted ? '✓' : String(index + 1).padStart(2, '0')}
        </div>
        <div>
          <div
            style={{
              fontFamily: "'Plus Jakarta Sans', system-ui, sans-serif",
              fontWeight: 800,
              fontSize: bodyFontSize,
              color: highlighted ? palette.ink : palette.muted,
              lineHeight: 1.28,
            }}
          >
            {title}
          </div>
          {subtitle ? (
            <div
              style={{
                fontFamily: "'Plus Jakarta Sans', system-ui, sans-serif",
                fontSize: badgeFontSize - 1,
                color: palette.muted,
                marginTop: 2,
              }}
            >
              {subtitle}
            </div>
          ) : null}
        </div>
      </div>
      <div
        style={{
          width: 13,
          height: 13,
          borderRadius: '50%',
          backgroundColor: highlighted ? palette.accent_secondary : palette.surface_alt,
          flexShrink: 0,
        }}
      />
    </GlassCard>
  );
};
