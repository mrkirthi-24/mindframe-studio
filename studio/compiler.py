"""COMPILER: script + voice timings + director shots -> engine plan.json (engine/src/core/types.ts).
Every id is checked against the engine's vocabulary and every rule below is enforced in code, so whatever a model
answered, the render cannot break and the picture follows the channel rules:
  - beats tile the whole voice track; a line longer than 8 s is split into two beats (fresh shot) so nothing sits still
  - the speaker of a line is on screen with "talking" true; only speakers' mouths move, timed to their own words
  - at most 3 actors, at least 0.25 apart (a hugging pair stands closer); impossible poses are replaced (lie needs a bed/ground, hug needs 2 people)
  - an info card forces a wide shot (cards never cover a face); a breathing guide needs >= 4 s
  - never the same shot+move three beats in a row; fades/wipes only when the place changes
"""

import random

from .common import channel_cast, language, log, stable_seed

PLACES = ["bedroom", "living_room", "kitchen", "office", "classroom", "cafe", "therapy_room", "park", "city_street", "rooftop", "beach", "forest", "bus_stop", "mind_space",
          "village", "mountain", "palace", "cricket_ground", "launch_pad", "lake"]
TIMES = ["day", "evening", "night", "dawn"]
POSES = ["stand", "sit", "walk", "lie", "hug_self", "head_in_hands", "breathe", "wave", "point", "phone", "talk", "cheer", "hug", "work"]
EXPRS = ["neutral", "happy", "sad", "anxious", "calm", "surprised", "tired", "angry", "hopeful"]
SHOTS = ["wide", "medium", "close"]
MOVES = ["static", "push_in", "pull_out", "pan_left", "pan_right", "drift"]
FX = ["rain", "snow", "sparkles", "petals", "dust", "thought_cloud", "heart_glow", "storm_cloud", "speed_lines", "light_rays"]
OVERLAYS = ["none", "title", "keypoint", "breath", "quote", "list", "stat"]
PROPS = ["coin", "stumps", "bat", "ball", "newspapers", "birds", "rocket", "airplane", "hammer", "rocks", "pot_fire", "diya", "chest", "bucket", "books",
         "trophy", "crowd", "plants", "stars", "cart", "chalk_line", "camel", "kite", "bonfire", "pass"]
STYLES = ["2d", "anime", "3d", "toon", "kahani"]
HOLDS = ["bat", "hammer", "newspaper", "coin", "rope", "book", "pot", "javelin", "egg"]
MOODS = ["calm", "hopeful", "tense", "sad", "upbeat", "mystery"]
CUTS = ["cut", "fade", "wipe"]

SYN = {
    "home": "living_room", "room": "bedroom", "house": "living_room", "school": "classroom", "street": "city_street", "city": "city_street",
    "coffee_shop": "cafe", "garden": "park", "outside": "park", "work": "office", "therapist_office": "therapy_room", "mind": "mind_space",
    "brain": "mind_space", "inner_world": "mind_space", "sea": "beach", "woods": "forest", "roof": "rooftop", "morning": "dawn", "sunset": "evening",
    "afternoon": "day", "sitting": "sit", "standing": "stand", "walking": "walk", "lying": "lie", "lay": "lie", "crying": "head_in_hands",
    "breathing": "breathe", "waving": "wave", "pointing": "point", "talking": "talk", "worried": "anxious", "scared": "anxious", "nervous": "anxious",
    "stressed": "anxious", "upset": "sad", "relieved": "calm", "peaceful": "calm", "excited": "happy", "smiling": "happy", "content": "calm",
    "shocked": "surprised", "exhausted": "tired", "frustrated": "angry", "medium_close": "close", "closeup": "close", "close_up": "close",
    "full": "wide", "establishing": "wide", "zoom_in": "push_in", "dolly_in": "push_in", "zoom_out": "pull_out", "dolly_out": "pull_out",
    "pan": "pan_right", "hold": "static", "sparkle": "sparkles", "hearts": "heart_glow", "cloud": "thought_cloud", "thoughts": "thought_cloud",
    "dissolve": "fade", "crossfade": "fade", "slide": "wipe",
    "court": "palace", "darbar": "palace", "fort": "palace", "hill": "mountain", "hills": "mountain", "river": "lake", "pond": "lake",
    "stadium": "cricket_ground", "ground": "cricket_ground", "maidan": "cricket_ground", "rocket_site": "launch_pad", "gaon": "village",
    "farm": "village", "hammering": "work", "digging": "work", "working": "work", "pulling": "work", "number": "stat", "big_number": "stat",
    "newspaper": "newspapers", "paper": "newspapers", "bird": "birds", "plane": "airplane", "box": "chest", "lamp": "diya", "star": "stars",
}

SKIN = ["#f6d5bd", "#f2c7a5", "#e0ac84", "#c68b62", "#a66e4a", "#7d4f33", "#5c3a24"]
HAIR = ["#1f1a24", "#3b2a4a", "#5a3825", "#8a5a33", "#c48a4a", "#e8c37d", "#7a7a85", "#b0413e"]
TOPS = ["#7aa6e0", "#d1495b", "#8fc28a", "#8e5bb5", "#9b8ce0", "#f2d16b", "#5fb3b3", "#2a9d8f", "#6f86d6"]
HUG_GAP = 0.16  # distance between two people hugging (normal spacing is >= 0.25)
# words the engine draws itself, per channel.language
LABELS = {"en": {"breathIn": "Breathe in…", "breathOut": "Breathe out…"}, "hi": {"breathIn": "साँस अंदर…", "breathOut": "साँस बाहर…"}}
BOTTOMS = ["#3d405b", "#4a4e69", "#2f3e46", "#5c4b51", "#344e41", "#4d5b8a"]
ACCENTS = ["#6fa8dc", "#8bc34a", "#ff8fab", "#ffb347", "#b39ddb", "#4db6ac"]


def pick(v, allowed, default):
    v = str(v or "").strip().lower().replace(" ", "_").replace("-", "_")
    v = SYN.get(v, v)
    return v if v in allowed else default


LOOK_KEYS = {"skin", "hair", "hairStyle", "top", "bottom", "accent", "body", "height", "glasses", "beard", "head", "outfit", "mustache", "bindi", "earrings",
             "hat", "kid", "pattern"}


def looks(script, seed, fixed=None):
    """deterministic look per character (same id = same look in every video). A recurring character from cast.json
    (fixed) or a script that gives a "look" keeps those exact values; anything it leaves out is generated as usual."""
    fixed = fixed or {}
    cast, used_tops = [], {(fixed.get(c["id"]) or c).get("look", {}).get("top") for c in script["cast"]} - {None}
    for k, c in enumerate(script["cast"]):
        r = random.Random(stable_seed(c["id"], c["name"]))
        male = c["gender"] == "male"
        own = {k2: v for k2, v in ((fixed.get(c["id"]) or c).get("look") or {}).items() if k2 in LOOK_KEYS}
        top = own.get("top") or next((t for t in [TOPS[(r.randrange(len(TOPS)) + j) % len(TOPS)] for j in range(len(TOPS))] if t not in used_tops), TOPS[0])  # nobody dresses alike
        used_tops.add(top)
        cast.append(
            {
                "id": c["id"],
                "name": c["name"],
                "look": {
                    "skin": r.choice(SKIN),
                    "hair": r.choice(HAIR),
                    "hairStyle": r.choice(["short", "short", "spiky", "curly", "bald"] if male else ["long", "bob", "bun", "curly", "long"]),
                    "top": top,
                    "bottom": r.choice(BOTTOMS),
                    "accent": r.choice(ACCENTS),
                    "body": r.choice(["slim", "average", "average", "round"]),
                    "height": round((1.04 if male else 0.98) + r.uniform(-0.05, 0.05), 3),
                    "glasses": r.random() < 0.25,
                    "beard": male and r.random() < 0.25,
                    "head": r.choice(["round", "square", "oval", "wide", "tall"]),
                    "outfit": r.choice(["tee", "shirt", "hoodie"] if male else ["kurti", "tee", "kurti", "shirt"]),
                    "mustache": male and r.random() < 0.2,
                }
                | own,
            }
        )
        if cast[-1]["look"].get("kid"):  # a child never gets a beard or moustache
            cast[-1]["look"].update(beard=False, mustache=False)
    return cast


def _overlay(o, beat_len):
    if not isinstance(o, dict):
        return {"kind": "none"}
    kind = pick(o.get("kind"), OVERLAYS, "none")
    text = " ".join(str(o.get("text") or "").split())
    items = [" ".join(str(i).split())[:34] for i in (o.get("items") or []) if str(i).strip()][:4]
    if kind == "breath" and beat_len < 4:
        kind, text = "keypoint", "Breathe slowly"
    if kind in ("title", "keypoint", "quote") and not text:
        kind = "list" if items else "none"
    if kind == "list" and len(items) < 2:
        kind, text = ("keypoint", items[0]) if items else ("none", "")
    if kind == "stat" and not items:
        kind = "keypoint" if text else "none"
    limit = {"title": 48, "keypoint": 60, "quote": 110, "stat": 40}.get(kind, 0)
    if limit and len(text) > limit:
        text = text[:limit].rsplit(" ", 1)[0] + "…"
    out = {"kind": kind}
    if text and kind in ("title", "keypoint", "quote", "stat"):
        out["text"] = text
    if kind == "list":
        out["items"] = items
    if kind == "stat":
        out["items"] = [items[0][:16]]
    return out


def _actors(raw, cast_ids, speaker, place, rng):
    seen, actors = set(), []
    for a in raw if isinstance(raw, list) else []:
        if not isinstance(a, dict) or a.get("id") not in cast_ids or a["id"] in seen:
            continue
        seen.add(a["id"])
        try:
            x = min(1.0, max(0.0, float(a.get("x", 0.5))))
        except (TypeError, ValueError):
            x = 0.5
        actors.append(
            {
                "id": a["id"],
                "x": x,
                "pose": pick(a.get("pose"), POSES, "stand"),
                "expression": pick(a.get("expression"), EXPRS, "neutral"),
                "facing": a.get("facing") if a.get("facing") in ("left", "right", "front") else "front",
                "talking": False,
            }
            | ({"hold": a["hold"]} if a.get("hold") in HOLDS else {})
        )
    if speaker in cast_ids and speaker not in seen:
        actors.insert(0, {"id": speaker, "x": 0.5, "pose": "talk", "expression": "neutral", "facing": "front", "talking": True})
    if not actors and cast_ids:
        actors = [{"id": cast_ids[0], "x": 0.5, "pose": "stand", "expression": "neutral", "facing": "front", "talking": False}]
    actors = actors[:3]
    # spacing: spread evenly if any two are closer than 0.25
    xs = sorted(a["x"] for a in actors)
    if any(b - a < 0.25 for a, b in zip(xs, xs[1:])):
        slots = {1: [0.5], 2: [0.3, 0.72], 3: [0.18, 0.5, 0.82]}[len(actors)]
        for a, x in zip(sorted(actors, key=lambda a: a["x"]), slots):
            a["x"] = x
    # two people hugging stand inside each other's reach, facing in (spread apart, it reads as two self-hugs)
    huggers = sorted((a for a in actors if a["pose"] == "hug"), key=lambda a: a["x"])
    if len(huggers) == 2:
        others = [a for a in actors if all(a is not h for h in huggers)]
        mid = 0.5
        if others:  # a bystander keeps its side of the frame, the pair takes the other, >= 0.25 apart
            right = others[0]["x"] >= 0.5
            others[0]["x"] = 0.8 if right else 0.2
            mid = 0.36 if right else 0.64
        huggers[0].update(x=round(mid - HUG_GAP / 2, 3), facing="right")
        huggers[1].update(x=round(mid + HUG_GAP / 2, 3), facing="left")
    for a in actors:
        a["talking"] = a["id"] == speaker
        if a["pose"] == "hug" and len(actors) < 2:
            a["pose"] = "hug_self"
        if a["pose"] == "lie" and place not in ("bedroom", "park", "beach", "living_room", "mind_space", "village", "forest"):
            a["pose"] = "sit"
        if len(actors) > 1 and a["facing"] == "front" and a["talking"]:
            a["facing"] = "right" if a["x"] < 0.5 else "left"
    if sum(a["pose"] == "lie" for a in actors) > 1:
        for a in actors[1:]:
            if a["pose"] == "lie":
                a["pose"] = "sit"
    return actors


def _props(raw, place):
    """story props: known ids only, at most 4, x clamped; 'pass' only on the mountain"""
    out = []
    for q in raw if isinstance(raw, list) else []:
        if not isinstance(q, dict):
            continue
        pid = pick(q.get("id"), PROPS, "")
        if not pid or (pid == "pass" and place != "mountain") or any(o["id"] == pid for o in out):
            continue
        try:
            x = min(1.0, max(0.0, float(q.get("x", 0.5))))
        except (TypeError, ValueError):
            x = 0.5
        one = {"id": pid, "x": x}
        if q.get("label"):
            one["label"] = str(q["label"])[:12]
        if q.get("s"):
            try:
                one["s"] = min(2.5, max(0.4, float(q["s"])))
            except (TypeError, ValueError):
                pass
        out.append(one)
    return out[:4]


def frame_for(cfg, seconds):
    f = cfg.get("frame", "auto")
    if f == "auto":
        f = "vertical" if seconds <= 180 else "horizontal"
    return (1080, 1920) if f == "vertical" else (1920, 1080)


def compile_plan(cfg, script, words, shots, style, vid):
    rng = random.Random(stable_seed(vid, "compile"))
    lines = words["lines"]
    cast = looks(script, vid, channel_cast(cfg))
    cast_ids = [c["id"] for c in cast]
    endcard_s = 4.0
    voice_end = words["duration"]
    duration = round(voice_end + endcard_s, 3)  # the end card plays after the last line
    # beat boundaries: middle of the gap between lines
    bounds = [0.0]
    for i in range(1, len(lines)):
        bounds.append(round((lines[i - 1]["end"] + lines[i]["start"]) / 2, 3))
    bounds.append(duration)
    beats = []
    hist = []
    prev_place = None
    for i, ln in enumerate(lines):
        s = shots[i] if i < len(shots) and isinstance(shots[i], dict) else {}
        place = pick(s.get("place"), PLACES, prev_place or "living_room")
        time = "night" if place == "mind_space" else pick(s.get("time"), TIMES, "day")
        start, end = bounds[i], bounds[i + 1]
        speaker = ln["speaker"]
        actors = _actors(s.get("cast"), cast_ids, speaker, place, rng)
        focus = s.get("focus") if s.get("focus") in [a["id"] for a in actors] else (speaker if speaker in cast_ids and any(a["id"] == speaker for a in actors) else (actors[0]["id"] if actors else None))
        fx = [f for f in (pick(f, FX, "") for f in (s.get("fx") or [])) if f][:2]
        overlay = _overlay(s.get("overlay"), end - start)
        shot = pick(s.get("shot"), SHOTS, "medium")
        move = pick(s.get("move"), MOVES, "drift")
        if overlay["kind"] != "none":
            shot = "wide"
        if len(hist) >= 2 and hist[-1] == hist[-2] == (shot, move):
            move = rng.choice([m for m in MOVES if m != move])
        cut = pick(s.get("cut"), CUTS, "cut")
        if place == prev_place or i == 0:
            cut = "cut"
        elif cut == "cut" and rng.random() < 0.4:
            cut = "fade"
        speech = [[w["s"], w["e"] + 0.05] for w in ln["words"]] if speaker in cast_ids else []
        for a in actors:
            a["speech"] = _merge(speech) if a["talking"] else []
        beat = {
            "start": start,
            "end": end,
            "text": ln["text"],
            "place": place,
            "time": time,
            "cast": actors,
            "shot": shot,
            "move": move,
            "focus": focus,
            "overlay": overlay,
            "fx": fx,
            "mood": pick(s.get("mood"), MOODS, "calm"),
            "cut": cut,
        }
        props = _props(s.get("props"), place)
        if props:
            beat["props"] = props
        bub = " ".join(str(s.get("bubble") or "").split())
        if bub and speaker in cast_ids:  # a bubble belongs to the character speaking this line
            beat["bubble"] = bub if len(bub) <= 44 else bub[:44].rsplit(" ", 1)[0] + "…"
        # split long beats so the camera keeps telling the story
        if end - start > 8 and overlay["kind"] not in ("breath", "list"):
            mid = round(start + (end - start) * 0.5, 3)
            b2 = dict(beat, start=mid, cut="cut", overlay={"kind": "none"}, shot="close" if shot != "close" else "medium", move=rng.choice(["push_in", "drift", "pan_left", "pan_right"]))
            b2.pop("bubble", None)
            b2["cast"] = [dict(a) for a in actors]
            beats += [dict(beat, end=mid), b2]
            hist += [(shot, move), (b2["shot"], b2["move"])]
        else:
            beats.append(beat)
            hist.append((shot, move))
        prev_place = place
    fps = int(cfg.get("fps_3d", 24) if style == "3d" else cfg.get("fps", 30))
    w, h = frame_for(cfg, duration)
    ch = cfg["channel"]
    plan = {
        "id": vid,
        "style": style,
        "fps": fps,
        "width": w,
        "height": h,
        "duration": duration,
        "title": script.get("title", ""),
        "palette": "default",
        "cast": cast,
        "beats": beats,
        "words": words["words"],
        "captions": True,
        "brand": ch.get("brand", ""),
        "endcard": {"seconds": endcard_s, "question": script.get("question") or "How are you feeling today?", "follow": ch.get("follow_line", "Follow for more"), "help": ch["help_line"]},
        "labels": LABELS.get(language(cfg), LABELS["en"]),
    }
    tag = script.get("tag") or ch.get("tag")
    if tag:
        plan["tag"] = str(tag)[:40]
    log(f"plan: {style} {w}x{h}@{fps}, {duration:.1f} s, {len(beats)} beats, places {sorted({b['place'] for b in beats})}")
    return plan


def _merge(spans, gap=0.25):
    out = []
    for s, e in spans:
        if out and s - out[-1][1] < gap:
            out[-1][1] = e
        else:
            out.append([s, e])
    return out


def check(plan):
    """hard invariants (tests + produce.py run this): -> list of problems"""
    p = []
    b = plan["beats"]
    if not b or b[0]["start"] != 0:
        p.append("beats must start at 0")
    for x, y in zip(b, b[1:]):
        if abs(x["end"] - y["start"]) > 1e-6:
            p.append(f"gap/overlap at {x['end']}")
    if abs(b[-1]["end"] - plan["duration"]) > 1e-3:
        p.append("last beat must end at duration")
    if plan["duration"] > 295:
        p.append("video longer than 295 s")
    for i, beat in enumerate(b):
        if beat["overlay"]["kind"] != "none" and beat["shot"] != "wide":
            p.append(f"beat {i}: card without wide shot")
        if len(beat["cast"]) > 3:
            p.append(f"beat {i}: more than 3 actors")
        if len(beat.get("props", [])) > 4:
            p.append(f"beat {i}: more than 4 props")
    return p
