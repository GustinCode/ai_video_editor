import React from 'react';
import { Img, staticFile } from 'remotion';
import { ProgressBar } from '../components';
import type { PaletteConfig, PresetConfig } from '../types';

export interface StageHeaderProps {
  preset: PresetConfig;
  palette: PaletteConfig;
  progressRatio: number;
  remainingSec: number;
  brandLogoFileName?: string;
}

export const StageHeader: React.FC<StageHeaderProps> = ({
  preset,
  palette,
  progressRatio,
  remainingSec,
  brandLogoFileName,
}) => {
  return (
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
      <ProgressBar progressRatio={progressRatio} palette={palette} height={6} />

      <div
        style={{
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          {brandLogoFileName ? (
            <Img
              src={staticFile(brandLogoFileName)}
              style={{
                height: 28,
                width: 'auto',
                maxWidth: 120,
                objectFit: 'contain',
                borderRadius: 6,
              }}
            />
          ) : null}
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
        </div>
        <span
          style={{
            fontFamily: "'JetBrains Mono', monospace",
            fontSize: preset.typography.badge_px - 4,
            fontWeight: 700,
            color: palette.accent_secondary,
          }}
        >
          {remainingSec}s
        </span>
      </div>
    </div>
  );
};
