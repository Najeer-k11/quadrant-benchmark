import { loadFont as loadInter } from '@remotion/google-fonts/Inter';
import { loadFont as loadMono } from '@remotion/google-fonts/JetBrainsMono';
import { interpolate, spring } from 'remotion';

export const { fontFamily: SANS } = loadInter('normal', { weights: ['400', '500', '600', '700', '800'], subsets: ['latin'] });
export const { fontFamily: MONO } = loadMono('normal', { weights: ['400', '500', '700'], subsets: ['latin'] });

export const C = {
  bg: '#0A0B0D',
  panel: '#121418',
  line: '#22252B',
  text: '#F2F3F5',
  muted: '#8A8F98',
  faint: '#4A4F57',
  accent: '#22D3EE',
};

export const FPS = 60;

// Scene lengths in frames (60 fps): 4 + 6 + 11 + 8 + 7 + 8 = 44 s.
export const SCENES = {
  intro: 240,
  lineup: 360,
  rps: 660,
  latency: 480,
  ranking: 420,
  highlight: 480,
};
export const TOTAL = Object.values(SCENES).reduce((a, b) => a + b, 0);

export const clamp = { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' } as const;

/** Fade in over the first frames and out over the last ones of a scene. */
export const sceneOpacity = (frame: number, length: number, edge = 18) =>
  interpolate(frame, [0, edge, length - edge, length], [0, 1, 1, 0], clamp);

export const rise = (frame: number, delay = 0, fps = FPS) =>
  spring({ frame: frame - delay, fps, config: { damping: 200, mass: 0.8 } });

export const fmtInt = (v: number) => Math.round(v).toLocaleString('en-US');

export const fmtRps = (v: number | null) => {
  if (v == null) return '—';
  if (v >= 1e6) return `${(v / 1e6).toFixed(2)}M`;
  if (v >= 1e4) return `${(v / 1e3).toFixed(0)}k`;
  if (v >= 1e3) return `${(v / 1e3).toFixed(1)}k`;
  return v.toFixed(0);
};

export const fmtMs = (v: number | null) => {
  if (v == null) return '—';
  if (v < 1) return `${v.toFixed(2)} ms`;
  if (v < 100) return `${v.toFixed(1)} ms`;
  return `${v.toFixed(0)} ms`;
};
