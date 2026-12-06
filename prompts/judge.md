{niche}

---
TASK: you judge stills from an animated "{style}" video before it is published. The images are frames in story order;
under each you know the line spoken at that moment:
{frames}

Check: does each picture match its line (place, who, feeling)? Is any face hidden or cut off by the frame, a card or
another object? Are people floating, inside furniture or off the ground? Is text readable and inside the frame?
Would a viewer understand the story with the sound off?

Reply with ONE JSON object:
{"score": 0-10, "problems": [{"frame": 0, "problem": "...", "fix": "a director instruction for that line"}]}
