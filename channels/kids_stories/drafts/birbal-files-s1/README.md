# बीरबल फ़ाइल्स, सीज़न 1: शाही हार की चोरी (test season, DRAFTS)

**Status (2026-12-10): Parts 1-4 scheduled with the owner's approval**, one a day at 20:00 IST, Dec 10-13, on
YouTube, Instagram and Facebook, alongside the four daily videos (`channel.yaml` `schedule.extra_slots`; queued with
`tools/queue_videos.py --series "Birbal Files S1"`). Part 5: both endings held for Dec 15 20:00; the Part 4 vote picks one automatically. Make only
reads `../../inbox/*.json`, so files in this folder are never made into videos by the bot. Owner rule (2026-12-10):
nothing is posted without the owner's approval.

Why: test whether a serialized story that asks a question at the end of every part gets far more comments than our
normal one-shot stories, before starting a separate Akbar-Birbal page (idea from the @cousin.dre teardown,
`../../research/2026-12-10-cousin-dre-reel.md`).

## The story (a fair-play mystery: the clues point to the thief before the reveal)

Akbar's royal necklace vanishes overnight from the treasury that guard Bhima watches. Bhima says he stayed awake all
night and only two people came: gardener Ramu and merchant Seth Dhaniram. The thief is Bhima himself.

Each part has at most 3 characters: the pipeline keeps only a script's first 3 (`studio/writer.py`, `cast[:3]`), which
matches NICHE.md's "1-3 characters". Season cast: Akbar, Birbal, Bhima (guard), Ramu (gardener), Seth Dhaniram.

| Part | File | What happens | Question at the end | Clue for sharp viewers |
|---|---|---|---|---|
| 1 | `1-shahi-haar-gayab.json` | Theft; Bhima names two suspects; Birbal sees mud footprints | किस पर शक है: माली, सेठ... या कोई और? | "या कोई और?" |
| 2 | `2-mitti-ke-nishaan.json` | Prints lead to the garden; Birbal has Ramu put his foot beside a print: the print is far bigger, so Ramu is cleared; Seth is seen wearing a shiny necklace | क्या सेठ ही चोर है? हाँ या ना? | Whose shoes are that big? (Bhima is the tallest) |
| 3 | `3-seth-ka-haar.json` | Seth's necklace is glass (comic). The treasury lock wasn't broken, it was opened with the key, and Bhima proudly says the key never leaves his waist. Birbal: tonight the magic camel will tell | चोर कौन है? नाम लिखो | The key |
| 4 | `4-jadui-oont.json` | Midnight: everyone touches the "magic camel's" tail in a dark room; it never speaks. Birbal had put perfume on the tail; only Bhima's hands don't smell. The necklace is in his boot. Bhima: his village's crop failed | **Vote: सज़ा या माफ़ी?** The majority decides Part 5 | |
| 5a | `5a-faisla-saza.json` | If most say सज़ा: a month of work in the royal garden with Ramu, plus ten carts of grain for his village. "ग़लती की सज़ा मिलती है, पर सुधरने का मौक़ा भी" | Next mystery: आधी रात की घंटी या नक़ली सिक्कों का राज़? | |
| 5b | `5b-faisla-maafi.json` | If most say माफ़ी: forgiven, ten carts of grain, Bhima promises never to lie or steal again and becomes the most honest guard. "ज़रूरत हो तो माँगो, चुराओ नहीं" | Same next-mystery vote | |

Only one of 5a / 5b is ever posted: the one the Part 4 comments choose. Both versions keep the same moral core: stealing
is wrong, ask for help when you need it, and the king is fair and kind.

The final trick is the classic Birbal "magic donkey" tale (thief avoids touching the tail, his hands stay clean). It is
a camel here because the engine has no donkey; the camel is its only big animal prop.

Clues must match the drawings: kahani characters always wear shoes, so Part 2 clears Ramu by foot size, not by bare
feet.

## Posting plan (approved by the owner 2026-12-10)

- **All three platforms.** Owner: YouTube gets the most views; comments being off there (made for kids) is fine. The
  votes come from Instagram + Facebook comments.
- **One part a day at 20:00 IST**, Parts 1-4 on Dec 10-13. 20:00 because the Mac post timer runs Post at 20:05
  (Instagram has no API scheduling; YouTube and Facebook are scheduled ahead to the minute).
- **Part 4 vote (automatic, owner approved 2026-12-10):** both endings are queued as "held" for 2026-12-15 20:00.
  On Dec 14 at 20:00 (24 h after Part 4) Post counts सज़ा vs माफ़ी comments on Instagram + Facebook (one vote per
  person, a comment naming both counts for neither), queues the winner and drops the other (`studio/vote.py`).
  Tie or no votes: माफ़ी. If the comments cannot all be read, nothing is guessed (each ending says "most of you said
  ..."): both stay held and the owner picks. Live tally any time: Actions > Vote tally > Run.
- Series parts never go into the weekly compilation (`studio/compilation.py`): a cliffhanger in a mix has no ending.
- Pin Part 1 on the Instagram profile (owner action), so new viewers start at the beginning.

## How we judge the test

Comments are the point. Compare each part's comments with the page's normal story reels posted the same week:
- **Works:** Parts 1-4 average at least 3x the comments of a normal reel, and Part 4 (the vote) has the most.
- Also watch: views of Part 2-5 compared with Part 1 (do viewers come back?), shares, and follows during the series.
- **Doesn't work:** about the same comments as normal reels. Then the separate page isn't worth it yet.

## Rules this season bends (owner, please confirm)

1. NICHE.md asks every story to end on its moral. Parts 1-4 end on a question instead; only Part 5 gives the moral.
2. NICHE.md says keep the classic version of folk tales. The core trick is classic; the investigation and the vote
   ending are new.
3. Facebook demotes "comment YES if..." bait. Our questions are real story questions whose answers change what
   happens, but watch Facebook reach on these posts.

## Files

- `*.json`: scripts in the same format as `../../inbox/` (with shots). Preview renders: `test-videos/birbal-files-s1/`.
- Renders on the owner's Mac (gitignored `out/`): Parts 1-4 = `20261210-0806`, `-0830`, `-0834`, `-0837` (queued);
  5a = `out/20261210-0821-kahani`, 5b = `out/20261210-0824-kahani` (ready to queue after the vote, no re-render).
- Check one: `CHANNEL=kids_stories .venv/bin/python -m studio.produce prepare --script <file> --voice fake --no-judge --test`
- Camel shots: prop scale `"s": 0.55`, the character at `x: 0` and the camel at `x: 0.28`, wide shot, `drift`, beats
  under about 4.5 s. At full size the camel is about 90% of a 9:16 frame wide and walks right about 90 px a second,
  so it leaves the shot (`engine/src/styles/kahani/props2d.tsx`, `camel()`).
