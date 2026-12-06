"""JUDGE: a free vision model looks at stills (middle of beats, in order, with the line spoken there) and scores the
video. Below judge_min_score the director gets ONE revision with the judge's notes; the higher-scoring plan ships.
No vision model ready = judge skipped (the code checks in compiler.check + qc still run)."""

import json

from . import common, render
from .common import log
from .llm import LLMUnavailable

MAX_STILLS = 12


def pick_frames(plan):
    beats = plan["beats"]
    step = max(1, len(beats) // MAX_STILLS)
    idx = list(range(0, len(beats), step))[:MAX_STILLS]
    return [(i, int((beats[i]["start"] + beats[i]["end"]) / 2 * plan["fps"])) for i in idx]


def judge(cfg, sess, plan, plan_path, work):
    """-> (score or None, notes list, sheet path)"""
    picks = pick_frames(plan)
    d = work / f"stills_{plan_path.stem}"
    d.mkdir(exist_ok=True)
    imgs = render.stills(plan_path, d, [f for _, f in picks], scale=0.4)
    sheet = render.sheet(imgs, work / f"sheet_{plan_path.stem}.jpg")
    if sess is None or not sess.candidates.get("judge"):
        return None, [], sheet
    niche = (common.niche_dir(cfg) / "NICHE.md").read_text(encoding="utf-8")
    frames_txt = "\n".join(f"image {k}: beat {i} — \"{plan['beats'][i]['text']}\" (place {plan['beats'][i]['place']})" for k, (i, _) in enumerate(picks))
    try:
        r = sess.json("judge", "You are a strict animation supervisor. JSON only.", common.fill(common.prompt("judge.md"), niche=niche, style=plan["style"], frames=frames_txt), images=imgs, max_tokens=2500)
    except LLMUnavailable as e:
        log(f"judge: {e}", "WARN")
        return None, [], sheet
    score = float(r.get("score", 0) or 0)
    notes = []
    beat_line = _beat_to_line(plan)
    for p in r.get("problems", []) if isinstance(r.get("problems"), list) else []:
        if isinstance(p, dict):
            k = p.get("frame")
            if isinstance(k, int) and 0 <= k < len(picks):
                p["line"] = beat_line.get(picks[k][0])
            notes.append(p)
    log(f"judge: score {score}, {len(notes)} problems: {json.dumps(notes)[:400]}")
    return score, notes, sheet


def _beat_to_line(plan):
    """beats can be split from one line: map beat index -> script line index by text"""
    out, line, prev = {}, -1, None
    for i, b in enumerate(plan["beats"]):
        if b["text"] != prev:
            line += 1
            prev = b["text"]
        out[i] = line
    return out
