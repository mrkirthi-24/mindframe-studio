"""SOUND: an original music bed synthesised in numpy (no samples, no licences) that follows the beats' moods, soft
transition whooshes and card chimes, the voice on top with the music ducked under it, mastered to -14 LUFS.

Music = slow chord pads (detuned sines with slow attack), a gentle plucked arpeggio, a warm sub, light tape noise.
Each mood has its own key, chords and tempo; the bed crossfades when the mood changes."""

import numpy as np
import soundfile as sf

from .common import log, run

SR = 44100
NOTE = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}

# mood -> (bpm, [chords as semitone lists from C3])
MOODS = {
    "calm": (68, [[0, 4, 7, 11], [9, 12, 16, 19], [5, 9, 12, 16], [7, 11, 14, 17]]),  # Cmaj7 Am7 Fmaj7 G
    "hopeful": (78, [[5, 9, 12, 16], [7, 11, 14, 19], [4, 7, 11, 16], [9, 12, 16, 21]]),  # F G Em Am
    "tense": (72, [[9, 12, 16, 19], [5, 9, 12, 17], [2, 5, 9, 12], [4, 8, 11, 16]]),  # Am F Dm E
    "sad": (62, [[2, 5, 9, 12], [10, 14, 17, 21], [5, 9, 12, 16], [9, 12, 16, 19]]),  # Dm Bb F Am
    "upbeat": (96, [[0, 4, 7, 12], [7, 11, 14, 19], [9, 12, 16, 21], [5, 9, 12, 17]]),  # C G Am F
    "mystery": (70, [[4, 7, 11, 14], [0, 4, 7, 11], [9, 12, 16, 19], [6, 9, 12, 16]]),
}


def hz(semi, base=130.81):  # C3
    return base * 2 ** (semi / 12)


def _pad(chord, dur, rng):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = np.zeros(n, np.float32)
    for s in chord:
        f = hz(s)
        for det in (-0.12, 0.0, 0.11):
            ph = rng.uniform(0, 2 * np.pi)
            x += np.sin(2 * np.pi * f * (1 + det / 100) * t + ph).astype(np.float32) * 0.05
            x += np.sin(2 * np.pi * f * 2 * t + ph).astype(np.float32) * 0.012
    env = np.minimum(1, t / 1.2) * np.minimum(1, (dur - t) / 1.0).clip(0, 1)
    return x * env.astype(np.float32)


def _pluck(f, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 3.2) * 0.09 + np.sin(2 * np.pi * f * 2 * t) * np.exp(-t * 5) * 0.03).astype(np.float32)


def music(beats, duration, seed=1):
    rng = np.random.default_rng(seed)
    total = int((duration + 1) * SR)
    out = np.zeros(total, np.float32)
    # mood segments (merge neighbours with the same mood, min 6 s)
    segs = []
    for b in beats:
        m = b.get("mood", "calm")
        if segs and (segs[-1][0] == m or b["start"] - segs[-1][1] < 6):
            segs[-1][2] = b["end"]
        else:
            segs.append([m, b["start"], b["end"]])
    for k, (mood, s, e) in enumerate(segs):
        bpm, chords = MOODS.get(mood, MOODS["calm"])
        bar = 4 * 60 / bpm
        x = np.zeros(int((e - s + 2.5) * SR), np.float32)
        t, ci = 0.0, 0
        while t < e - s + 1.5:
            ch = chords[ci % len(chords)]
            i0 = int(t * SR)
            pad = _pad(ch, bar * 1.15, rng)
            x[i0 : i0 + len(pad)] += pad[: len(x) - i0]
            bass = _pluck(hz(ch[0] - 12), bar) * 1.4
            x[i0 : i0 + len(bass)] += bass[: len(x) - i0]
            # arpeggio: 8th notes, gentle, skipping some
            step = 60 / bpm / 2
            for j in range(8):
                if rng.random() < (0.35 if mood in ("sad", "calm") else 0.2):
                    continue
                f = hz(ch[(j * 2 + ci) % len(ch)] + 12)
                p = _pluck(f, 1.2)
                k0 = i0 + int(j * step * SR)
                if k0 < len(x):
                    x[k0 : k0 + len(p)] += p[: len(x) - k0] * 0.8
            t += bar
            ci += 1
        fade = int(1.5 * SR)
        env = np.ones(len(x), np.float32)
        env[:fade] = np.linspace(0, 1, fade)
        env[-fade:] = np.linspace(1, 0, fade)
        a = int(max(0, s - (0.75 if k else 0)) * SR)
        seg = x * env
        out[a : a + len(seg)] += seg[: total - a]
    # tape hiss + low-pass-ish smoothing
    out += (rng.standard_normal(total).astype(np.float32) * 0.002)
    out = np.convolve(out, np.ones(6, np.float32) / 6, mode="same").astype(np.float32)
    return out[: int(duration * SR)]


def whoosh(rng, dur=0.6):
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n).astype(np.float32)
    k = np.ones(40, np.float32) / 40
    noise = np.convolve(noise, k, mode="same")
    env = np.sin(np.pi * t / dur) ** 2
    return (noise * env * 0.25).astype(np.float32)


def chime(f=880, dur=1.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return ((np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.5 * t)) * np.exp(-t * 4) * 0.06).astype(np.float32)


def _resample(x, sr_in):
    if sr_in == SR:
        return x
    n = int(len(x) * SR / sr_in)
    return np.interp(np.linspace(0, len(x), n, endpoint=False), np.arange(len(x)), x).astype(np.float32)


def mix(cfg, plan, voice_wav, out_wav, seed=1):
    """voice + ducked music + sfx -> out_wav (stereo 44.1 kHz, loudness-normalised)"""
    sc = cfg.get("sound") or {}
    v, sr = sf.read(voice_wav, dtype="float32")
    if v.ndim > 1:
        v = v.mean(axis=1)
    v = _resample(v, sr)
    dur = plan["duration"]
    n = int(dur * SR)
    voice = np.zeros(n, np.float32)
    voice[: min(n, len(v))] = v[:n]
    m = music(plan["beats"], dur, seed)
    m = m / (np.max(np.abs(m)) or 1) * 0.5
    # duck: envelope of the voice (smoothed), music gain between gap and under-voice levels
    win = int(0.25 * SR)
    env = np.convolve(np.abs(voice) > 0.02, np.ones(win) / win, mode="same")
    env = np.clip(env * 3, 0, 1)
    g_under = 10 ** (float(sc.get("music_db_under_voice", -20)) / 20)
    g_gap = 10 ** (float(sc.get("music_db_in_gaps", -11)) / 20)
    gain = g_gap + (g_under - g_gap) * env
    # end card: music up
    end_start = int((dur - plan["endcard"]["seconds"]) * SR)
    gain[end_start:] = np.linspace(gain[end_start] if end_start < n else g_gap, g_gap * 1.6, max(0, n - end_start))
    sfx = np.zeros(n, np.float32)
    rng = np.random.default_rng(seed)
    for b in plan["beats"][1:]:
        i = int((b["start"] - 0.3) * SR)
        if b["cut"] in ("wipe", "fade") and 0 <= i < n:
            w = whoosh(rng)
            sfx[i : i + len(w)] += w[: n - i] * (0.7 if b["cut"] == "fade" else 1.0)
    for b in plan["beats"]:
        if b["overlay"]["kind"] != "none":
            i = int((b["start"] + 0.05) * SR)
            c = chime(rng.choice([784, 880, 988]))
            sfx[i : i + len(c)] += c[: n - i]
    mixed = voice + m[:n] * gain + sfx * 0.6
    fade = int(1.2 * SR)
    mixed[-fade:] *= np.linspace(1, 0, fade)
    stereo = np.stack([mixed, mixed], axis=1)
    pre = out_wav.with_name("premix.wav")
    sf.write(pre, np.clip(stereo, -1, 1), SR, subtype="PCM_16")
    target = float(sc.get("target_lufs", -14))
    run(["ffmpeg", "-v", "error", "-y", "-i", pre, "-af", f"loudnorm=I={target}:TP=-1.5:LRA=11", "-ar", str(SR), "-ac", "2", out_wav])
    pre.unlink(missing_ok=True)
    log(f"sound: mixed {dur:.1f} s -> {out_wav.name} ({target} LUFS)")
    return out_wav
