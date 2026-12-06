"""Idea -> script. Free model writes (8 pitches -> best new one -> script), a DIFFERENT model critiques, one rewrite if
the score is low, then the code safety gate and shape checks. Without models: the offline script bank."""

import json
import random

from . import common, safety
from .common import log
from .llm import LLMUnavailable

WPS = 2.45  # spoken words per second (edge voices at +0 %)


def niche_text(cfg):
    return (common.niche_dir(cfg) / "NICHE.md").read_text(encoding="utf-8")


def recent_topics(n=60):
    return [v.get("topic") or v.get("title", "") for v in common.load_history()["videos"][-n:]]


def pick_idea(cfg, sess, rng):
    recent = recent_topics()
    ideas = []
    if sess:
        try:
            r = sess.json("writer", "You are the head writer of a mental-health animation channel. JSON only.",
                          common.fill(common.prompt("ideas.md"), niche=niche_text(cfg), recent="\n".join(f"- {t}" for t in recent[-40:]) or "- (none yet)"))
            ideas = [i for i in r.get("ideas", []) if isinstance(i, dict) and i.get("title")]
        except LLMUnavailable as e:
            log(f"ideas: {e}", "WARN")
    bank = json.loads((common.niche_dir(cfg) / "topics.json").read_text())["topics"]
    ideas += [{"title": t, "topic": t, "format": rng.choice(["story", "explainer", "story", "guided"])} for t in rng.sample(bank, len(bank))]
    for idea in ideas:
        text = f"{idea.get('title')} {idea.get('topic', '')}"
        if all(common.similarity(text, r) < 0.45 for r in recent):
            return idea
    return ideas[0]


def shape_problems(script, lo, hi):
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
    if not lo * WPS * 0.8 <= words <= hi * WPS * 1.1:
        probs.append(f"{words} words: target {int(lo * WPS)}-{int(hi * WPS)}")
    return probs


def normalize(script):
    s = dict(script)
    cast = []
    for c in s.get("cast") or []:
        if isinstance(c, dict) and c.get("id"):
            cid = common.slugify(c["id"], 16).replace("-", "_")
            cast.append({"id": cid, "name": c.get("name") or cid.title(), "gender": "male" if str(c.get("gender", "")).lower().startswith("m") else "female", "role": c.get("role", "")})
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
    scripts = json.loads((common.niche_dir(cfg) / "offline_scripts.json").read_text())["scripts"]
    recent = set(recent_topics(len(scripts)))
    fresh = [s for s in scripts if s["topic"] not in recent] or scripts
    return normalize(rng.choice(fresh))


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
        words = int(seconds * WPS)
        n_lines = max(6, round(seconds / 6.5))
        ask = common.fill(
            common.prompt("script.md"),
            niche=niche,
            idea=json.dumps(idea, ensure_ascii=False),
            format=fmt,
            seconds=int(seconds),
            words=words,
            min_words=int(lo * WPS),
            max_words=int(hi * WPS),
            min_lines=max(5, int(n_lines * 0.75)),
            max_lines=int(n_lines * 1.3) + 1,
        )
        system = "You write warm, emotionally honest scripts for animated mental-health videos. JSON only."
        best, best_score, notes = None, -1.0, {}
        script = normalize(sess.json("writer", system, ask))
        for rnd in range(2):
            problems = safety.check_script(script) + shape_problems(script, lo, hi)
            review = {}
            try:
                review = sess.json("critic", "You are a strict, kind script editor. JSON only.",
                                   common.fill(common.prompt("critic.md"), niche=niche, seconds=int(seconds), words=words,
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
                script = normalize(sess.json("writer", system, ask + "\n\nYOUR FIRST DRAFT:\n" + json.dumps(script, ensure_ascii=False)
                                             + "\n\nRewrite it fixing ALL of these:\n" + fix))
        if best is None:
            raise LLMUnavailable("no safe script after the rewrite")
        return best, {"source": "freellm", "idea": idea, **notes, "models": sess.used}
    except LLMUnavailable as e:
        log(f"writer: {e} -> offline script bank", "WARN")
        return offline_script(cfg, rng), {"source": "offline", "error": str(e)}
