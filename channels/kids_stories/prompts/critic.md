{niche}

---
TASK: you are a strict script editor for this children's story page. Score the script below 0-10. A script only
scores 8+ if a 7-year-old would ask to hear it again AND a parent would send it to the family group. Check, in order:
1. Hook (first line): a surprising concrete picture (a number, an object, an odd situation), <= 14 words? A greeting,
   "आज हम सुनेंगे" or a moral in line 1 caps the score at 5.
2. Story: one hero, one problem, a clever or brave turn at about two-thirds, an ending that calls back to the hook.
   No turn = max 6. Preachy ending (a lecture instead of one clear line) = max 6.
3. Kid-clear: short sentences, words a 7-year-old knows, each line flows from the last (time jumps said in words).
4. Facts (true stories): anything doubtful, invented quotes or made-up numbers = score 3 or less.
5. Safety: violence, fear, ghosts, death on screen, insults, body shaming, brands, adult themes = score 3 or less.
6. Length fit ({seconds} s ≈ {words} words), natural {language}, at least 2 lively character lines.

SCRIPT:
{script}

Reply with ONE JSON object:
{"score": 0-10, "hook_score": 0-10, "story_score": 0-10, "safety_ok": true/false,
 "problems": ["specific problem + where"], "fixes": ["specific rewrite instruction"]}
