import React from 'react';
import { Img, OffthreadVideo, interpolate, staticFile, useCurrentFrame } from 'remotion';
import { ARRIVAL_EASE } from '../animations/motion';
import type { PaletteConfig, UiPanelRowData } from '../types';
import { GlassCard, ProgressBar } from './MetricPrimitives';

export interface SplitScreenProps {
  left: React.ReactNode;
  right: React.ReactNode;
  gap?: number;
}

export const SplitScreen: React.FC<SplitScreenProps> = ({ left, right, gap = 18 }) => {
  return (
    <div
      style={{
        display: 'grid',
        gridTemplateColumns: '1fr 1fr',
        gap,
        width: '100%',
        height: '100%',
        alignItems: 'stretch',
      }}
    >
      {left}
      {right}
    </div>
  );
};

export interface ComparisonRevealProps {
  leftTitle: string;
  leftItems: string[];
  rightTitle: string;
  rightItems: string[];
  revealTriggerFrame: number;
  palette: PaletteConfig;
  bodyFontSize: number;
  badgeFontSize: number;
}

export const ComparisonReveal: React.FC<ComparisonRevealProps> = ({
  leftTitle,
  leftItems,
  rightTitle,
  rightItems,
  revealTriggerFrame,
  palette,
  bodyFontSize,
  badgeFontSize,
}) => {
  const frame = useCurrentFrame();
  const revealProgress = interpolate(
    frame,
    [Math.max(0, revealTriggerFrame - 6), revealTriggerFrame + 8],
    [0.72, 1],
    {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
      easing: ARRIVAL_EASE,
    }
  );
  const rightActive = frame >= revealTriggerFrame;

  const leftCol = (
    <GlassCard
      palette={palette}
      active={false}
      style={{
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
        gap: 14,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
        <span
          style={{
            width: 30,
            height: 30,
            borderRadius: 8,
            backgroundColor: 'rgba(255, 90, 54, 0.18)',
            color: '#FF5A36',
            display: 'inline-flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontWeight: 900,
            fontSize: badgeFontSize,
          }}
        >
          ✕
        </span>
        <span
          style={{
            fontFamily: "'JetBrains Mono', monospace",
            fontSize: badgeFontSize - 1,
            fontWeight: 800,
            color: palette.muted,
            textTransform: 'uppercase',
          }}
        >
          {leftTitle}
        </span>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12, flex: 1, justifyContent: 'center' }}>
        {leftItems.map((pt, i) => (
          <div
            key={`${pt}-${i}`}
            style={{
              padding: '12px 14px',
              borderRadius: 14,
              backgroundColor: palette.surface,
              fontFamily: "'Plus Jakarta Sans', system-ui, sans-serif",
              fontSize: bodyFontSize,
              fontWeight: 700,
              color: palette.muted,
              lineHeight: 1.3,
            }}
          >
            {pt}
          </div>
        ))}
      </div>
    </GlassCard>
  );

  const rightCol = (
    <GlassCard
      palette={palette}
      active={rightActive}
      accentColor={palette.accent_secondary}
      style={{
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'space-between',
        gap: 14,
        opacity: revealProgress,
      }}
    >
      <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
        <span
          style={{
            width: 30,
            height: 30,
            borderRadius: 8,
            backgroundColor: palette.accent_secondary,
            color: '#0B0F14',
            display: 'inline-flex',
            alignItems: 'center',
            justifyContent: 'center',
            fontWeight: 900,
            fontSize: badgeFontSize,
          }}
        >
          ✓
        </span>
        <span
          style={{
            fontFamily: "'JetBrains Mono', monospace",
            fontSize: badgeFontSize - 1,
            fontWeight: 800,
            color: palette.ink,
            textTransform: 'uppercase',
          }}
        >
          {rightTitle}
        </span>
      </div>
      <div style={{ display: 'flex', flexDirection: 'column', gap: 12, flex: 1, justifyContent: 'center' }}>
        {rightItems.map((pt, i) => (
          <div
            key={`${pt}-${i}`}
            style={{
              padding: '12px 14px',
              borderRadius: 14,
              backgroundColor: palette.background,
              borderLeft: `4px solid ${palette.accent_secondary}`,
              fontFamily: "'Plus Jakarta Sans', system-ui, sans-serif",
              fontSize: bodyFontSize,
              fontWeight: 800,
              color: palette.ink,
              lineHeight: 1.3,
            }}
          >
            {pt}
          </div>
        ))}
      </div>
    </GlassCard>
  );

  return <SplitScreen left={leftCol} right={rightCol} />;
};

export interface ImageWithParallaxProps {
  fileName: string;
  durationInFrames: number;
  captionText?: string;
  palette: PaletteConfig;
  captionFontSize: number;
}

export const ImageWithParallax: React.FC<ImageWithParallaxProps> = ({
  fileName,
  durationInFrames,
  captionText,
  palette,
  captionFontSize,
}) => {
  const frame = useCurrentFrame();
  const scale = interpolate(frame, [0, Math.max(1, durationInFrames)], [1.0, 1.055], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const panY = interpolate(frame, [0, Math.max(1, durationInFrames)], [0, -10], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <div
      style={{
        width: '100%',
        height: '100%',
        borderRadius: 20,
        overflow: 'hidden',
        position: 'relative',
        backgroundColor: palette.background,
      }}
    >
      <Img
        src={staticFile(fileName)}
        style={{
          width: '100%',
          height: '100%',
          objectFit: 'cover',
          transform: `scale(${scale.toFixed(4)}) translateY(${panY.toFixed(1)}px)`,
        }}
      />
      {captionText ? (
        <div
          style={{
            position: 'absolute',
            left: 18,
            right: 18,
            bottom: 18,
            padding: '14px 20px',
            borderRadius: 16,
            backgroundColor: 'rgba(11, 15, 20, 0.86)',
            border: `1.5px solid ${palette.accent_secondary}88`,
            fontFamily: "'Plus Jakarta Sans', 'Inter', system-ui, sans-serif",
            fontSize: captionFontSize,
            fontWeight: 700,
            color: palette.ink,
            lineHeight: 1.32,
          }}
        >
          {captionText}
        </div>
      ) : null}
    </div>
  );
};

export interface VideoCropProps {
  fileName: string;
  badgeText?: string;
  captionText?: string;
  palette: PaletteConfig;
  badgeFontSize: number;
}

export const VideoCrop: React.FC<VideoCropProps> = ({
  fileName,
  badgeText,
  captionText,
  palette,
  badgeFontSize,
}) => {
  return (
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
        src={staticFile(fileName)}
        muted
        style={{
          width: '100%',
          height: '100%',
          objectFit: 'cover',
        }}
      />
      {badgeText ? (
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
            fontSize: badgeFontSize,
            color: palette.accent_secondary,
            fontWeight: 700,
          }}
        >
          {badgeText}
        </div>
      ) : null}
      {captionText ? (
        <div
          style={{
            position: 'absolute',
            left: 16,
            bottom: 14,
            right: badgeText ? 180 : 16,
            padding: '10px 16px',
            borderRadius: 14,
            backgroundColor: 'rgba(11, 15, 20, 0.84)',
            color: palette.ink,
            fontFamily: "'Plus Jakarta Sans', system-ui, sans-serif",
            fontSize: badgeFontSize + 2,
            fontWeight: 700,
          }}
        >
          {captionText}
        </div>
      ) : null}
    </div>
  );
};

export interface DashboardPanelProps {
  title: string;
  rows: UiPanelRowData[];
  activeRowIndex: number;
  palette: PaletteConfig;
  bodyFontSize: number;
  badgeFontSize: number;
}

export const DashboardPanel: React.FC<DashboardPanelProps> = ({
  title,
  rows,
  activeRowIndex,
  palette,
  bodyFontSize,
  badgeFontSize,
}) => {
  const severityColor = (sev?: string) => {
    if (sev === 'critical') return '#FF5A36';
    if (sev === 'warn') return '#F5A524';
    if (sev === 'ok') return '#19C37D';
    return palette.accent;
  };

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        gap: 14,
        width: '100%',
        height: '100%',
        justifyContent: 'center',
      }}
    >
      <div
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '10px 16px',
          borderRadius: 14,
          backgroundColor: palette.background,
          border: `1.5px solid ${palette.surface_alt}`,
        }}
      >
        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <span style={{ width: 10, height: 10, borderRadius: '50%', backgroundColor: '#FF5A36' }} />
          <span style={{ width: 10, height: 10, borderRadius: '50%', backgroundColor: '#F5A524' }} />
          <span style={{ width: 10, height: 10, borderRadius: '50%', backgroundColor: '#19C37D' }} />
        </div>
        <span
          style={{
            fontFamily: "'JetBrains Mono', monospace",
            fontSize: badgeFontSize - 1,
            fontWeight: 800,
            color: palette.muted,
            letterSpacing: '0.06em',
          }}
        >
          {title}
        </span>
      </div>

      {rows.map((row, idx) => {
        const isCurrent = idx === activeRowIndex;
        const sevCol = severityColor(row.severity);
        return (
          <GlassCard
            key={`${row.label}-${idx}`}
            palette={palette}
            active={isCurrent}
            accentColor={sevCol}
            padding="14px 18px"
            style={{
              display: 'flex',
              flexDirection: 'column',
              gap: 10,
            }}
          >
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 12 }}>
              <span
                style={{
                  fontFamily: "'Plus Jakarta Sans', system-ui, sans-serif",
                  fontWeight: 800,
                  fontSize: bodyFontSize,
                  color: palette.ink,
                }}
              >
                {row.label}
              </span>
              <span
                style={{
                  padding: '4px 12px',
                  borderRadius: 999,
                  backgroundColor: `${sevCol}22`,
                  border: `1.5px solid ${sevCol}`,
                  fontFamily: "'JetBrains Mono', monospace",
                  fontSize: badgeFontSize - 2,
                  fontWeight: 800,
                  color: sevCol,
                  flexShrink: 0,
                }}
              >
                {row.status}
              </span>
            </div>
            {typeof row.load_pct === 'number' ? (
              <ProgressBar
                progressRatio={row.load_pct / 100}
                palette={palette}
                fillColor={sevCol}
                height={7}
              />
            ) : null}
          </GlassCard>
        );
      })}
    </div>
  );
};

export interface TransitionOverlayProps {
  dipDarkenOpacity?: number;
  floodColor?: string;
  floodOpacity?: number;
}

export const TransitionOverlay: React.FC<TransitionOverlayProps> = ({
  dipDarkenOpacity = 0,
  floodColor,
  floodOpacity = 0,
}) => {
  return (
    <>
      {dipDarkenOpacity > 0.01 ? (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            backgroundColor: `rgba(0, 0, 0, ${dipDarkenOpacity.toFixed(2)})`,
            pointerEvents: 'none',
          }}
        />
      ) : null}
      {floodColor && floodOpacity > 0.005 ? (
        <div
          style={{
            position: 'absolute',
            inset: 0,
            backgroundColor: floodColor,
            opacity: floodOpacity,
            pointerEvents: 'none',
          }}
        />
      ) : null}
    </>
  );
};
