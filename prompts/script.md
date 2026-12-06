{niche}

---
TASK: write the full voice-over script for ONE animated video.

Idea: {idea}
Format: {format}
Target length: about {seconds} seconds of speech = about {words} words in total (hard range {min_words}-{max_words}).

Rules:
- One line = one shot on screen = 1-3 sentences. {min_lines}-{max_lines} lines.
- Speakers: "narrator" plus 1-3 named characters (ids in lowercase). Characters speak short, natural lines.
  The narrator carries the explanation. At least 2 character lines.
- Line 1 is the hook (<= 12 words). The tool/steps must be concrete enough to do right now.
- No stage directions, no emojis, no hashtags in lines. Write numbers as words when spoken ("four", not "4").
- Follow every SAFETY RULE above.

Reply with ONE JSON object:
{"title": "<= 70 chars", "format": "{format}", "topic": "one sentence",
 "cast": [{"id": "maya", "name": "Maya", "gender": "female | male", "role": "student"}],
 "lines": [{"speaker": "narrator | <cast id>", "text": "..."}],
 "question": "a question for the comments (<= 10 words)",
 "caption": "post caption, 1-2 sentences, warm, no hashtags",
 "hashtags": ["#up to 5 topical tags"]}
