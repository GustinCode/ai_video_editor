import { Easing, interpolate } from 'remotion';
import type { SyncMarkerItem } from '../types';

export const ARRIVAL_EASE = Easing.bezier(0.16, 1, 0.3, 1);
export const EXIT_EASE = Easing.in(Easing.cubic);

export function computeEntranceProgress(
  frame: number,
  fps: number,
  isFirstBeat: boolean,
  delayFrames = 0,
  durationSec = 0.24
): number {
  if (isFirstBeat) {
    return 1;
  }
  const durFrames = Math.max(3, Math.round(durationSec * fps));
  return interpolate(frame, [delayFrames, delayFrames + durFrames], [0, 1], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
    easing: ARRIVAL_EASE,
  });
}

export function resolveActiveStepFromSync(
  localFrame: number,
  durationInFrames: number,
  itemCount: number,
  syncMarkers?: SyncMarkerItem[]
): number {
  if (itemCount <= 1) {
    return 0;
  }
  const stepMarkers = (syncMarkers || []).filter(
    (m) => m.action === 'step_focus' && typeof m.step_index === 'number'
  );
  if (stepMarkers.length > 0) {
    let active = 0;
    for (const marker of stepMarkers) {
      if (localFrame >= marker.local_frame) {
        active = Math.min(itemCount - 1, Math.max(0, marker.step_index!));
      }
    }
    return active;
  }
  return Math.min(
    itemCount - 1,
    Math.floor((localFrame / Math.max(1, durationInFrames)) * itemCount)
  );
}

export function resolveRevealTriggerFrame(
  durationInFrames: number,
  syncMarkers?: SyncMarkerItem[]
): number {
  const revealMarker = (syncMarkers || []).find((m) => m.action === 'reveal_after');
  if (revealMarker) {
    return Math.max(2, Math.min(durationInFrames - 2, revealMarker.local_frame));
  }
  return Math.max(2, Math.round(durationInFrames * 0.36));
}
