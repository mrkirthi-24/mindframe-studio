// Layers drawn on top of every style: captions, info cards, breathing guide, brand tag, end card, beat transitions.
import React from 'react';
import {AbsoluteFill, interpolate, spring, useCurrentFrame, useVideoConfig} from 'remotion';
import type {Beat, Plan, Style, Word} from './types';
import {clamp, smooth} from './util';

// Latin glyphs come from Nunito/Kalam; Devanagari (Hindi) glyphs fall through to Baloo 2 / Kalam's Devanagari set
export const FONT = "'Nunito', 'Baloo 2', 'Helvetica Neue', Arial, sans-serif";
export const HAND = "'Kalam', 'Nunito', 'Baloo 2', cursive";

const THEME: Record<Style, {ink: string; card: string; hi: string; text: string; capBg: string}> = {
  '2d': {ink: '#2b2350', card: '#fffaf2', hi: '#ff8a65', text: '#2b2350', capBg: 'rgba(255,250,242,0.0)'},
  anime: {ink: '#1d1736', card: '#ffffff', hi: '#ff5fa2', text: '#1d1736', capBg: 'rgba(255,255,255,0.0)'},
  '3d': {ink: '#1f2a44', card: '#f7fbff', hi: '#ffb547', text: '#1f2a44', capBg: 'rgba(0,0,0,0.0)'},
  toon: {ink: '#141414', card: '#fff6dc', hi: '#ffc93c', text: '#141414', capBg: 'rgba(0,0,0,0.0)'},
  kahani: {ink: '#1e1410', card: '#fff4dc', hi: '#ffd23f', text: '#2a1d17', capBg: 'rgba(0,0,0,0.0)'},
};

/** word-by-word captions: a short phrase (<= 6 words) at a time, the spoken word highlighted */
export const Captions: React.FC<{plan: Plan; t: number}> = ({plan, t}) => {
  const th = THEME[plan.style];
  const vertical = plan.height > plan.width;
  const words = plan.words;
  if (!plan.captions || !words.length) return null;
  const i = words.findIndex((w, k) => t >= w.s && t < Math.min(words[k + 1]?.s ?? Infinity, w.e + 0.8));
  if (i < 0) return null;
  // phrase = group of up to 6 words split on punctuation
  const groups: Array<[number, number]> = [];
  let s = 0;
  for (let k = 0; k < words.length; k++) {
    const end = /[.!?,;:\u0964\u0965]$/.test(words[k].w) || k - s >= 5 || (words[k + 1] && words[k + 1].s - words[k].e > 0.45);
    if (end || k === words.length - 1) {
      groups.push([s, k]);
      s = k + 1;
    }
  }
  const g = groups.find(([a, b]) => i >= a && i <= b);
  if (!g) return null;
  if (t > words[g[1]].e + 0.6) return null;
  const kahani = plan.style === 'kahani';
  const size = vertical ? (kahani ? 72 : 64) : kahani ? 60 : 56;
  return (
    <AbsoluteFill style={{justifyContent: 'flex-end', alignItems: 'center', paddingBottom: plan.height * (vertical ? 0.2 : 0.07)}}>
      <div
        style={{
          maxWidth: plan.width * (vertical ? 0.78 : 0.7),
          textAlign: 'center',
          fontFamily: FONT,
          fontWeight: 900,
          fontSize: size,
          lineHeight: 1.18,
          color: '#ffffff',
          WebkitTextStroke: `${Math.round(size * (kahani ? 0.2 : 0.16))}px ${th.ink}`,
          paintOrder: 'stroke fill',
          textShadow: kahani ? `0 ${size * 0.1}px 0 ${th.ink}, 0 ${size * 0.14}px ${size * 0.2}px rgba(0,0,0,0.45)` : `0 ${size * 0.08}px 0 ${th.ink}`,
        }}
      >
        {words.slice(g[0], g[1] + 1).map((w: Word, k) => {
          const idx = g[0] + k;
          const on = idx === i;
          const pop = on ? 1 + 0.08 * clamp(1 - (t - w.s) / 0.15) : 1;
          return (
            <span key={idx} style={{display: 'inline-block', margin: `0 ${size * 0.14}px`, transform: `scale(${pop})`, color: on ? th.hi : '#ffffff'}}>
              {w.w.replace(/[“”"]/g, '')}
            </span>
          );
        })}
      </div>
    </AbsoluteFill>
  );
};

/** info cards the director asks for (title / keypoint / quote / list / breathing guide) */
export const OverlayCard: React.FC<{plan: Plan; beat: Beat; t: number}> = ({plan, beat, t}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const o = beat.overlay;
  if (!o || o.kind === 'none') return null;
  const th = THEME[plan.style];
  const vertical = plan.height > plan.width;
  const local = frame - Math.round(beat.start * fps);
  const inS = spring({frame: local, fps, config: {damping: 14, stiffness: 120}});
  const out = 1 - smooth(t, beat.end - 0.35, beat.end);
  const k = inS * out;
  const top = plan.height * (vertical ? 0.15 : 0.08);
  const W = plan.width * (vertical ? 0.8 : 0.5);
  const base: React.CSSProperties = {
    position: 'absolute',
    left: (plan.width - W) / 2,
    top,
    width: W,
    fontFamily: FONT,
    color: th.text,
    opacity: k,
    transform: `translateY(${(1 - k) * -40}px) scale(${0.9 + 0.1 * k})`,
  };
  if (o.kind === 'breath') {
    // 4 s in, 4 s out: the circle grows / shrinks, the label follows
    const cyc = ((t - beat.start) % 8) / 8;
    const grow = cyc < 0.5 ? smooth(cyc, 0, 0.5) : 1 - smooth(cyc, 0.5, 1);
    const R = plan.width * (vertical ? 0.16 : 0.09) * (0.55 + 0.45 * grow);
    return (
      <div style={{...base, textAlign: 'center'}}>
        <svg width={W} height={R * 2.6} viewBox={`0 0 ${W} ${R * 2.6}`} style={{overflow: 'visible'}}>
          <circle cx={W / 2} cy={plan.width * (vertical ? 0.2 : 0.11)} r={R * 1.25} fill={th.hi} opacity={0.15} />
          <circle cx={W / 2} cy={plan.width * (vertical ? 0.2 : 0.11)} r={R} fill={th.hi} opacity={0.55} stroke="#fff" strokeWidth={8} />
        </svg>
        <div style={{fontSize: vertical ? 58 : 44, fontWeight: 900, color: '#fff', WebkitTextStroke: `10px ${th.ink}`, paintOrder: 'stroke fill'}}>
          {cyc < 0.5 ? (plan.labels?.breathIn ?? 'Breathe in…') : (plan.labels?.breathOut ?? 'Breathe out…')}
        </div>
      </div>
    );
  }
  const card: React.CSSProperties = {
    background: th.card,
    borderRadius: 36,
    padding: vertical ? '34px 40px' : '26px 34px',
    border: `6px solid ${th.ink}`,
    boxShadow: `0 12px 0 ${th.ink}`,
  };
  if (o.kind === 'title')
    return (
      <div style={{...base, textAlign: 'center'}}>
        <div style={{...card, fontSize: vertical ? 74 : 58, fontWeight: 900, lineHeight: 1.08}}>{o.text}</div>
      </div>
    );
  if (o.kind === 'quote')
    return (
      <div style={{...base}}>
        <div style={{...card, fontFamily: HAND, fontSize: vertical ? 56 : 44, lineHeight: 1.25, fontWeight: 700}}>
          <span style={{color: th.hi, fontSize: '1.6em', lineHeight: 0}}>“</span>
          {o.text}
        </div>
      </div>
    );
  if (o.kind === 'list') {
    const items = (o.items ?? []).slice(0, 4);
    return (
      <div style={{...base}}>
        <div style={{...card, fontSize: vertical ? 50 : 38, fontWeight: 800, lineHeight: 1.3}}>
          {items.map((it, n) => {
            const show = clamp((t - beat.start - n * 0.6) / 0.3);
            return (
              <div key={n} style={{opacity: show, transform: `translateX(${(1 - show) * -30}px)`, display: 'flex', gap: 18}}>
                <span style={{color: th.hi}}>●</span>
                <span>{it}</span>
              </div>
            );
          })}
        </div>
      </div>
    );
  }
  if (o.kind === 'stat') {
    const value = o.items?.[0] ?? '';
    const pop = spring({frame: local - 6, fps, config: {damping: 9, stiffness: 160}});
    return (
      <div style={{...base, textAlign: 'center', display: 'flex', justifyContent: 'center'}}>
        <div style={{...card, display: 'inline-block', padding: vertical ? '22px 54px 26px' : '18px 40px 22px', minWidth: W * 0.5}}>
          {o.text ? <div style={{fontSize: vertical ? 40 : 32, fontWeight: 800, lineHeight: 1.1, opacity: 0.85, marginBottom: 6}}>{o.text}</div> : null}
          <div
            style={{
              fontSize: vertical ? 104 : 80,
              fontWeight: 900,
              lineHeight: 1.05,
              color: '#1b7f3b',
              WebkitTextStroke: `4px ${th.ink}`,
              paintOrder: 'stroke fill',
              transform: `scale(${0.6 + 0.4 * pop})`,
              display: 'inline-block',
            }}
          >
            {value}
          </div>
        </div>
      </div>
    );
  }
  // keypoint
  return (
    <div style={{...base}}>
      <div style={{...card, fontSize: vertical ? 54 : 42, fontWeight: 900, lineHeight: 1.15, display: 'flex', gap: 22, alignItems: 'center'}}>
        <span style={{background: th.hi, color: '#fff', borderRadius: 999, minWidth: 70, height: 70, display: 'grid', placeItems: 'center', fontSize: 44}}>
          ✦
        </span>
        <span>{o.text}</span>
      </div>
    </div>
  );
};

/** where the brand tag sits, and the screen box it covers (width estimated from the text), so effects can keep off it */
export function brandSpot(plan: Plan) {
  const vertical = plan.height > plan.width;
  const top = plan.height * (vertical ? 0.1 : 0.06);
  const size = vertical ? 34 : 28;
  const right = plan.width * 0.1;
  const w = (plan.brand?.length ?? 0) * size * 0.62 + 12;
  const box = {x0: plan.width - right - w, y0: top - 6, x1: plan.width - right + 6, y1: top + size * 1.4};
  return {top, right, size, box};
}

/** small label top-left ("सच्ची कहानी"): what kind of story this is */
export const Tag: React.FC<{plan: Plan}> = ({plan}) => {
  if (!plan.tag) return null;
  const vertical = plan.height > plan.width;
  return (
    <div
      style={{
        position: 'absolute',
        left: plan.width * (vertical ? 0.08 : 0.05),
        top: plan.height * (vertical ? 0.1 : 0.06),
        fontFamily: FONT,
        fontWeight: 800,
        fontSize: vertical ? 32 : 26,
        color: '#ffffff',
        background: 'rgba(20,14,10,0.55)',
        borderRadius: 999,
        padding: '8px 22px',
      }}
    >
      {plan.tag}
    </div>
  );
};

export const Brand: React.FC<{plan: Plan}> = ({plan}) => {
  if (!plan.brand) return null;
  const spot = brandSpot(plan);
  return (
    <div
      style={{
        position: 'absolute',
        right: spot.right,
        top: spot.top,
        fontFamily: FONT,
        fontWeight: 800,
        fontSize: spot.size,
        color: 'rgba(255,255,255,0.92)',
        WebkitTextStroke: '6px rgba(20,16,40,0.55)',
        paintOrder: 'stroke fill',
      }}
    >
      {plan.brand}
    </div>
  );
};

/** last seconds: the story's own question, follow line and a help line (mental-health channel rule) */
export const EndCard: React.FC<{plan: Plan; t: number}> = ({plan, t}) => {
  const start = plan.duration - plan.endcard.seconds;
  if (t < start) return null;
  const th = THEME[plan.style];
  const k = smooth(t, start, start + 0.6);
  const vertical = plan.height > plan.width;
  const fs = vertical ? 1 : 0.75;
  return (
    <AbsoluteFill style={{background: `rgba(24,18,48,${0.72 * k})`, justifyContent: 'center', alignItems: 'center', opacity: k}}>
      <div style={{width: plan.width * (vertical ? 0.8 : 0.6), textAlign: 'center', fontFamily: FONT, color: '#fff'}}>
        <div style={{fontSize: 66 * fs, fontWeight: 900, lineHeight: 1.15, marginBottom: 46}}>{plan.endcard.question}</div>
        <div
          style={{
            display: 'inline-block',
            background: th.hi,
            color: '#fff',
            borderRadius: 999,
            padding: '18px 44px',
            fontSize: 46 * fs,
            fontWeight: 900,
            marginBottom: 56,
            transform: `scale(${1 + 0.04 * Math.sin(t * 5)})`,
          }}
        >
          {plan.endcard.follow}
        </div>
        {plan.endcard.help ? <div style={{fontSize: 34 * fs, fontWeight: 700, lineHeight: 1.35, opacity: 0.92}}>{plan.endcard.help}</div> : null}
      </div>
    </AbsoluteFill>
  );
};

/** fade / wipe between beats that change place (cuts stay hard cuts) */
export const Transition: React.FC<{plan: Plan; t: number}> = ({plan, t}) => {
  const beats = plan.beats;
  for (let i = 1; i < beats.length; i++) {
    const b = beats[i];
    const d = t - b.start;
    if (Math.abs(d) < 0.25 && b.cut !== 'cut') {
      const a = 1 - Math.abs(d) / 0.25;
      if (b.cut === 'fade') return <AbsoluteFill style={{background: '#14102a', opacity: a}} />;
      const x = interpolate(d, [-0.25, 0.25], [-1, 1]);
      return (
        <AbsoluteFill
          style={{
            background: THEME[plan.style].hi,
            transform: `translateX(${x * 100}%) skewX(-12deg)`,
            width: '140%',
            left: '-20%',
          }}
        />
      );
    }
  }
  return null;
};

/** soft vignette + film grain-ish noise keeps flat colour from looking cheap */
export const Grade: React.FC<{plan: Plan; strength?: number}> = ({plan, strength = 0.35}) => (
  <AbsoluteFill
    style={{
      background: `radial-gradient(ellipse at 50% 45%, rgba(0,0,0,0) 55%, rgba(20,10,40,${strength}) 100%)`,
      pointerEvents: 'none',
      width: plan.width,
      height: plan.height,
    }}
  />
);
