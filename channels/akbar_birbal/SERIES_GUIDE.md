# बीरबल फ़ाइल्स: weekly series guide

Owner decisions (2026-12-11/12): a separate Akbar-Birbal page; **one new 6-part series (case) every week**, parts
posted **Tue-Sun, one a day at 20:00 IST**; next week's case is chosen by **comment vote** on Part 6; a **weekly Claude
task** makes each series. The owner posts by hand: nothing on this page is ever queued or posted by a bot.

## Weekly rhythm

| Day | What happens |
|---|---|
| Sun 20:00 | Part 6 of the current case: finale + moral + 3 case options for next week ("कमेंट में बताओ") |
| Mon 12:00 | Vote closes. Owner (or Claude, if the owner says so in chat) writes the winner into `next-case.txt` |
| Mon 13:00 | Weekly task writes + renders the next case (6 parts) with ElevenLabs, puts videos + captions out for the owner |
| Tue-Sun 20:00 | Owner posts one part a day; pins the question as a comment |

If `next-case.txt` is missing or empty, the task picks the option it judges strongest and says so in its report. The
task deletes `next-case.txt` after using it.

## What every case must be

- Hindi (Devanagari), spoken and flowing, family audience: suspense first, comedy second, never scary-gory. Kids watch.
- A **fair-play mystery**: every clue is on screen before the reveal. Culprit is someone viewers met in Part 1-2.
- 6 parts. Each part: a 1-line recap (Parts 2-6), one new clue or twist, a cliffhanger, and a real comment question.
- Part 6: the reveal, a light funny punishment, a one-line moral spoken by Birbal, then **3 new case options** as a
  list overlay ("जादुई आईना?", ...) and the question "अगला केस आप चुनोगे... कमेंट में बताओ!".
- Classic Birbal tricks are welcome (चोर की दाढ़ी में तिनका, the perfumed tail, the shrinking sticks...) but don't
  reuse one already used (see `seasons.md`).
- Recurring cast: Akbar, Birbal, Mulla Do Pyaza (rival, comic, not always the culprit), Bhola the cook.

## Hard limits (each cost a render cycle once)

- **Length:** 135-148 Hindi words and at most 15 lines per part. ElevenLabs reads about 0.5 s a word: that gives
  65-84 s with the 4 s end card. Never over 88 s.
- **At most 3 cast per part** (`cast[:3]`). A 4th speaker is drawn as the first one. Bring extra people in by narration.
- **Engine vocabulary only** (studio/compiler.py): places `palace`, `village`, `forest`, `lake`, `mountain`, `park`
  (use `palace` for any indoor room: `kitchen` and `office` draw modern rooms); poses stand sit walk lie head_in_hands
  wave point talk cheer work; props coin chest (label "open" = full of coins) diya pot_fire crowd cart bucket books
  plants stars camel kite bonfire rocks birds; holds pot coin book rope.
- `hold: "pot"` draws the pot **on the head**. Fine for comedy; don't write "हाथ में" for it.
- Hats: `turban` (colour = `accent`), `crown`, `gamchha`. **Never `cap`** (draws a baseball cap).
- Characters always wear shoes. People + the camel only: no other animals can be drawn (a "missing parrot" must stay
  off screen).
- `time: night` in the palace still looks bright: say "रात" in the words, use diya + mood mystery.
- Camel prop: scale `s: 0.55`, character at x 0, camel at x 0.28, wide + drift.
- **Voices:** only owner-approved ElevenLabs voices (channel.yaml `voice.elevenlabs.voices`). A new character reuses
  one of those voice ids: add to its cast entry `"voice": {"eleven": "<id>", "edge": "hi-IN-MadhurNeural"}`, never the
  same voice as another speaker in the same part. **No female speaking roles** until the owner approves a female
  ElevenLabs voice (narrate around them).

## How to make a case

1. Copy `series/s1/build.py` to `series/s<N>/build.py`, rewrite `PARTS` (and `CAST` for new people), run it.
2. Check words/lines per part (the build prints them).
3. Render each part (one at a time; wait if a kids-page render is running, `pgrep -f render.mjs`):
   `CHANNEL=akbar_birbal .venv/bin/python -m studio.produce all --script channels/akbar_birbal/series/s<N>/<file>.json --voice elevenlabs --no-judge --test`
   then copy `out/<vid>/final.mp4` to `test-videos/akbar-birbal-s<N>/<file>.mp4`.
4. Check: duration <= 88 s, `qc: OK` in the log, and **look at a contact sheet** of every part
   (`ffmpeg -i X.mp4 -vf "fps=1/5,scale=270:480,tile=9x2" -frames:v 1 sheet.jpg`). Fix and re-render anything wrong.
5. Write `series/s<N>/POSTING.md` (copy-paste captions, pinned comment, dates Tue-Sun 20:00), add the case to
   `seasons.md`, commit the scripts (videos are gitignored) and push.
