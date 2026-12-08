"""VOICE: edge-tts (Microsoft read-aloud voices, free, real per-word timestamps) for every line, one voice per speaker.
If edge fails on ANY line the WHOLE video switches to Kokoro (offline, Apache-2.0) so voices never change mid-video;
Kokoro gives no timestamps, so word times are estimated from word length.

edge-tts uses Microsoft's public service without an official licence: it can rate-limit or stop at any time, which is
why Kokoro stays wired in (python -m studio.fetch_models downloads it; GitHub Actions caches it).

Output: voice.wav (24 kHz mono) + words.json {duration, lines:[{i, speaker, text, start, end, words:[{w,s,e}]}], words:[...]}
"""

import asyncio
import difflib
import re
import subprocess

import numpy as np
import soundfile as sf

from .common import MODELS, log, write_json

SR = 24000


class VoiceError(RuntimeError):
    pass


def voices_for(cfg, script):
    """speaker -> voice entry {edge, kokoro, rate?, pitch?, lang?}. A recurring character (cast.json) always keeps its own
    voice; anyone else gets the next voice of their gender from config.yaml, skipping voices already used in this video."""
    from .common import channel_cast

    v = cfg["voice"]
    fixed = channel_cast(cfg)
    out = {"narrator": v["narrator"]}
    taken = {v["narrator"]["edge"]}  # compare by edge voice name: cast entries carry extra keys (rate)
    for c in script["cast"]:
        own = (fixed.get(c["id"]) or {}).get("voice") or c.get("voice")
        if isinstance(own, dict) and own.get("edge"):
            out[c["id"]] = own
            taken.add(own["edge"])
    for c in script["cast"]:
        if c["id"] in out:
            continue
        pool = v["male"] if c["gender"] == "male" else v["female"]
        out[c["id"]] = next((p for p in pool if p["edge"] not in taken), pool[len(taken) % len(pool)])
        taken.add(out[c["id"]]["edge"])
    return out


def tokens(text):
    return [w for w in re.split(r"\s+", text.strip()) if w]


def _norm(w):
    """compare words without punctuation; keeps every letter and vowel sign, so Hindi words still match"""
    return re.sub(r"[\s.,!?;:\"“”‘’()\-—…\u0964\u0965]", "", w.lower())


def align(words, marks, offset, dur):
    """script words + spoken marks [(word, s, e)] -> [{w, s, e}] in absolute seconds; unmatched words share gaps"""
    a = [_norm(w) for w in words]
    b = [_norm(m[0]) for m in marks]
    times = [None] * len(words)
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            times[blk.a + k] = (marks[blk.b + k][1], marks[blk.b + k][2])
    # fill gaps by length between known neighbours
    i = 0
    while i < len(words):
        if times[i] is not None:
            i += 1
            continue
        j = i
        while j < len(words) and times[j] is None:
            j += 1
        s0 = times[i - 1][1] if i > 0 else 0.0
        e0 = times[j][0] if j < len(words) else dur
        span = max(0.05, e0 - s0)
        lens = [max(1, len(words[k])) for k in range(i, j)]
        acc = s0
        for k, ln in zip(range(i, j), lens):
            d = span * ln / sum(lens)
            times[k] = (acc, acc + d)
            acc += d
        i = j
    return [{"w": w, "s": round(offset + s, 3), "e": round(offset + e, 3)} for w, (s, e) in zip(words, times)]


async def _edge_line(text, voice, rate, pitch="+0Hz"):
    import edge_tts

    c = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    audio = bytearray()
    marks = []
    async for ch in c.stream():
        if ch["type"] == "audio":
            audio.extend(ch["data"])
        elif ch["type"] == "WordBoundary":
            s = ch["offset"] / 1e7
            marks.append((ch["text"], s, s + ch["duration"] / 1e7))
    if not audio:
        raise VoiceError("edge-tts returned no audio")
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-f", "s16le", "-ac", "1", "-ar", str(SR), "pipe:1"], input=bytes(audio), capture_output=True, check=True).stdout
    return trim_silence(np.frombuffer(pcm, dtype="<i2").astype(np.float32) / 32768.0, marks)


def trim_silence(x, marks, head=0.08, tail=0.25, floor=0.01):
    """edge clips carry ~0.2 s of silence before and ~0.9 s after the speech; between lines that
    reads as dead air, so cut it to a short margin and move the word marks with the cut"""
    loud = np.where(np.abs(x) > floor)[0]
    if not len(loud):
        return x, marks
    a = max(0, int(loud[0] - head * SR))
    b = min(len(x), int(loud[-1] + tail * SR))
    if marks:  # never cut into a word the service timed
        a = min(a, int(min(s for _, s, _ in marks) * SR))
        b = max(b, int(max(e for _, _, e in marks) * SR))
    a, b = max(0, a), min(len(x), b)
    off = a / SR
    return x[a:b], [(w, max(0.0, s - off), max(0.0, e - off)) for w, s, e in marks]


# Gentle voice chain: cut rumble, a little warmth and presence, soften harsh "s", even out loud and quiet words,
# and a very small room so the voices sound recorded in one place instead of dry text-to-speech. Time-neutral:
# word timings stay where they are.
POLISH = (
    "highpass=f=80,"
    "equalizer=f=180:t=q:w=1.0:g=2,"
    "equalizer=f=3200:t=q:w=1.4:g=1.5,"
    "equalizer=f=7500:t=q:w=1.0:g=-1.5,"
    "deesser=i=0.4,"
    "acompressor=threshold=-20dB:ratio=2.2:attack=10:release=140:makeup=1.5,"
    "aecho=0.85:0.6:23|41:0.07|0.04"
)


def polish(x):
    """run the voice track through POLISH (ffmpeg); returns the input unchanged if ffmpeg fails"""
    try:
        pcm = (np.clip(x, -1, 1) * 32767).astype("<i2").tobytes()
        out = subprocess.run(
            ["ffmpeg", "-v", "error", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "pipe:0", "-af", POLISH, "-f", "s16le", "-ar", str(SR), "-ac", "1", "pipe:1"],
            input=pcm, capture_output=True, check=True,
        ).stdout
        y = np.frombuffer(out, dtype="<i2").astype(np.float32) / 32768.0
        return y[: len(x)] if len(y) >= len(x) else np.concatenate([y, np.zeros(len(x) - len(y), np.float32)])
    except Exception as e:  # the raw voice is still fine
        log(f"voice: polish skipped ({e!r})", "WARN")
        return x


def _edge_all(lines, voices, rate):
    async def go():
        sem = asyncio.Semaphore(3)

        async def one(ln):
            async with sem:
                for attempt in range(6):
                    try:
                        v = voices[ln["speaker"]]
                        return await _edge_line(ln["text"], v["edge"], v.get("rate", rate), v.get("pitch", "+0Hz"))
                    except Exception as e:  # the service drops ~1 request in 20 (close code 1006): retry, then give up on edge for the whole video
                        if attempt == 5:
                            raise VoiceError(f"edge-tts failed: {e!r}") from None
                        await asyncio.sleep(1.5 * (attempt + 1))

        return await asyncio.gather(*(one(ln) for ln in lines))

    return asyncio.run(go())


_kokoro = None


def _kokoro_line(text, voice, lang="en-us"):
    global _kokoro
    if _kokoro is None:
        from kokoro_onnx import Kokoro

        m, v = MODELS / "kokoro.onnx", MODELS / "voices.bin"
        if not (m.exists() and v.exists()):
            raise VoiceError("Kokoro model missing: run python -m studio.fetch_models")
        _kokoro = Kokoro(str(m), str(v))
    samples, sr = _kokoro.create(text, voice=voice, speed=1.0, lang=lang)
    x = np.asarray(samples, dtype=np.float32)
    if sr != SR:
        x = np.interp(np.linspace(0, len(x), int(len(x) * SR / sr), endpoint=False), np.arange(len(x)), x).astype(np.float32)
    # trim silence, estimate word times from length
    idx = np.where(np.abs(x) > 0.01)[0]
    if len(idx):
        x = x[max(0, idx[0] - 600) : idx[-1] + 1200]
    words = tokens(text)
    dur = len(x) / SR
    lens = [len(w) + 2 for w in words]
    t, marks = 0.05, []
    for w, ln in zip(words, lens):
        d = (dur - 0.1) * ln / sum(lens)
        marks.append((w, t, t + d * 0.92))
        t += d
    return x, marks


def fake_line(text, wps=2.6):
    """test helper: a soft tone the length of the line (no network, no model)"""
    words = tokens(text)
    dur = max(0.8, len(words) / wps)
    n = int(dur * SR)
    tt = np.arange(n) / SR
    x = (0.08 * np.sin(2 * np.pi * 180 * tt) * (0.6 + 0.4 * np.sin(2 * np.pi * 3.5 * tt))).astype(np.float32)
    marks, t = [], 0.0
    for w in words:
        d = dur / len(words)
        marks.append((w, t, t + d * 0.9))
        t += d
    return x, marks


def synth(cfg, script, out_dir, engine="auto"):
    """-> words dict; writes out_dir/voice.wav + words.json. engine: auto | edge | kokoro | fake"""
    lines = script["lines"]
    voices = voices_for(cfg, script)
    rate = cfg["voice"].get("rate", "+0%")
    results, used = None, engine
    if engine in ("auto", "edge"):
        try:
            results = _edge_all(lines, voices, rate)
            used = "edge"
        except Exception as e:
            if engine == "edge":
                raise
            log(f"voice: {e} -> Kokoro for the whole video", "WARN")
    if results is None and engine in ("auto", "kokoro"):
        lang = cfg["voice"].get("kokoro_lang", "en-us")
        results = [_kokoro_line(ln["text"], voices[ln["speaker"]]["kokoro"], voices[ln["speaker"]].get("lang", lang)) for ln in lines]
        used = "kokoro"
    if results is None:
        results = [fake_line(ln["text"]) for ln in lines]
        used = "fake"
    gap = float(cfg["voice"].get("gap_seconds", 0.18))
    lead = 0.35
    chunks = [np.zeros(int(lead * SR), np.float32)]
    t = lead
    out_lines, all_words = [], []
    for i, (ln, (audio, marks)) in enumerate(zip(lines, results)):
        dur = len(audio) / SR
        ws = align(tokens(ln["text"]), marks, t, dur)
        out_lines.append({"i": i, "speaker": ln["speaker"], "text": ln["text"], "start": round(t, 3), "end": round(t + dur, 3), "words": ws})
        all_words += ws
        chunks.append(audio)
        # a longer pause after a question or a section end
        pause = gap + (0.25 if ln["text"].rstrip().endswith(("?", "...", "…")) else 0) + (0.15 if ln["speaker"] != (lines[i + 1]["speaker"] if i + 1 < len(lines) else "") else 0)
        chunks.append(np.zeros(int(pause * SR), np.float32))
        t += dur + pause
    wav = polish(np.concatenate(chunks)) if used in ("edge", "kokoro") else np.concatenate(chunks)
    peak = float(np.max(np.abs(wav))) or 1.0
    wav = wav / peak * 0.89
    sf.write(out_dir / "voice.wav", wav, SR, subtype="PCM_16")
    data = {"engine": used, "duration": round(len(wav) / SR, 3), "lines": out_lines, "words": all_words, "voices": voices}
    write_json(out_dir / "words.json", data)
    log(f"voice: {used}, {len(lines)} lines, {data['duration']:.1f} s")
    return data
