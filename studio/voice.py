"""VOICE: one engine for the whole video, one voice per speaker, tried in this order (config.yaml voice.engine):
  elevenlabs  ElevenLabs (owner's paid account; voice ids per speaker in voice.elevenlabs). Real word timings.
  gemini  Gemini TTS (free AI Studio tier, voice Puck), the owner's pick after an A/B listen (2026-12-09). Female
          speakers stay on edge Swara inside a Gemini video. Word times are estimated per line.
  parler  Indic Parler-TTS (ai4bharat, Apache-2.0, open weights, runs on CPU): native Indian Hindi voices, chosen by
          the owner over edge after an A/B listen (2026-12-08). No word timestamps: word times are estimated per phrase.
  edge    edge-tts (Microsoft read-aloud voices, free, real per-word timestamps).
  kokoro  offline fallback (Apache-2.0); no timestamps either.
If an engine fails on ANY line the WHOLE video moves to the next one, so voices never change mid-video.

edge-tts uses Microsoft's public service without an official licence: it can rate-limit or stop at any time.
python -m studio.fetch_models downloads the Parler and Kokoro models; GitHub Actions caches them.

Output: voice.wav (24 kHz mono) + words.json {duration, lines:[{i, speaker, text, start, end, words:[{w,s,e}]}], words:[...]}
"""

import asyncio
import difflib
import os
import re
import subprocess
import time

import numpy as np
import soundfile as sf

from .common import MODELS, log, write_json

SR = 24000


class VoiceError(RuntimeError):
    pass


def voices_for(cfg, script):
    """speaker -> voice entry {edge, kokoro, rate?, pitch?, lang?}. A recurring character (cast.json) always keeps its own
    voice; anyone else gets the next voice of their gender from config.yaml, skipping voices already used in this video.
    A script's own "narrator_voice" replaces the channel narrator for that video."""
    from .common import channel_cast

    v = cfg["voice"]
    fixed = channel_cast(cfg)
    narr = script.get("narrator_voice")  # a script may bring its own narrator (needs an edge fallback like any voice)
    out = {"narrator": narr if isinstance(narr, dict) and narr.get("edge") else v["narrator"]}
    taken = {voice_key(out["narrator"])}
    for c in script["cast"]:
        own = (fixed.get(c["id"]) or {}).get("voice") or c.get("voice")
        if isinstance(own, dict) and own.get("edge"):
            out[c["id"]] = own
            taken.add(voice_key(own))
    for c in script["cast"]:
        if c["id"] in out:
            continue
        pool = v["male"] if c["gender"] == "male" else v["female"]
        out[c["id"]] = next((p for p in pool if voice_key(p) not in taken), pool[len(taken) % len(pool)])
        taken.add(voice_key(out[c["id"]]))
    return out


def voice_key(entry):
    """who a voice is: the Parler speaker name (first word of the description) when there is one, else the edge
    voice. Only two Hindi edge voices exist, so several Parler speakers share one edge fallback."""
    name = str(entry.get("parler") or "").split(",")[0].strip()
    return name or entry["edge"]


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


# ---------------------------------------------------------------- Gemini TTS

GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def gemini_key():
    """GEMINI_API_KEY (CI secret), else ~/.config/gemini/api_key (local runs). Never logged."""
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        p = os.path.expanduser("~/.config/gemini/api_key")
        key = open(p).read().strip() if os.path.exists(p) else ""
    if not key:
        raise VoiceError("no Gemini key: set GEMINI_API_KEY or ~/.config/gemini/api_key")
    return key


def gemini_voice(entry, gcfg):
    """the Gemini voice for a speaker: its own "gemini" key, else the channel voice (Puck) for every male voice.
    Female voices (edge Swara) have no approved Gemini voice yet, so they stay on edge inside a Gemini video."""
    if entry.get("gemini"):
        return entry["gemini"]
    return None if "Swara" in entry.get("edge", "") else gcfg.get("voice", "Puck")


def _gemini_request(text, voice, model, key, tries=6):
    import json as _json
    import urllib.error
    import urllib.request

    body = {"contents": [{"parts": [{"text": text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}}}}}
    req = urllib.request.Request(GEMINI_URL.format(model=model), data=_json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "x-goog-api-key": key})
    for attempt in range(tries):
        try:
            r = _json.load(urllib.request.urlopen(req, timeout=120))
            part = r["candidates"][0]["content"]["parts"][0]["inlineData"]
            import base64

            sr = int(re.search(r"rate=(\d+)", part.get("mimeType", "")).group(1)) if "rate=" in part.get("mimeType", "") else 24000
            x = np.frombuffer(base64.b64decode(part["data"]), dtype="<i2").astype(np.float32) / 32768.0
            return x if sr == SR else np.interp(np.linspace(0, len(x), int(len(x) * SR / sr), endpoint=False), np.arange(len(x)), x).astype(np.float32)
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:300]
            if e.code in (429, 500, 503) and attempt < tries - 1:
                m = re.search(r'"retryDelay":\s*"(\d+)', msg)  # free tier: per-minute limit -> wait what the API asks
                time.sleep(min(70, int(m.group(1)) + 1) if m else 5 * (attempt + 1))
                continue
            raise VoiceError(f"Gemini TTS HTTP {e.code}: {msg}") from None
        except (KeyError, IndexError, TypeError, ValueError, OSError) as e:  # no audio part, or a dropped connection
            if attempt < tries - 1:
                time.sleep(3 * (attempt + 1))
                continue
            raise VoiceError(f"Gemini TTS gave no audio: {e!r}") from None


def _gemini_line(text, voice, model, key, tries=3):
    """a line -> (audio, estimated word marks). Retries when the speech length is implausible for the text."""
    n = max(1, len(_norm(text)))
    lo, hi = n / 20, n / 5 + 1.0
    got = 0.0
    for _ in range(tries):
        x, _m = trim_silence(_gemini_request(text, voice, model, key), [])
        got = _speech_seconds(x)
        if lo <= got <= hi:
            dur = len(x) / SR
            return x, estimate_marks(tokens(text), min(0.08, dur * 0.2), max(dur - 0.25, dur * 0.6))
    raise VoiceError(f"Gemini: implausible speech length {got:.2f} s for {text!r}")


def _gemini_all(lines, voices, cfg, rate):
    """Gemini for every speaker with a Gemini voice; female speakers on edge (real word timings). Any failure moves
    the whole video to the next engine (edge), so the narrator never changes voice mid-video."""
    gcfg = cfg["voice"].get("gemini") or {}
    model, key = gcfg.get("model", "gemini-3.1-flash-tts-preview"), gemini_key()
    t = time.time()
    edge_idx = [i for i, ln in enumerate(lines) if not gemini_voice(voices[ln["speaker"]], gcfg)]
    edge_out = dict(zip(edge_idx, _edge_all([lines[i] for i in edge_idx], voices, rate))) if edge_idx else {}
    out = [edge_out[i] if i in edge_out else _gemini_line(ln["text"], gemini_voice(voices[ln["speaker"]], gcfg), model, key)
           for i, ln in enumerate(lines)]
    log(f"voice: Gemini {model} ({len(lines) - len(edge_idx)} lines) + edge ({len(edge_idx)} lines) in {time.time() - t:.0f} s")
    return out


# ---------------------------------------------------------------- ElevenLabs (owner's paid account, 2026-12-11)

ELEVEN_URL = "https://api.elevenlabs.io/v1/text-to-speech/{voice}/with-timestamps?output_format=pcm_24000"


def eleven_key():
    """ELEVENLABS_API_KEY, else ~/.config/elevenlabs/api_key. Never logged."""
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if not key:
        p = os.path.expanduser("~/.config/elevenlabs/api_key")
        key = open(p).read().strip() if os.path.exists(p) else ""
    if not key:
        raise VoiceError("no ElevenLabs key: set ELEVENLABS_API_KEY or ~/.config/elevenlabs/api_key")
    return key


def eleven_voice(entry, ecfg, speaker):
    """a speaker's ElevenLabs voice id: its own "eleven" key, else voice.elevenlabs.voices[speaker], else the default"""
    return entry.get("eleven") or (ecfg.get("voices") or {}).get(speaker) or ecfg.get("voice")


def _eleven_marks(al, dur):
    """character alignment -> word marks (word, start, end)"""
    if not al or not al.get("characters"):
        return None
    marks, cur, s, e = [], "", None, 0.0
    for ch, cs, ce in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch.isspace():
            if cur.strip():
                marks.append((cur, s, e))
            cur, s = "", None
            continue
        cur += ch
        s = cs if s is None else s
        e = ce
    if cur.strip():
        marks.append((cur, s, e))
    return [(w, min(a, dur), min(b, dur)) for w, a, b in marks] or None


def _eleven_line(text, voice, ecfg, key, tries=5):
    import base64
    import json as _json
    import urllib.error
    import urllib.request

    body = {"text": text, "model_id": ecfg.get("model", "eleven_multilingual_v2"), "language_code": ecfg.get("language", "hi"),
            "voice_settings": ecfg.get("settings") or {"stability": 0.45, "similarity_boost": 0.8, "style": 0.35, "use_speaker_boost": True}}
    req = urllib.request.Request(ELEVEN_URL.format(voice=voice), data=_json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "xi-api-key": key})
    for attempt in range(tries):
        try:
            r = _json.load(urllib.request.urlopen(req, timeout=120))
            x = np.frombuffer(base64.b64decode(r["audio_base64"]), dtype="<i2").astype(np.float32) / 32768.0
            dur = len(x) / SR
            marks = _eleven_marks(r.get("alignment") or r.get("normalized_alignment"), dur)
            return x, marks or estimate_marks(tokens(text), min(0.08, dur * 0.2), max(dur - 0.25, dur * 0.6))
        except urllib.error.HTTPError as e:
            msg = e.read().decode(errors="replace")[:300]
            if e.code in (429, 500, 502, 503) and attempt < tries - 1:
                time.sleep(4 * (attempt + 1))
                continue
            raise VoiceError(f"ElevenLabs HTTP {e.code}: {msg}") from None
        except (KeyError, TypeError, ValueError, OSError) as e:
            if attempt < tries - 1:
                time.sleep(3 * (attempt + 1))
                continue
            raise VoiceError(f"ElevenLabs gave no audio: {e!r}") from None


def _eleven_all(lines, voices, cfg):
    """every speaker on ElevenLabs; a speaker with no voice id fails the whole video over to the next engine"""
    ecfg = cfg["voice"].get("elevenlabs") or {}
    key, t = eleven_key(), time.time()
    out = []
    for ln in lines:
        v = eleven_voice(voices[ln["speaker"]], ecfg, ln["speaker"])
        if not v:
            raise VoiceError(f"ElevenLabs: no voice id for speaker {ln['speaker']!r}")
        out.append(_eleven_line(ln["text"], v, ecfg, key))
    log(f"voice: ElevenLabs {ecfg.get('model', 'eleven_multilingual_v2')} ({len(lines)} lines) in {time.time() - t:.0f} s")
    return out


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


# ---------------------------------------------------------------- Indic Parler-TTS

PARLER_DIR = MODELS / "indic-parler-tts"  # ai4bharat/indic-parler-tts (gated on Hugging Face: needs HF_TOKEN to fetch)
PARLER_TOKENIZER = MODELS / "flan-t5-tokenizer"  # the description tokenizer (google/flan-t5-large, tokenizer files only)
PARLER_FPS = 44100 / 512  # audio-codec frames per second = generation steps per second of speech
ELLIPSIS_PAUSE = 0.25  # extra silence after "..." (Parler reads straight through them)
_parler = None


def parler_ready():
    return (PARLER_DIR / "model.safetensors").exists() and (PARLER_TOKENIZER / "tokenizer_config.json").exists()


def _parler_load():
    global _parler
    if _parler is None:
        if not parler_ready():
            raise VoiceError("Parler model missing: run python -m studio.fetch_models (needs HF_TOKEN)")
        os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")  # ffmpeg runs as a subprocess between phrases
        try:
            import torch
            from parler_tts import ParlerTTSForConditionalGeneration
            from transformers import AutoTokenizer
            from transformers.utils import logging as hf_logging
        except ImportError as e:
            raise VoiceError(f"Parler not installed ({e}): run bash tools/install_parler.sh") from None
        hf_logging.set_verbosity_error()  # loading prints every sub-model's config otherwise
        torch.set_num_threads(max(1, os.cpu_count() or 1))
        t = time.time()
        model = ParlerTTSForConditionalGeneration.from_pretrained(str(PARLER_DIR)).eval()
        _parler = (torch, model, AutoTokenizer.from_pretrained(str(PARLER_DIR)), AutoTokenizer.from_pretrained(str(PARLER_TOKENIZER)))
        log(f"voice: Parler loaded in {time.time() - t:.0f} s, {torch.get_num_threads()} CPU threads")
    return _parler


_PHRASE_END = re.compile(r"(?<=[।?!.…])\s+")


def phrases(text):
    """-> [(phrase, extra pause after)]. A line is spoken phrase by phrase, split after sentence ends and "...":
    Parler reads "..." without the pause the writer meant, long inputs make it skip words, and each phrase end is
    a timing anchor for the estimated word times."""
    return [(p, ELLIPSIS_PAUSE if p.endswith(("...", "…")) else 0.0) for p in (s.strip() for s in _PHRASE_END.split(text.strip())) if p]


def _resample(x, sr):
    if sr == SR:
        return x.astype(np.float32)
    try:
        out = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(sr), "-ac", "1", "-i", "pipe:0", "-f", "f32le", "-ar", str(SR), "-ac", "1", "pipe:1"],
                             input=x.astype("<f4").tobytes(), capture_output=True, check=True).stdout
        return np.frombuffer(out, dtype="<f4").astype(np.float32)
    except Exception:
        return np.interp(np.linspace(0, len(x), int(len(x) * SR / sr), endpoint=False), np.arange(len(x)), x).astype(np.float32)


def _islands(x, frame=0.02):
    """voiced stretches [(start_s, end_s)] by short-time energy, relative to the loudest frame"""
    f = int(frame * SR)
    n = len(x) // f
    if not n:
        return []
    e = np.sqrt(np.mean(x[: n * f].reshape(n, f) ** 2, axis=1))
    on = e > max(0.006, 0.08 * float(e.max()))
    out, start = [], None
    for i, v in enumerate(on):
        if v and start is None:
            start = i
        if not v and start is not None:
            out.append((start * frame, i * frame))
            start = None
    if start is not None:
        out.append((start * frame, n * frame))
    return out


def cut_stray_sound(x, gap=0.6):
    """Parler sometimes says a short phrase, goes quiet, then adds a stray sound before it stops. A phrase never holds a
    pause this long (phrases are split at "..." and sentence ends), so drop everything after the first such gap."""
    isl = _islands(x)
    for (_, e0), (s1, _) in zip(isl, isl[1:]):
        if s1 - e0 >= gap:
            return x[: int((e0 + 0.15) * SR)]
    return x


def _speech_seconds(x):
    isl = _islands(x)
    return isl[-1][1] - isl[0][0] if isl else 0.0


def _parler_phrase(text, description, seed=7, tries=3):
    """one phrase -> 24 kHz audio. Retries with a new seed when the speech length is implausible for the text
    (garbled or cut off); raises VoiceError if every try fails, which moves the whole video to the next engine."""
    torch, model, tok, dtok = _parler_load()
    n = max(1, len(_norm(text)))  # letters incl. vowel signs, ~11 per second of natural Hindi speech
    lo, hi = n / 18, n / 5 + 0.6  # faster than 18 letters/s = words were dropped; slower than 5 = babble
    d = dtok(description, return_tensors="pt")
    p = tok(text, return_tensors="pt")
    got = None
    for attempt in range(tries):
        torch.manual_seed(seed + 1000 * attempt)
        with torch.inference_mode():
            g = model.generate(input_ids=d.input_ids, attention_mask=d.attention_mask, prompt_input_ids=p.input_ids,
                               prompt_attention_mask=p.attention_mask, max_new_tokens=int(PARLER_FPS * (n / 6 + 1.0)))
        x = cut_stray_sound(_resample(g.cpu().numpy().squeeze(), model.config.sampling_rate))
        got = _speech_seconds(x)
        if lo <= got <= hi:
            return x
    raise VoiceError(f"Parler: implausible speech length {got:.2f} s for {text!r} after {tries} tries")


def estimate_marks(words, start, end):
    """spread words over [start, end] by letter count -> [(w, s, e)]"""
    lens = [len(_norm(w)) + 1 for w in words]
    t, out = start, []
    for w, ln in zip(words, lens):
        d = (end - start) * ln / sum(lens)
        out.append((w, t, t + d * 0.92))
        t += d
    return out


def _parler_line(text, voice, seed=7):
    """a line, phrase by phrase -> (audio, [(word, s, e)]) with estimated word times"""
    desc = voice.get("parler")
    if not desc:
        raise VoiceError("voice has no parler description")
    pieces, marks, t = [], [], 0.0
    for ph, pause in phrases(text):
        x, _ = trim_silence(_parler_phrase(ph, desc, seed), [])
        dur = len(x) / SR
        # trim_silence leaves ~0.08 s before the speech and ~0.25 s after it
        marks += estimate_marks(tokens(ph), t + min(0.08, dur * 0.2), t + max(dur - 0.25, dur * 0.6))
        pieces.append(x)
        t += dur
        if pause:
            pieces.append(np.zeros(int(pause * SR), np.float32))
            t += pause
    return np.concatenate(pieces), marks


def _parler_all(lines, voices):
    t = time.time()
    out = [_parler_line(ln["text"], voices[ln["speaker"]]) for ln in lines]
    secs = sum(len(a) for a, _ in out) / SR
    log(f"voice: Parler {secs:.1f} s of speech in {time.time() - t:.0f} s CPU ({(time.time() - t) / max(secs, 0.1):.1f} s per s)")
    return out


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


def engines(cfg, engine="auto"):
    """the engines to try, in order. auto = config voice.engine first (gemini, parler or edge), then edge, then Kokoro"""
    if engine != "auto":
        return [] if engine == "fake" else [engine]
    first = cfg["voice"].get("engine", "edge")
    return list(dict.fromkeys([first, "edge", "kokoro"]))


def synth(cfg, script, out_dir, engine="auto"):
    """-> words dict; writes out_dir/voice.wav + words.json. engine: auto | gemini | parler | edge | kokoro | fake"""
    lines = script["lines"]
    voices = voices_for(cfg, script)
    rate = cfg["voice"].get("rate", "+0%")
    lang = cfg["voice"].get("kokoro_lang", "en-us")
    run = {
        "gemini": lambda: _gemini_all(lines, voices, cfg, rate),
        "elevenlabs": lambda: _eleven_all(lines, voices, cfg),
        "parler": lambda: _parler_all(lines, voices),
        "edge": lambda: _edge_all(lines, voices, rate),
        "kokoro": lambda: [_kokoro_line(ln["text"], voices[ln["speaker"]]["kokoro"], voices[ln["speaker"]].get("lang", lang)) for ln in lines],
    }
    results, used = None, "fake"
    order = engines(cfg, engine)
    for eng in order:
        try:
            results, used = run[eng](), eng
            break
        except Exception as e:
            if engine != "auto" or eng == order[-1]:
                raise
            log(f"voice: {eng} failed ({e}) -> next engine for the whole video", "WARN")
    if results is None:
        results = [fake_line(ln["text"]) for ln in lines]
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
    wav = polish(np.concatenate(chunks)) if used != "fake" else np.concatenate(chunks)
    peak = float(np.max(np.abs(wav))) or 1.0
    wav = wav / peak * 0.89
    sf.write(out_dir / "voice.wav", wav, SR, subtype="PCM_16")
    data = {"engine": used, "duration": round(len(wav) / SR, 3), "lines": out_lines, "words": all_words, "voices": voices}
    write_json(out_dir / "words.json", data)
    log(f"voice: {used}, {len(lines)} lines, {data['duration']:.1f} s")
    return data
