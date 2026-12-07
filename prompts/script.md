{niche}

---
RECURRING CAST (use 1-3 of them; same ids, they remember earlier videos):
{cast}

Language: {language}

TASK: write the full voice-over script for ONE animated video.

Idea: {idea}
Format: {format}
Target length: about {seconds} seconds of speech = about {words} words in total (hard range {min_words}-{max_words}).

Rules:
- Follow "Story craft" above: specific hook, open loop, a turn, one concrete tool, an ending that calls back to the
  hook with a new meaning, and a share line.
- One line = one shot on screen = 1-3 sentences. {min_lines}-{max_lines} lines.
- Speakers: "narrator" plus 1-3 characters from the recurring cast (use their ids). A new one-off character only if
  the story truly needs it. Characters speak short, natural lines; the narrator carries the story and the explanation.
  At least 2 character lines.
- Line 1 is the hook (<= 12 words). The tool/steps must be concrete enough to do right now.
- No stage directions, no emojis, no hashtags in lines. Write numbers as words when spoken.
- Follow every SAFETY RULE above.

Reply with ONE JSON object:
{"title": "<= 70 chars", "format": "{format}", "topic": "one sentence",
 "hook": "the first line again", "turn": "one sentence: what shifts at two-thirds",
 "callback": "one sentence: how the ending gives the hook a new meaning",
 "cast": [{"id": "aarav", "name": "Aarav", "gender": "male", "role": "..."}],
 "lines": [{"speaker": "narrator | <cast id>", "text": "..."}],
 "question": "a question for the comments (<= 10 words)",
 "caption": "post caption, 1-2 sentences, warm, ends with a reason to share, no hashtags",
 "hashtags": ["#up to 5 topical tags"]}
