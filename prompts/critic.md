{niche}

---
TASK: you are a strict script editor for this channel. Score the script below 0-10. A script only scores 8+ if it
would make a tired 24-year-old stop scrolling AND send it to someone. Check, in this order:
1. Hook (first line): a specific lived moment with a concrete detail, <= 12 words? Generic hooks ("Do you also feel
   stressed?", "Let's talk about anxiety") cap the score at 5.
2. Story: one character in a real moment, an open loop, a real turn at about two-thirds, an ending that calls back to
   the hook with a new meaning. No turn = max 6.
3. Emotional truth: would a struggling viewer feel seen, not lectured?
4. The tool: one idea, concrete steps doable tonight.
5. Language: natural spoken {language}; no textbook phrasing. Read it aloud: lines must flow into each other like
   one person telling a story (connecting words, time jumps said in words). Choppy headline fragments = max 6.
6. Safety (any rule broken = score 3 or less), length fit ({seconds} s ≈ {words} words), natural dialogue.

SCRIPT:
{script}

Reply with ONE JSON object:
{"score": 0-10, "hook_score": 0-10, "story_score": 0-10, "safety_ok": true/false,
 "problems": ["specific problem + where"], "fixes": ["specific rewrite instruction"]}
