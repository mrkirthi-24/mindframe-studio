{niche}

---
RECURRING CAST (use their ids and keep their character; add one-off characters with new ids when needed):
{cast}

WHAT HAS WORKED ON THIS PAGE SO FAR:
{learnings}

Language: {language}

TASK: write the full voice-over script for ONE animated story video for children.

Idea: {idea}
Target length: about {seconds} seconds of speech = about {words} words in total (hard range {min_words}-{max_words}).

Rules:
- Follow "Story craft" above: a surprising hook, one hero, one problem, a turn at about two-thirds, a happy or proud
  ending that calls back to the hook, and a last narrator line that states the one idea in a sentence a child repeats.
- One line = one shot on screen = 1-2 short sentences. {min_lines}-{max_lines} lines.
- Speakers: "narrator" plus 1-3 characters (cast ids). Characters speak short, lively lines; at least 2 character lines.
- Line 1 is the hook (<= 14 words). Simple spoken Hindi a 7-year-old understands, in Devanagari; "तुम" to the child.
- True stories: only widely documented facts; if unsure of a number or detail, leave it out. Never invent a quote.
- Never: violence, fear, ghosts, death on screen, insults, body shaming, brands, adult themes.
- No stage directions, no emojis, no hashtags in lines. Write spoken numbers as words.

Reply with ONE JSON object:
{"title": "<= 40 chars, Hindi, one emoji at the end", "tag": "सच्ची कहानी | मज़ेदार कहानी | अकबर-बीरबल | तेनाली राम | प्रेरक कहानी",
 "format": "story", "topic": "one English sentence", "hook": "the first line again",
 "turn": "one sentence", "callback": "one sentence: how the ending gives the hook a new meaning",
 "cast": [{"id": "birbal", "name": "Birbal", "gender": "male", "role": "..."}],
 "lines": [{"speaker": "narrator | <cast id>", "text": "..."}],
 "question": "a question a child can answer in the comments (<= 10 words, Hindi)",
 "caption": "1-2 Hindi sentences that tease the story for parents, no hashtags",
 "hashtags": ["#series tag first, e.g. #akbarbirbal, #tenaliraman, #truestory, #panchatantra", "#one more specific tag"]}
