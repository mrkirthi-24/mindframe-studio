# MindFrame Studio: automated animated mental-health videos

This bot writes, voices, animates, renders and posts short animated videos about mental health. Each video comes out in one of four styles: **toon** (the 90s TV-cartoon look, the default), **flat 2D**, **anime** or **toon 3D**. Videos run between 45 seconds and just under 5 minutes, and they post to **YouTube, Instagram and Facebook** on a schedule.

Everything runs on **GitHub Actions** (free for public repos), so your computer can be off.

The animation is drawn **by code** with Remotion, SVG and three.js. No AI video or image model is used. AI only writes the scripts, directs the shots, judges stills, and speaks the voice-over. All of those use free tiers.

```
Hourly Make (when the queue is short)
  idea ─► script (writer) ⇄ critic ─► SAFETY GATE ─► voice (Parler → edge-tts → Kokoro) ─► director (shot plan JSON)
  ─► compiler (fixes + rules in code) ─► judge (vision model on stills, 1 revision) ─► music + mix (-14 LUFS)
  ─► RENDER FARM: N parallel jobs, each renders a frame range ─► join + QC ─► GitHub Release (= the queue)

Post (every 30 min) ─► due slot? ─► YouTube + Instagram Reels + Facebook (Reel or Page video)
```

| piece | what | where |
|---|---|---|
| Ideas, script, critic, director, judge | free models through [FreeLLMAPI](https://github.com/tashfeenahmed/freellmapi), started inside the job (Gemini, Groq, OpenRouter `:free`, NVIDIA …) | `studio/llm.py`, `studio/writer.py`, `studio/director.py`, `studio/judge.py`, `prompts/` |
| Safety gate | blocks self-harm methods, medication advice, diagnoses, cure promises, toxic positivity. A help line is shown on every end card | `studio/safety.py`, `channels/mental_health/NICHE.md` |
| Voice | **Indic Parler-TTS** (ai4bharat, free, open weights, runs on the runner's CPU): native Indian Hindi voices, one fixed speaker per character (never pitch-shifted), spoken phrase by phrase so "..." pauses land; word times are estimated per phrase. Needs the `HF_TOKEN` secret (SETUP.md). **edge-tts**: fallback with real word timings. **Kokoro**: offline last resort. One engine per video, then a gentle EQ/compression/room chain. `channel.language` picks English or Hindi (Devanagari captions) | `studio/voice.py`, `config.yaml`, `tools/install_parler.sh` |
| Recurring cast | the same characters (name, look, voice, story arc) come back in every video | `channels/mental_health/cast.json` |
| Shot plan → render plan | closed vocabulary. Bad model output is repaired in code, never rendered | `studio/compiler.py` |
| Toon engine | original cast in a 90s TV-cartoon look: geometric heads, big white eyes with acting lids, thick black lines, flat retro sets. Drawn on twos, pose-to-pose gestures with overshoot, syllable lip sync, nods on spoken words, listeners who turn and nod, crash zooms | `engine/src/styles/toon2d/` (+ shared sets), `engine/src/core/lipsync.ts` |
| 2D engine | pastel flat characters with an ink outline, painted sets, word-by-word captions, info cards, breathing guide | `engine/src/styles/flat2d/` |
| Anime engine | big glossy eyes, layered bangs, cel shadows, painted skies, petals and speed lines | `engine/src/styles/anime/` (+ shared sets) |
| 3D engine | toon-shaded chibi characters built from primitives, rooms and outdoor sets, time-of-day light, shadows | `engine/src/styles/toon3d/` |
| Music + SFX | original numpy synth beds by mood, ducked under the voice, whooshes and chimes | `studio/sound.py` |
| Posting | YouTube Data API v3, Instagram Graph API (resumable Reels), Facebook Page Reels and videos | `studio/platforms.py`, `studio/publish.py` |

All four styles read **one shot-plan format** (`engine/src/core/types.ts`): 14 places, 4 times of day, 13 poses, 9 expressions, camera shot and move, effects, and info cards. If a director writes "Maya sits in the park at night, anxious, close-up, thought cloud", every style knows how to draw it.

## Use it

- **Watch a sample.** Go to Actions → **Make video** → Run workflow, keep "test" ticked, pick a style, and run. When it finishes, the run page has a `test-video` artifact you can watch. Test mode needs no keys.
- **Go live.** Add the secrets from [SETUP.md](SETUP.md). The hourly Make keeps `schedule.make_ahead` videos queued, and Post publishes them at `schedule.times`.
- **Post now.** Go to Actions → **Post video** → tick "now".
- **Stop everything.** Set `paused: true` in `config.yaml`.
- **Use your own script.** Run `python -m studio.produce all --script my.json --style anime`. The JSON uses the same shape as `channels/mental_health/offline_scripts.json`. A script may bring its own `shots` (one per line, see `channels/mental_health/launch/`); the compiler still checks them.

## Run locally (Mac or Linux)

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
(cd engine && npm ci && npx remotion browser ensure)
.venv/bin/python -m studio.produce all --test --style 2d     # -> out/<id>/final.mp4
.venv/bin/python -m pytest -q
```

If Remotion's bundled browser won't start on macOS, point it at Chrome:
`export CHROME="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"`.

Preview and edit the animation live: `cd engine && npm run studio`. This opens `src/demo-plan.json`; change `style` there.

## Render speed (GitHub's free runners, CPU only)

Measured on GitHub: a 52-second 3D test video at 1080×1920 and 24 fps took 3 parallel jobs. Each job needed about 95 seconds of render time (about 0.23 s per frame) plus about 70 seconds of setup. The whole run, from start to finished video, took about 7 minutes.

| video | render jobs | wall time (approx.) |
|---|---|---|
| 60 s, any style | 1-2 | 6-8 min |
| 4.5 min, 3D | 6 | ~12 min |
| 4.5 min, 2D or anime | 3 | ~10 min |

The render farm in `make-video.yml` splits each video into `render.chunk_seconds_*` pieces and renders them in parallel. Public repos have no minute limits.

## Files

```
config.yaml                 everything you normally change (schedule, styles, lengths, platforms, voices)
channels/mental_health/     NICHE.md (rules + story craft every AI follows), cast.json (recurring characters), topics.json (fallback ideas),
                            offline_scripts.json, launch/ (hand-directed launch scripts)
prompts/                    ideas, script, critic, director, judge prompts
studio/                     the Python pipeline (produce.py = entry point)
engine/                     Remotion project: src/core (plan types, rig, camera, overlays, lip sync), src/styles/{toon2d,flat2d,anime,toon3d}
tools/                      FreeLLMAPI starter, state saver/merger, YouTube + Meta token helpers
data/                       bot memory (history, model usage). The bot commits this itself. Don't hand-edit while it runs.
```

## Rules the code enforces

- A script that fails the safety gate is never voiced. If no safe script comes back after one rewrite, the bot uses the offline script bank instead.
- Every end card shows `channel.help_line`. Put your audience's crisis lines there.
- The speaker of a line is always on screen. Only that speaker's mouth moves, in time with their words.
- Info cards force a wide shot, so a card never covers a face. Breathing guides need at least 4 seconds.
- A beat longer than 8 seconds is split so the picture never sits still. Fades and wipes are used only when the place changes.
- A posted platform is never retried, so nothing posts twice. A failed platform is retried up to 3 times. YouTube has a daily upload cap (6), counted per Pacific-time day like Google's API quota (resets 13:30 IST).
- QC checks duration, size, audio, loudness (about -14 LUFS) and black frames before anything is queued.
