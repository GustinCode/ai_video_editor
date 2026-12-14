import React from 'react';
import { Img, interpolate, staticFile, useCurrentFrame } from 'remotion';
import {
  ARRIVAL_EASE,
  resolveActiveStepFromSync,
  resolveRevealTriggerFrame,
} from '../animations/motion';
import {
  AnimatedArrow,
  AnimatedTitle,
  ComparisonReveal,
  ConnectorLine,
  DashboardPanel,
  GlassCard,
  IconLabel,
  ImageWithParallax,
  NumberCounter,
  ProcessStep,
  ProgressBar,
  VideoCrop,
} from '../components';
import type { BeatItem, PaletteConfig, PresetConfig } from '../types';

export interface SceneTemplateProps {
  beat: BeatItem;
  beatIndex: number;
  totalBeats: number;
  durationInFrames: number;
  preset: PresetConfig;
  palette: PaletteConfig;
  nodes: string[];
  subtitles: string[];
  manimFileName: string;
  brandLogoFileName?: string;
  topic: string;
}

export const HeroKineticTemplate: React.FC<SceneTemplateProps> = ({
  beat,
  beatIndex,
  durationInFrames,
  preset,
  palette,
  nodes,
  subtitles,
  topic,
}) => {
  const frame = useCurrentFrame();
  const isFirstBeat = beatIndex === 0;

  if (beat.mediaFileName) {
    return (
      <ImageWithParallax
        fileName={beat.mediaFileName}
        durationInFrames={durationInFrames}
        captionText={beat.secondary || topic}
        palette={palette}
        captionFontSize={preset.typography.body_px - 4}
      />
    );
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18, width: '100%' }}>
      <div
        style={{
          fontFamily: "'Plus Jakarta Sans', 'Inter', system-ui, sans-serif",
          fontSize: preset.typography.body_px,
          fontWeight: 700,
          color: palette.muted,
          lineHeight: 1.35,
        }}
      >
        {beat.secondary || topic}
      </div>
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: '1fr 1fr',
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
                easing: ARRIVAL_EASE,
              });
          const accent = idx % 2 === 0 ? palette.accent : palette.accent_secondary;

          return (
            <GlassCard
              key={node}
              palette={palette}
              active
              accentColor={accent}
              padding="18px 20px"
              style={{
                borderLeft: `5px solid ${accent}`,
                opacity: itemProgress,
              }}
            >
              <div
                style={{
                  fontFamily: "'JetBrains Mono', monospace",
                  fontSize: preset.typography.badge_px - 4,
                  color: accent,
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
            </GlassCard>
          );
        })}
      </div>
    </div>
  );
};

export const KineticTypographyTemplate: React.FC<SceneTemplateProps> = ({
  beat,
  beatIndex,
  durationInFrames,
  preset,
  palette,
  topic,
}) => {
  const frame = useCurrentFrame();
  const isFirstBeat = beatIndex === 0;
  const pills = beat.pills && beat.pills.length > 0 ? beat.pills : ['FOCO DIRETO', 'PASSO A PASSO'];
  const activeIdx = resolveActiveStepFromSync(frame, durationInFrames, pills.length, beat.syncMarkers);

  return (
    <div
      style={{
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'center',
        gap: 22,
        width: '100%',
        height: '100%',
      }}
    >
      <AnimatedTitle
        headline={beat.headline}
        highlightWord={beat.highlight_word}
        fontSize={Math.round(preset.typography.hero_title_px * 0.92)}
        palette={palette}
        isFirstBeat={isFirstBeat}
        pillHighlight
      />
      {beat.secondary || topic ? (
        <div
          style={{
            fontFamily: "'Plus Jakarta Sans', 'Inter', system-ui, sans-serif",
            fontSize: preset.typography.body_px,
            fontWeight: 700,
            color: palette.muted,
            lineHeight: 1.36,
          }}
        >
          {beat.secondary || topic}
        </div>
      ) : null}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 12 }}>
        {pills.map((pill, idx) => (
          <IconLabel
            key={`${pill}-${idx}`}
            label={pill}
            palette={palette}
            accentColor={idx === activeIdx ? palette.accent : palette.accent_secondary}
            fontSize={preset.typography.badge_px - 4}
          />
        ))}
      </div>
    </div>
  );
};

export const ManimExplainerTemplate: React.FC<SceneTemplateProps> = ({
  beat,
  manimFileName,
  preset,
  palette,
  nodes,
  subtitles,
  durationInFrames,
  beatIndex,
  totalBeats,
  topic,
}) => {
  if (!manimFileName) {
    return (
      <SplitCardsTemplate
        beat={beat}
        beatIndex={beatIndex}
        totalBeats={totalBeats}
        durationInFrames={durationInFrames}
        preset={preset}
        palette={palette}
        nodes={nodes}
        subtitles={subtitles}
        manimFileName={manimFileName}
        topic={topic}
      />
    );
  }
  return (
    <VideoCrop
      fileName={manimFileName}
      badgeText="MANIM ENGINE"
      captionText={beat.secondary}
      palette={palette}
      badgeFontSize={preset.typography.badge_px - 4}
    />
  );
};

export const MediaShowcaseTemplate: React.FC<SceneTemplateProps> = (props) => {
  const { beat, durationInFrames, preset, palette } = props;
  if (!beat.mediaFileName) {
    return <SplitCardsTemplate {...props} />;
  }
  if (beat.mediaType === 'video') {
    return (
      <VideoCrop
        fileName={beat.mediaFileName}
        badgeText="B-ROLL REAL"
        captionText={beat.secondary}
        palette={palette}
        badgeFontSize={preset.typography.badge_px - 4}
      />
    );
  }
  return (
    <div
      style={{
        width: '100%',
        height: '100%',
        transform: 'perspective(1200px) rotateY(-2deg)',
        transformOrigin: 'center',
        filter: 'drop-shadow(0 26px 32px rgba(11,29,51,0.55))',
      }}
    >
      <ImageWithParallax
        fileName={beat.mediaFileName}
        durationInFrames={durationInFrames}
        captionText={beat.secondary}
        palette={palette}
        captionFontSize={preset.typography.body_px - 4}
      />
    </div>
  );
};

export const BeforeAfterTemplate: React.FC<SceneTemplateProps> = ({
  beat,
  durationInFrames,
  preset,
  palette,
  nodes,
  subtitles,
}) => {
  const leftTitle = beat.leftLabel || 'ANTES / MITO';
  const rightTitle = beat.rightLabel || 'DEPOIS / NA PRÁTICA';
  const leftList =
    beat.leftPoints && beat.leftPoints.length > 0
      ? beat.leftPoints
      : [nodes[0] || 'Abordagem manual', subtitles[0] || 'Baixa previsibilidade'];
  const rightList =
    beat.rightPoints && beat.rightPoints.length > 0
      ? beat.rightPoints
      : [nodes[nodes.length - 1] || 'Fluxo estruturado', subtitles[subtitles.length - 1] || 'Alta retenção'];
  const triggerFrame = resolveRevealTriggerFrame(durationInFrames, beat.syncMarkers);

  return (
    <ComparisonReveal
      leftTitle={leftTitle}
      leftItems={leftList}
      rightTitle={rightTitle}
      rightItems={rightList}
      revealTriggerFrame={triggerFrame}
      palette={palette}
      bodyFontSize={preset.typography.body_px - 4}
      badgeFontSize={preset.typography.badge_px - 2}
    />
  );
};

export const UiAnimationTemplate: React.FC<SceneTemplateProps> = ({
  beat,
  durationInFrames,
  preset,
  palette,
  nodes,
  subtitles,
}) => {
  const frame = useCurrentFrame();
  const rows =
    beat.uiRows && beat.uiRows.length > 0
      ? beat.uiRows
      : nodes.slice(0, 3).map((n, i) => ({
          label: n,
          status: (subtitles[i] || 'VERIFICAR').toUpperCase(),
          severity: i === 0 ? ('warn' as const) : ('info' as const),
        }));
  const activeIdx = resolveActiveStepFromSync(frame, durationInFrames, rows.length, beat.syncMarkers);

  return (
    <DashboardPanel
      title={beat.uiTitle || 'PAINEL DE INSPEÇÃO TÉCNICA'}
      rows={rows}
      activeRowIndex={activeIdx}
      palette={palette}
      bodyFontSize={preset.typography.body_px - 3}
      badgeFontSize={preset.typography.badge_px - 2}
    />
  );
};

export const DynamicInfographicTemplate: React.FC<SceneTemplateProps> = ({
  beat,
  beatIndex,
  durationInFrames,
  preset,
  palette,
  nodes,
  subtitles,
}) => {
  const frame = useCurrentFrame();
  const isFirstBeat = beatIndex === 0;

  if (beat.metricItems && beat.metricItems.length > 0) {
    const activeIdx = resolveActiveStepFromSync(
      frame,
      durationInFrames,
      beat.metricItems.length,
      beat.syncMarkers
    );
    return (
      <div
        style={{
          display: 'grid',
          gridTemplateColumns: beat.metricItems.length >= 2 ? '1fr 1fr' : '1fr',
          gap: 16,
          width: '100%',
        }}
      >
        {beat.metricItems.map((m, idx) => (
          <GlassCard
            key={`${m.label}-${idx}`}
            palette={palette}
            active={idx === activeIdx}
            accentColor={idx % 2 === 0 ? palette.accent : palette.accent_secondary}
            style={{ display: 'flex', flexDirection: 'column', gap: 12 }}
          >
            <NumberCounter
              targetValue={m.numeric_target}
              fallbackText={m.value_text}
              unit={m.unit}
              fontSize={preset.typography.section_title_px - 2}
              color={idx % 2 === 0 ? palette.accent : palette.accent_secondary}
              isFirstBeat={isFirstBeat}
            />
            <div
              style={{
                fontFamily: "'Plus Jakarta Sans', system-ui, sans-serif",
                fontWeight: 800,
                fontSize: preset.typography.body_px - 3,
                color: palette.ink,
              }}
            >
              {m.label}
            </div>
            {typeof m.progress_pct === 'number' ? (
              <ProgressBar
                progressRatio={m.progress_pct / 100}
                palette={palette}
                fillColor={idx % 2 === 0 ? palette.accent : palette.accent_secondary}
              />
            ) : null}
          </GlassCard>
        ))}
      </div>
    );
  }

  const items = beat.bullets && beat.bullets.length > 0 ? beat.bullets.slice(0, 4) : nodes;
  const activeIdx = resolveActiveStepFromSync(frame, durationInFrames, items.length, beat.syncMarkers);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 14, width: '100%' }}>
      {items.map((item, idx) => (
        <ProcessStep
          key={`${item}-${idx}`}
          index={idx}
          title={item}
          subtitle={beat.bullets && beat.bullets.length > 0 ? undefined : subtitles[idx]}
          isCurrent={idx === activeIdx}
          isCompleted={idx <= activeIdx}
          palette={palette}
          bodyFontSize={preset.typography.body_px - 2}
          badgeFontSize={preset.typography.badge_px - 2}
        />
      ))}
    </div>
  );
};

export const ProcessTimelineTemplate: React.FC<SceneTemplateProps> = ({
  beat,
  durationInFrames,
  preset,
  palette,
  nodes,
  subtitles,
}) => {
  const frame = useCurrentFrame();
  const steps = beat.bullets && beat.bullets.length > 0 ? beat.bullets.slice(0, 4) : nodes.slice(0, 4);
  const activeIdx = resolveActiveStepFromSync(frame, durationInFrames, steps.length, beat.syncMarkers);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 8, width: '100%' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 6 }}>
        {steps.map((_, idx) => (
          <React.Fragment key={idx}>
            <span
              style={{
                padding: '4px 10px',
                borderRadius: 999,
                backgroundColor: idx <= activeIdx ? palette.accent : palette.surface_alt,
                color: idx <= activeIdx ? '#0B0F14' : palette.muted,
                fontFamily: "'JetBrains Mono', monospace",
                fontWeight: 900,
                fontSize: preset.typography.badge_px - 5,
              }}
            >
              0{idx + 1}
            </span>
            {idx < steps.length - 1 ? (
              <AnimatedArrow active={idx < activeIdx} palette={palette} size={18} />
            ) : null}
          </React.Fragment>
        ))}
      </div>
      {steps.map((step, idx) => (
        <React.Fragment key={`${step}-${idx}`}>
          <ProcessStep
            index={idx}
            title={step}
            subtitle={beat.bullets && beat.bullets.length > 0 ? undefined : subtitles[idx]}
            isCurrent={idx === activeIdx}
            isCompleted={idx <= activeIdx}
            palette={palette}
            bodyFontSize={preset.typography.body_px - 3}
            badgeFontSize={preset.typography.badge_px - 2}
          />
          {idx < steps.length - 1 ? (
            <ConnectorLine active={idx < activeIdx} palette={palette} length={10} />
          ) : null}
        </React.Fragment>
      ))}
    </div>
  );
};

export const ChecklistStepsTemplate: React.FC<SceneTemplateProps> = ({
  beat,
  durationInFrames,
  preset,
  palette,
  nodes,
}) => {
  const frame = useCurrentFrame();
  const items = beat.bullets && beat.bullets.length > 0 ? beat.bullets.slice(0, 4) : nodes.slice(0, 4);
  const activeIdx = resolveActiveStepFromSync(frame, durationInFrames, items.length, beat.syncMarkers);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 14, width: '100%' }}>
      {items.map((item, idx) => (
        <ProcessStep
          key={`${item}-${idx}`}
          index={idx}
          title={item}
          isCurrent={idx === activeIdx}
          isCompleted={idx <= activeIdx}
          checkMode
          palette={palette}
          bodyFontSize={preset.typography.body_px - 3}
          badgeFontSize={preset.typography.badge_px - 2}
        />
      ))}
    </div>
  );
};

export const SplitCardsTemplate: React.FC<SceneTemplateProps> = ({
  beat,
  durationInFrames,
  preset,
  palette,
  nodes,
  subtitles,
}) => {
  const frame = useCurrentFrame();
  const items = beat.bullets && beat.bullets.length > 0 ? beat.bullets.slice(0, 4) : nodes;
  const activeIdx = resolveActiveStepFromSync(frame, durationInFrames, items.length, beat.syncMarkers);

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 15, width: '100%' }}>
      {items.map((node, idx) => (
        <ProcessStep
          key={`${node}-${idx}`}
          index={idx}
          title={node}
          subtitle={beat.bullets && beat.bullets.length > 0 ? undefined : subtitles[idx]}
          isCurrent={idx === activeIdx}
          isCompleted={idx <= activeIdx}
          palette={palette}
          bodyFontSize={preset.typography.body_px - 2}
          badgeFontSize={preset.typography.badge_px - 2}
        />
      ))}
    </div>
  );
};

export const PayoffCtaTemplate: React.FC<SceneTemplateProps> = ({
  beat,
  preset,
  palette,
  brandLogoFileName,
}) => {
  const ctaButtonLabel = beat.ctaButton || 'Link direto na bio';
  const ctaPills =
    beat.pills && beat.pills.length > 0
      ? beat.pills
      : ['RESUMO DIRETO', 'PASSO A PASSO', 'COMPARTILHE'];

  return (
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
      {brandLogoFileName ? (
        <Img
          src={staticFile(brandLogoFileName)}
          style={{
            height: 58,
            width: 'auto',
            maxWidth: 220,
            objectFit: 'contain',
          }}
        />
      ) : null}
      <div
        style={{
          width: '82%',
          padding: '24px 30px',
          borderRadius: 0,
          borderLeft: `8px solid ${palette.accent}`,
          background: `linear-gradient(90deg, ${palette.caption_bg} 0%, ${palette.surface} 100%)`,
          color: palette.ink,
          fontFamily: "'Syne', 'Space Grotesk', system-ui, sans-serif",
          fontWeight: 900,
          fontSize: preset.typography.body_px + 8,
          letterSpacing: '-0.02em',
          textAlign: 'left',
        }}
      >
        <div>{ctaButtonLabel}</div>
        <div style={{ marginTop: 8, fontSize: preset.typography.body_px, color: palette.accent }}>
          WhatsApp (19) 99463-7434
        </div>
      </div>
      <div
        style={{
          display: 'flex',
          gap: 14,
          flexWrap: 'wrap',
          justifyContent: 'center',
        }}
      >
        {ctaPills.map((pill) => (
          <IconLabel
            key={pill}
            label={pill}
            palette={palette}
            accentColor={palette.accent_secondary}
            fontSize={preset.typography.badge_px - 3}
          />
        ))}
      </div>
    </div>
  );
};
