"""DIRECTOR: one shot per script line. A free model plans the shots (studio/prompts/director.md, in batches of 18 lines
for long videos); without a model, or for any line it skipped, the automatic director below plans from keywords.
Either way compiler.py checks every id and fixes the plan, so a bad model answer can never break a render."""

import json
import random
import re

from . import common
from .common import log
from .llm import LLMUnavailable

BATCH = 18

# keyword -> (place, time) for the automatic director
PLACE_WORDS = [
    (r"\b(2|two|3|three) ?am\b|\bnight\b|\bbed\b|\bsleep|\binsomnia|\bpillow", ("bedroom", "night")),
    (r"\bmorning\b|\bwake|\bsunrise|\bdawn", ("bedroom", "dawn")),
    (r"\boffice\b|\bwork\b|\bdeadline|\bboss|\bmeeting|\bemail|\bjob\b", ("office", "day")),
    (r"\bclass|\bexam|\bschool|\bteacher|\bstudy|\bhomework|\bpresentation", ("classroom", "day")),
    (r"\bcafe|\bcoffee|\bfriend|\bchat\b|\btalk(ed)? to", ("cafe", "day")),
    (r"\btherap|\bcounsel|\bprofessional|\bdoctor", ("therapy_room", "day")),
    (r"\bkitchen|\bcook|\bdinner|\beat(ing)?\b|\bfood|\bcereal", ("kitchen", "evening")),
    (r"\bwalk|\bpark|\boutside|\bnature|\bfresh air|\bsun\b", ("park", "day")),
    (r"\bcity|\bcrowd|\bstreet|\bcommut|\bnoise", ("city_street", "evening")),
    (r"\bbus\b|\btrain\b|\bwaiting\b", ("bus_stop", "day")),
    (r"\bocean|\bbeach|\bwave(s)?\b|\bsea\b", ("beach", "day")),
    (r"\bbrain|\bmind\b|\bthought|\bnervous system|\bbody thinks|\bamygdala|\bfeelings? (are|is)", ("mind_space", "night")),
    (r"\bphone|\bscroll|\bsocial media|\binstagram|\bpost(ed|s)?\b|\bfeed\b", ("living_room", "night")),
]
FEEL = [
    (r"\banx|\bworr|\bpanic|\bnervous|\bstress|\boverthink|\bwhat if|\bracing", ("anxious", "hug_self", ["thought_cloud"])),
    (r"\bsad|\blonely|\bcr(y|ied)|\bheavy|\bempty|\bfailing|\bbehind|\bworthless", ("sad", "head_in_hands", ["storm_cloud"])),
    (r"\btired|\bexhaust|\bburn(ed|t)? ?out|\bdrained", ("tired", "sit", ["dust"])),
    (r"\bangry|\bfrustrat|\bannoy", ("angry", "stand", [])),
    (r"\bbreath|\binhale|\bexhale|\bin for|\bout for|\bhold for", ("calm", "breathe", ["sparkles"])),
    (r"\bkind|\bgentle|\bcompassion|\bfriend to yourself|\byou matter|\bnot alone", ("hopeful", "stand", ["heart_glow"])),
    (r"\bbetter|\bhelp(s|ed)?\b|\bcalm|\bquieter|\blighter|\bproud|\bgrowth|\bstart", ("hopeful", "stand", ["light_rays"])),
    (r"\bwait,? really|\bwhat\?|\bsurpris|\bhuh\b", ("surprised", "stand", [])),
    (r"\bphone|\bscroll", ("neutral", "phone", [])),
]


def home_place(script):
    """the story's main place: the first place keyword in the script that is not the inner world"""
    text = " ".join(ln["text"] for ln in script["lines"]).lower()
    for pat, pt in PLACE_WORDS:
        if pt[0] != "mind_space" and re.search(pat, text):
            return pt
    return ("living_room", "evening")


def auto_shot(i, line, script, prev, rng, home=("living_room", "day"), inner=0):
    text = line["text"].lower()
    place, time = prev.get("place", home[0]), prev.get("time", home[1])
    if place == "mind_space" or line["speaker"] != "narrator":
        place, time = home  # characters talk in the real world; the inner world is visited, not lived in
    for pat, pt in PLACE_WORDS:
        if re.search(pat, text):
            if pt[0] == "mind_space" and (line["speaker"] != "narrator" or inner >= 2):
                continue
            place, time = pt
            break
    expr, pose, fx = "neutral", "stand", []
    for pat, (e, p, f) in FEEL:
        if re.search(pat, text):
            expr, pose, fx = e, p, f
            break
    cast_ids = [c["id"] for c in script["cast"]]
    speaker = line["speaker"]
    lead = speaker if speaker in cast_ids else (prev.get("focus") if prev.get("focus") in cast_ids else (cast_ids[0] if cast_ids else None))
    actors = []
    if lead:
        actors.append({"id": lead, "x": 0.5, "pose": "talk" if speaker == lead and pose == "stand" else pose, "expression": expr, "facing": "front", "talking": speaker == lead})
    # a second character joins when they talk to each other
    others = [c for c in cast_ids if c != lead]
    if others and (speaker in cast_ids and prev.get("speaker") in others or rng.random() < 0.25):
        o = prev.get("speaker") if prev.get("speaker") in others else others[0]
        actors = [dict(actors[0], x=0.3, facing="right"), {"id": o, "x": 0.72, "pose": "stand", "expression": "neutral" if expr in ("sad", "anxious") else expr, "facing": "left", "talking": False}]
    shot = "wide" if i == 0 else rng.choice(["medium", "close", "medium", "wide"])
    move = rng.choice(["push_in", "drift", "static", "pull_out", "pan_left", "pan_right"])
    overlay = {"kind": "none"}
    if i == 0:
        overlay = {"kind": "title", "text": script.get("title", "")[:48]}
    elif pose == "breathe":
        overlay = {"kind": "breath"}
    elif re.search(r"\btry this\b|\bhere'?s (what|how)\b|\bstep\b|\bfirst,|\bthen\b|\bwrit(e|ing)\b|\bname it\b", text):
        k = _keypoint(line["text"]) if line["speaker"] == "narrator" else None
        if k:
            overlay = {"kind": "keypoint", "text": k}
    if place == "mind_space":
        fx = list({*fx, "sparkles"})[:2]
    cut = "cut" if place == prev.get("place") else rng.choice(["fade", "wipe"])
    return {"line": i, "place": place, "time": time, "cast": actors, "shot": shot, "move": move, "focus": lead, "fx": fx[:2], "overlay": overlay, "mood": _mood(expr), "cut": cut, "speaker": speaker}


CUE = r"\b(tr(y|ies)|writ\w*|breath\w*|nam(e|ing)\w*|notic\w*|step\w*|keep\w*|put\w*|ask\w*|tell\w*|plan\w*|paus\w*|compar\w*|repeat\w*|count\w*)\b"


def _keypoint(text):
    """the sentence that holds the tool (4-9 words), else nothing: a card never shows half a thought or filler"""
    sents = [re.sub(r"^(so|then|and|okay|now),?\s+", "", s.strip(), flags=re.I) for s in re.split(r"(?<=[.!?])\s+", text) if s.strip()]
    good = [s for s in sents if 4 <= len(s.split()) <= 9 and re.search(CUE, s.lower()) and not re.match(r"(?i)here'?s\b", s)]
    if not good:
        return None
    k = max(good, key=len).rstrip(".")  # the fuller sentence carries the tool
    return k[0].upper() + k[1:]


def _mood(expr):
    return {"anxious": "tense", "sad": "sad", "tired": "sad", "angry": "tense", "calm": "calm", "hopeful": "hopeful", "happy": "upbeat", "surprised": "mystery"}.get(expr, "calm")


def auto_plan(script, seed):
    rng = random.Random(seed)
    home = home_place(script)
    shots, prev, inner = [], {}, 0
    for i, ln in enumerate(script["lines"]):
        s = auto_shot(i, ln, script, prev, rng, home, inner)
        inner = inner + 1 if s["place"] == "mind_space" else 0
        shots.append(s)
        prev = s
    return shots


def plan(cfg, sess, script, style, seed, notes=None):
    """-> list of shots, one per line (model where possible, automatic elsewhere) + info.
    A script that brings its own "shots" (hand-directed, e.g. the launch videos) is used as it is; the compiler still
    checks every id and rule."""
    auto = auto_plan(script, seed)
    own = {s["line"]: s for s in script.get("shots") or [] if isinstance(s, dict) and isinstance(s.get("line"), int)}
    if own:
        lines = script["lines"]
        log(f"director: script brings {len(own)}/{len(lines)} shots")
        return [dict(own[i], speaker=lines[i]["speaker"]) if i in own else auto[i] for i in range(len(lines))], {"director": "script", "model_shots": 0}
    if sess is None:
        return auto, {"director": "auto"}
    niche = (common.niche_dir(cfg) / "NICHE.md").read_text(encoding="utf-8")
    cast = ", ".join(f"{c['id']} ({c['name']}, {c['gender']}, {c.get('role', '')})" for c in script["cast"])
    got = {}
    lines = script["lines"]
    try:
        for b in range(0, len(lines), BATCH):
            chunk = "\n".join(f"{i}: {lines[i]['speaker']}: {lines[i]['text']}" for i in range(b, min(len(lines), b + BATCH)))
            if b:
                chunk = f"(lines 0-{b - 1} were planned already; line {b - 1} was at place {got.get(b - 1, auto[b - 1])['place']})\n" + chunk
            ask = common.fill(common.prompt("director.md"), niche=niche, style=style, cast=cast, lines=chunk)
            if notes:
                ask += "\n\nA reviewer looked at the first version. Fix these problems:\n" + "\n".join(f"- line {n.get('line', '?')}: {n.get('fix') or n.get('problem')}" for n in notes)
            r = sess.json("director", "You are a film director for calm, emotional animated shorts. JSON only.", ask, max_tokens=9000)
            for s in r.get("shots", []):
                if isinstance(s, dict) and isinstance(s.get("line"), int) and b <= s["line"] < len(lines):
                    got[s["line"]] = s
    except LLMUnavailable as e:
        log(f"director: {e} (automatic director fills the rest)", "WARN")
    shots = [dict(got[i], line=i, speaker=lines[i]["speaker"]) if i in got else auto[i] for i in range(len(lines))]
    log(f"director: model planned {len(got)}/{len(lines)} shots")
    return shots, {"director": "freellm" if got else "auto", "model_shots": len(got)}


def dump(shots):
    return json.dumps(shots, ensure_ascii=False, indent=1)
