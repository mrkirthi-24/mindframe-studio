# Short-form v2: story changes (owner approved and applied 2026-12-12)

Why: Instagram brings 97% of views. Account Status is clean (recommendations allowed), yet every reel stops at about
115-170 views, people watch 9-14 s of a 46-62 s reel, and 0 shares on all 11. The fix has to be in the videos.

## Writer rules (now NICHE.md story craft 1-8 and the writer task, section 5)

1. **Length: 30-40 s of speech, whole video 45 s or less.** 8-9 lines, at most 95 spoken words (now 10-12 lines,
   about 125 words, 57-62 s). Cut the scene-setting line: the hook does that job.
2. **Line 1 is the strangest moment of the story, or the secret only the viewer knows.** Not the start of the plot.
   "बीरबल रो रहे थे, और बादशाह के हाथ में गन्ने के टुकड़े!" instead of "बीरबल दरबार देर से आए". The title asks
   the *why* of that picture; the on-screen text from frame 1 is the same question in 6 words or fewer.
   Line 2 starts "how it happened" in 10 words or fewer.
3. **A "your turn" pause in about half the scripts.** Just before the answer, the narrator asks the child what they
   would do ("रुको! तुम बादशाह होते, तो क्या करते?"). Worded fresh each time. It gets comments and rewatches.
4. **Write for one sender.** The script caption opens by naming who the parent should send it to, someone specific
   ("जिस घर में एक छोटा ज़िद्दी बच्चा है, उन्हें ये ज़रूर भेजिए"), not "share karo". A spoken tell-a-friend line
   ("ये कहानी कल दोस्त को सुनाना!") in at most 1 script in 3, always worded differently, always "tell / ask a
   friend", never "send" or "follow" (NICHE.md: no pressure).
5. **The last line brings back the hook's picture**, then the idea, so the loop restarts ("इसीलिए बीरबल रो रहे थे!").
6. **No fixed phrases.** YouTube's inauthentic-content rule names templated storylines; rules 3-5 are moves, not
   sentences to repeat.

## Samples (the next two unused inbox scripts, rewritten in place)

| | Before | After (draft) |
|---|---|---|
| A: बीरबल और बच्चे की ज़िद (Jan 4 19:30) | 12 lines, 125 words, opens "एक तरफ़ बादशाह अकबर, दूसरी तरफ़ एक रोता बच्चा" | now in the inbox: 9 lines, 98 words, about 45 s; cold open on Birbal crying, "what would you do?" pause, ends on the hook |
| B: रास्ते का पत्थर (Jan 5 12:30) | 10 lines, 126 words | now in the inbox: 9 lines, 97 words, about 44 s; opens on the gold only the viewer knows about, ends with a tell-a-friend line; also fixes the king's role (was "King Krishnadevaraya") |

Both pass `produce prepare --test` (fake voice, so lengths are estimates; Gemini Puck may differ by a few seconds).
First-frame stills checked: hook text on screen from frame 1, characters in frame. The engine has no tears or
sugarcane, so A's first frame shows Birbal head-in-hands, not crying with a cane.

## Two things outside the scripts (found while drafting)

- **End card is 4.0 s** (`studio/compiler.py`, `endcard_s = 4.0`); playbook rule 2 says under 3 s so the loop isn't
  broken by dead air. Code change.
- **The script caption isn't line 1 on Instagram/Facebook.** `studio/metadata.py` puts the channel lead ("ये कहानी
  बच्चों को आज रात सुनाइए ✨") first, and the generic send line further down, so a specific "send this to..." line
  lands after the "... more" cut. Config/code change.

## The catch: timing

88 rendered videos (about 3 weeks at 4 a day) and 12 unused inbox scripts (Jan 4-13) are all old form, so scripts
written under the new rules from today reach viewers around Jan 14; the two samples post Jan 4 and Jan 5.
To learn this month, new-form scripts need to jump the queue (for example 1 of the 4 daily slots from Dec 15, which
also gives a clean before/after test on Instagram watch % and shares).
