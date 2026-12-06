import {Easing, interpolate} from 'remotion';
import type {Beat, Plan, Word} from './types';

export const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
export const ease = Easing.bezier(0.45, 0, 0.25, 1);

/** deterministic 0..1 noise from integers (no Math.random: every frame must render the same on every machine) */
export const hash = (n: number) => {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453123;
  return x - Math.floor(x);
};

export const smooth = (t: number, a: number, b: number) =>
  interpolate(t, [a, b], [0, 1], {extrapolateLeft: 'clamp', extrapolateRight: 'clamp', easing: ease});

export function beatAt(plan: Plan, t: number): {beat: Beat; index: number} {
  const beats = plan.beats;
  for (let i = beats.length - 1; i >= 0; i--) {
    if (t >= beats[i].start) return {beat: beats[i], index: i};
  }
  return {beat: beats[0], index: 0};
}

/** 0..1 mouth openness: talking windows from the plan, flapping on syllable-ish rhythm */
export function mouthOpen(t: number, speech: Array<[number, number]> | undefined): number {
  if (!speech) return 0;
  for (const [s, e] of speech) {
    if (t >= s && t <= e) {
      const k = Math.sin((t - s) * 2 * Math.PI * 4.2) * 0.5 + 0.5;
      const k2 = Math.sin((t - s) * 2 * Math.PI * 6.9 + 1.3) * 0.5 + 0.5;
      return clamp(0.15 + 0.85 * (k * 0.7 + k2 * 0.3));
    }
  }
  return 0;
}

/** idle breathing / sway so nobody is ever a frozen statue */
export const breath = (t: number, seed = 0) => Math.sin(t * 2 * Math.PI * 0.28 + seed) * 0.5 + 0.5;

/** blink: closed for ~0.12 s every 3-5 s, different per actor */
export function blink(t: number, seed = 0): number {
  const period = 3 + hash(seed) * 2;
  const p = (t + hash(seed + 9) * period) % period;
  return p < 0.12 ? 1 : 0;
}

export function wordsIn(words: Word[], a: number, b: number) {
  return words.filter((w) => w.s >= a - 0.01 && w.s < b);
}

export const hexToRgb = (hex: string): [number, number, number] => {
  const h = hex.replace('#', '');
  const n = parseInt(h.length === 3 ? h.split('').map((c) => c + c).join('') : h, 16);
  return [(n >> 16) & 255, (n >> 8) & 255, n & 255];
};

export const mix = (a: string, b: string, t: number) => {
  const [r1, g1, b1] = hexToRgb(a);
  const [r2, g2, b2] = hexToRgb(b);
  const c = (x: number, y: number) => Math.round(lerp(x, y, clamp(t)));
  return `rgb(${c(r1, r2)},${c(g1, g2)},${c(b1, b2)})`;
};

export const shade = (hex: string, amt: number) => (amt < 0 ? mix(hex, '#1a1530', -amt) : mix(hex, '#ffffff', amt));
