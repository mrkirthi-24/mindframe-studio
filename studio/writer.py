"""Idea -> script. Free model writes (8 pitches -> best new one -> script), a DIFFERENT model critiques, one rewrite if
the score is low, then the code safety gate and shape checks. Without models: the offline script bank."""

import json
import random

from . import agenda, common, safety
from .common import log
from .llm import LLMUnavailable

WPS = {"en": 2.45, "hi": 2.0}  # words per second of finished voice, line gaps included (hi measured on the launch videos)


def wps(cfg):
    return WPS.get(common.language(cfg), WPS["en"])


def niche_text(cfg):
    return (common.niche_dir(cfg) / "NICHE.md").read_text(encoding="utf-8")


def recent_topics(n=60):
    return [v.get("topic") or v.get("title", "") for v in common.load_history()["videos"][-n:]]


def recent_hooks(n=60):
    """first lines of the videos already made: the writer must never reuse a hook"""
    return [v["hook"] for v in common.load_history()["videos"][-n:] if v.get("hook")]


LANG_TEXT = {
    "hi": "natural spoken Hindi the way young Indians talk, all in Devanagari, everyday English words spelled in Devanagari (ऑफ़िस, जॉब); flowing connected sentences like telling a friend a story, never choppy fragments (see Language rules above)",
    "en": "simple, warm spoken English",
}


def language_text(cfg):
    return LANG_TEXT.get(common.language(cfg), LANG_TEXT["en"])


def cast_text(cfg):
    """the recurring cast as the writer sees it: id, name, age, role, who they are, where their arc is going"""
    data = common.read_json(common.niche_dir(cfg) / "cast.json", {})
    rows = [data.get("world", "")] if data.get("world") else []
    for c in data.get("cast", []):
        rows.append(f"- {c['id']} ({c.get('name')}, {c.get('gender')}, {c.get('age', '?')}): {c.get('role', '')}. {c.get('bio', '')} Arc: {c.get('arc', '')}")
    return "\n".join(rows) or "(no recurring cast yet: invent 1-3 characters)"


def fix_cast(cfg, script):
    """a recurring character keeps the name and gender from cast.json, whatever the script said"""
    fixed = common.channel_cast(cfg)
    for c in script.get("cast", []):
        if c["id"] in fixed:
            c["name"] = fixed[c["id"]].get("name", c["name"])
            c["gender"] = "male" if str(fixed[c["id"]].get("gender", c["gender"])).startswith("m") else "female"
    return script


def system_text(cfg, key):
    """channel.yaml writer.<key> overrides the default system message (the kids page has its own)"""
    return (cfg.get("writer") or {}).get(key) or SYSTEM[key]


SYSTEM = {
    "ideas": "You are the head writer of a mental-health animation channel. JSON only.",
    "script": "You write warm, emotionally honest short films for an animated mental-health channel: every script has a specific hook, a turn and an ending that pays off the hook. JSON only.",
    "critic": "You are a strict, kind script editor. JSON only.",
}


def pick_idea(cfg, sess, rng):
    """an idea for the next video. With a posting calendar (channel.yaml `calendar:`) it is the earliest planned row
    nobody has made yet (a SEQUEL row copies the best recent video's shape); the idea carries the row's key so Post
    sends it in that slot."""
    recent = recent_topics()
    row, plan = agenda.plan_brief(cfg, common.load_history())
    ideas = []
    if sess:
        try:
            hooks = recent_hooks()
            r = sess.json("writer", system_text(cfg, "ideas"),
                          common.fill(common.prompt("ideas.md", cfg), niche=niche_text(cfg), cast=cast_text(cfg),
                                      recent="\n".join(f"- {t}" for t in recent[-40:]) or "- (none yet)",
                                      hooks="\n".join(f"- {h}" for h in hooks[-40:]) or "- (none yet)",
                                      learnings=agenda.learnings_text(), plan=plan))
            ideas = [i for i in r.get("ideas", []) if isinstance(i, dict) and i.get("title")]
        except LLMUnavailable as e:
            log(f"ideas: {e}", "WARN")
    if row and not row["sequel"]:
        t = agenda.title_of(row["video"])
        ideas.append({"title": t, "topic": t, "format": "story", "series": row["series"]})
    bank = json.loads((common.niche_dir(cfg) / "topics.json").read_text())["topics"]
    formats = cfg.get("formats") or ["story", "explainer", "story", "guided"]
    ideas += [{"title": t, "topic": t, "format": rng.choice(formats)} for t in rng.sample(bank, len(bank))]
    pick = ideas[0]
    for idea in ideas:
        text = f"{idea.get('title')} {idea.get('topic', '')}"
        if all(common.similarity(text, r) < 0.45 for r in recent):
            pick = idea
            break
    if row:
        pick = {**pick, "calendar": row["key"], "series": pick.get("series") or row["series"]}
    return pick


def shape_problems(script, lo, hi, rate=WPS["en"]):
    probs = []
    lines = script.get("lines") or []
    if not lines:
        return ["no lines"]
    cast_ids = {c.get("id") for c in script.get("cast", []) if isinstance(c, dict)}
    if not cast_ids:
        probs.append("no cast")
    for i, ln in enumerate(lines):
        if not isinstance(ln, dict) or not str(ln.get("text", "")).strip():
            probs.append(f"line {i} empty")
        elif ln.get("speaker") not in cast_ids | {"narrator"}:
            probs.append(f"line {i}: speaker {ln.get('speaker')!r} not in cast")
    words = sum(len(str(ln.get("text", "")).split()) for ln in lines if isinstance(ln, dict))
    if not lo * rate * 0.8 <= words <= hi * rate * 1.1:
        probs.append(f"{words} words: target {int(lo * rate)}-{int(hi * rate)}")
    return probs


def normalize(script):
    s = dict(script)
    cast = []
    for c in s.get("cast") or []:
        if isinstance(c, dict) and c.get("id"):
            cid = common.slugify(c["id"], 16).replace("-", "_")
            one = {"id": cid, "name": c.get("name") or cid.title(), "gender": "male" if str(c.get("gender", "")).lower().startswith("m") else "female", "role": c.get("role", "")}
            for k in ("look", "voice"):  # a hand-made script may pin a character's look or voice
                if isinstance(c.get(k), dict):
                    one[k] = c[k]
            cast.append(one)
    ids = {c["id"] for c in cast}
    lines = []
    for ln in s.get("lines") or []:
        if not isinstance(ln, dict) or not str(ln.get("text", "")).strip():
            continue
        sp = common.slugify(str(ln.get("speaker", "narrator")), 16).replace("-", "_")
        lines.append({"speaker": sp if sp in ids else "narrator", "text": " ".join(str(ln["text"]).split())})
    s["cast"] = cast[:3]
    s["lines"] = lines
    s["hashtags"] = [h if h.startswith("#") else "#" + h for h in (s.get("hashtags") or []) if isinstance(h, str)][:5]
    return s


def offline_script(cfg, rng):
    allx = json.loads((common.niche_dir(cfg) / "offline_scripts.json").read_text())["scripts"]
    scripts = [s for s in allx if s.get("language", "en") == common.language(cfg)] or allx
    recent = set(recent_topics(len(scripts)))
    fresh = [s for s in scripts if s["topic"] not in recent] or scripts
    return fix_cast(cfg, normalize(rng.choice(fresh)))


def write(cfg, sess, seconds, seed):
    """-> script dict (normalized, safe). seconds = target speech length."""
    rng = random.Random(seed)
    lo, hi = seconds * 0.9, seconds * 1.1
    if sess is None:
        return offline_script(cfg, rng), {"source": "offline"}
    niche = niche_text(cfg)
    try:
        idea = pick_idea(cfg, sess, rng)
        fmt = idea.get("format") if idea.get("format") in ("story", "explainer", "myth", "guided") else "story"
        rate = wps(cfg)
        words = int(seconds * rate)
        n_lines = max(6, round(seconds / 6.5))
        ask = common.fill(
            common.prompt("script.md", cfg),
            niche=niche,
            learnings=agenda.learnings_text(),
            cast=cast_text(cfg),
            language=language_text(cfg),
            idea=json.dumps(idea, ensure_ascii=False),
            format=fmt,
            seconds=int(seconds),
            words=words,
            min_words=int(lo * rate),
            max_words=int(hi * rate),
            min_lines=max(5, int(n_lines * 0.75)),
            max_lines=int(n_lines * 1.3) + 1,
        )
        system = system_text(cfg, "script")
        best, best_score, notes = None, -1.0, {}
        script = fix_cast(cfg, normalize(sess.json("writer", system, ask)))
        for rnd in range(2):
            problems = safety.check_script(script) + shape_problems(script, lo, hi, rate)
            review = {}
            try:
                review = sess.json("critic", system_text(cfg, "critic"),
                                   common.fill(common.prompt("critic.md", cfg), niche=niche, seconds=int(seconds), words=words, language=language_text(cfg),
                                               script=json.dumps(script, ensure_ascii=False, indent=1)), max_tokens=2000)
            except LLMUnavailable as e:
                log(f"critic: {e}", "WARN")
            score = float(review.get("score", 7) or 0)
            if review.get("safety_ok") is False:
                problems.append("critic: safety rule broken")
            safe = not safety.check_script(script)
            log(f"script round {rnd}: score {score}, problems {problems[:4]}")
            if safe and not [p for p in problems if "words" not in p] and score > best_score:
                best, best_score, notes = script, score, {"critic_score": score, "critic": review}
            if not problems and score >= float(cfg["freellm"].get("critic_min_score", 7.5)):
                break
            if rnd == 0:
                fix = "\n".join(f"- {p}" for p in problems + list(review.get("problems", [])) + list(review.get("fixes", [])))
                script = fix_cast(cfg, normalize(sess.json("writer", system, ask + "\n\nYOUR FIRST DRAFT:\n" + json.dumps(script, ensure_ascii=False)
                                             + "\n\nRewrite it fixing ALL of these:\n" + fix)))
        if best is None:
            raise LLMUnavailable("no safe script after the rewrite")
        return best, {"source": "freellm", "idea": idea, **notes, "models": sess.used}
    except LLMUnavailable as e:
        log(f"writer: {e} -> offline script bank", "WARN")
        return offline_script(cfg, rng), {"source": "offline", "error": str(e)}
