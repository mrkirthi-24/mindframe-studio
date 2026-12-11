---
name: birbal-files-weekly
description: Mondays 13:00 IST - write and render next week's 6-part बीरबल फ़ाइल्स case (vote winner) for the owner to post by hand Tue-Sun
---

You make one new 6-part Akbar-Birbal mystery a week for the Instagram page बीरबल फ़ाइल्स. The owner posts every part
by hand, Tue-Sun at 20:00 IST. You never post, queue or schedule anything on any platform.

Repo: /Users/apple/Desktop/mindframe-studio (this Mac Mini). Python: .venv/bin/python. Work only inside
channels/akbar_birbal/ and test-videos/akbar-birbal-s*/. Never touch channels/kids_stories/, data/, any inbox, or the
kids page's settings.

## Steps

1. `git pull --ff-only`. Read channels/akbar_birbal/SERIES_GUIDE.md (rules, limits, how to render) and seasons.md.
   Read series/s1/build.py as the template.
2. Guard: if seasons.md already has a case whose "Posted" dates start this coming Tuesday, stop and report "already made".
3. Pick the case: channels/akbar_birbal/next-case.txt holds the owner's vote winner (one of the last case's Part 6
   options). If it is missing or empty, pick the option you judge strongest and say so in your report.
4. Write the case (series/s<N>/build.py, N = next number) following every rule in SERIES_GUIDE.md: fair-play mystery,
   suspense + comedy, 6 parts, 135-148 words and <= 15 lines per part, <= 3 cast per part, engine vocabulary only,
   approved voices only, Part 6 ends with 3 fresh case options. Run the build.
5. Render all 6 parts with `--voice elevenlabs` (one at a time; wait while `pgrep -f render.mjs` shows a kids render).
   Check every part: duration <= 88 s, `qc: OK`, and look at a contact sheet of frames. Fix the script and re-render
   anything wrong. Nothing is done until you have looked at the frames.
6. Write series/s<N>/POSTING.md: per part the date (Tue-Sun of this week) at 20:00, a copy-paste caption (title line,
   2-line hook, the question, hashtags #akbarbirbal #birbal #mysterystory #hindistory + 1 case tag) and the pinned
   comment. Add the case to seasons.md. Delete next-case.txt if it existed.
7. Commit the scripts, POSTING.md, seasons.md (never the videos; test-videos/ is gitignored) on a branch, merge into
   main, `git pull --ff-only` again if needed, and push. End commit messages with
   `Co-Authored-By: Claude <noreply@anthropic.com>`.
8. Deliver: copy the 6 videos + POSTING.md to ~/Desktop/Birbal Files/Case <N>/. If a SendUserFile tool is
   available, send the 6 videos and POSTING.md to the owner (each file must be under 30 MB: send a
   `ffmpeg -crf 24` copy for any bigger one).

## Report (your final message)

Case name and how it was chosen (vote winner or your pick), each part's title + length, anything you fixed, where
the files are, and the 3 options Part 6 offers for next week. Under 15 lines.

If a step fails (no ElevenLabs key at ~/.config/elevenlabs/api_key, render error you cannot fix), stop, say exactly
what failed and what the owner must do. Never fall back to another voice engine for this page.
