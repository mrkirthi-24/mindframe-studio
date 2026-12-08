// Lip sync from word timings: each word is split into syllables (Devanagari aksharas or Latin vowel groups),
// each syllable opens the mouth once, shaped by its vowel. Lips close on p/b/m and between words.
import type {Word} from './types';
import {clamp} from './util';

export type MouthShape = 'A' | 'O' | 'E' | 'M';
export type Syl = {shape: MouthShape; amp: number; labial: boolean};

const isCons = (c: number) => (c >= 0x915 && c <= 0x939) || (c >= 0x958 && c <= 0x95f);
const isIndepVowel = (c: number) => (c >= 0x904 && c <= 0x914) || c === 0x960 || c === 0x961;
const VIRAMA = 0x94d;
const LABIAL = new Set(['प', 'फ', 'ब', 'भ', 'म', 'व']);

function vowelOf(ch: string): MouthShape | null {
  switch (ch) {
    case 'ा':
    case 'आ':
    case 'अ':
    case 'ॉ':
    case 'ऑ':
      return 'A';
    case 'ि':
    case 'ी':
    case 'े':
    case 'ै':
    case 'ृ':
    case 'इ':
    case 'ई':
    case 'ए':
    case 'ऐ':
    case 'ऋ':
      return 'E';
    case 'ु':
    case 'ू':
    case 'ो':
    case 'ौ':
    case 'उ':
    case 'ऊ':
    case 'ओ':
    case 'औ':
      return 'O';
    default:
      return null;
  }
}

const cache = new Map<string, Syl[]>();

/** syllables of one word, with the mouth shape each one needs */
export function syllables(word: string): Syl[] {
  const hit = cache.get(word);
  if (hit) return hit;
  const w = word.replace(/[^\p{L}\p{M}]/gu, '');
  const out: Array<{chars: string; vowel: MouthShape | null}> = [];
  if (/[ऀ-ॿ]/.test(w)) {
    let prev = 0;
    for (const ch of w) {
      const c = ch.codePointAt(0) ?? 0;
      if ((isCons(c) && prev !== VIRAMA) || isIndepVowel(c) || !out.length) out.push({chars: ch, vowel: vowelOf(ch)});
      else {
        const s = out[out.length - 1];
        s.chars += ch;
        s.vowel = s.vowel ?? vowelOf(ch);
      }
      prev = c;
    }
    // Hindi drops the final inherent 'a' (राम = raam, not raama): a bare final consonant is no extra syllable
    if (out.length > 1 && out[out.length - 1].vowel === null && !/[ंँः]/.test(out[out.length - 1].chars)) {
      const last = out.pop()!;
      out[out.length - 1].chars += last.chars;
    }
  } else {
    const groups = w.toLowerCase().match(/[^aeiouy]*[aeiouy]+[^aeiouy]*/g) ?? [w];
    for (const g of groups) {
      const v = (g.match(/[aeiouy]/) ?? ['a'])[0];
      out.push({chars: g, vowel: v === 'o' || v === 'u' ? 'O' : v === 'e' || v === 'i' || v === 'y' ? 'E' : 'A'});
    }
  }
  const res = out.map((s) => {
    const first = [...s.chars][0] ?? '';
    const shape: MouthShape = s.vowel ?? 'A';
    const amp = s.vowel === null ? 0.62 : shape === 'A' ? 1 : shape === 'O' ? 0.82 : 0.66;
    return {shape, amp, labial: LABIAL.has(first) || /^[pbm]/i.test(first)};
  });
  const r = res.length ? res : [{shape: 'A' as MouthShape, amp: 0.7, labial: false}];
  cache.set(word, r);
  return r;
}

const inSpeech = (t: number, speech: Array<[number, number]> | undefined) => !!speech && speech.some(([s, e]) => t >= s && t <= e);

/** the word this actor is saying at t (words outside the actor's speech windows belong to someone else) */
export function wordAt(t: number, words: Word[], speech: Array<[number, number]> | undefined): {w: Word; i: number} | null {
  if (!inSpeech(t, speech)) return null;
  // words are sorted by start: binary search the last word starting before t
  let lo = 0;
  let hi = words.length - 1;
  let k = -1;
  while (lo <= hi) {
    const m = (lo + hi) >> 1;
    if (words[m].s <= t) {
      k = m;
      lo = m + 1;
    } else hi = m - 1;
  }
  if (k < 0) return null;
  const w = words[k];
  return t <= w.e ? {w, i: k} : null;
}

/** mouth at time t: openness 0..1 and shape */
export function mouthAt(t: number, words: Word[], speech: Array<[number, number]> | undefined): {open: number; shape: MouthShape} {
  const hit = wordAt(t, words, speech);
  if (!hit) return {open: 0, shape: 'M'};
  const {w} = hit;
  const syl = syllables(w.w);
  const d = Math.max(0.04, w.e - w.s);
  const x = clamp((t - w.s) / d) * syl.length;
  const n = Math.min(syl.length - 1, Math.floor(x));
  const p = x - n;
  const s = syl[n];
  if (s.labial && p < 0.22) return {open: 0, shape: 'M'};
  const q = s.labial ? (p - 0.22) / 0.78 : p;
  const open = Math.pow(Math.sin(Math.PI * clamp(q * 1.1)), 0.65) * s.amp;
  return {open: clamp(open), shape: s.shape};
}

/** 0..1 head-nod impulse at the start of each spoken word; stronger on the first word of a phrase and on ?/! words */
export function wordBeat(t: number, words: Word[], speech: Array<[number, number]> | undefined): number {
  const hit = wordAt(t, words, speech);
  if (!hit) return 0;
  const {w, i} = hit;
  const p = t - w.s;
  if (p > 0.24) return 0;
  const prev = words[i - 1];
  const lead = !prev || w.s - prev.e > 0.3 || /[.!?,।]$/.test(prev.w);
  const strong = lead || /[!?]$/.test(w.w);
  return Math.sin((p / 0.24) * Math.PI) * (strong ? 1 : 0.45);
}
