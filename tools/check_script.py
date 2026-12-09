"""Check hand-written scripts the way Make will, with no voice, ffmpeg or render engine: shape, safety gate, the
shot plan through the compiler's rules, and an estimated length. Needs only pyyaml (pip install pyyaml).

  CHANNEL=kids_stories python tools/check_script.py channels/kids_stories/inbox/20261212-1630-x.json [...]

Prints OK or the problems per file; exits 1 if any file fails."""

import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from studio import common, compiler, director, safety, writer  # noqa: E402

WPS = 2.3  # spoken Hindi words per second (Gemini Puck at the channel's pace)
SECONDS = (38, 60)  # estimated speech length (runs ~2 s long) that keeps the video under a minute


def fake_words(script):
    t, lines, allw = 0.35, [], []
    for i, ln in enumerate(script["lines"]):
        ws = []
        for w in ln["text"].split():
            ws.append({"w": w, "s": round(t, 3), "e": round(t + 0.3, 3)})
            t += 1 / WPS
        lines.append({"i": i, "speaker": ln["speaker"], "text": ln["text"], "start": ws[0]["s"], "end": ws[-1]["e"], "words": ws})
        allw += ws
        t += 0.3
    return {"engine": "estimate", "duration": round(t + 0.2, 3), "lines": lines, "words": allw}


def known(v, allowed):
    """the compiler's own rule (compiler.pick): exact name, or a synonym of one"""
    v = str(v or "").strip().lower().replace(" ", "_").replace("-", "_")
    return v in allowed or compiler.SYN.get(v, v) in allowed


def vocab(shots):
    """names the compiler does not know are silently replaced with a default: catch them here"""
    out = []
    lists = {"place": compiler.PLACES, "time": compiler.TIMES, "shot": compiler.SHOTS, "move": compiler.MOVES,
             "cut": compiler.CUTS, "mood": compiler.MOODS}
    for i, sh in enumerate(shots):
        for k, allowed in lists.items():
            if sh.get(k) and not known(sh[k], allowed):
                out.append(f"shot {i}: unknown {k} {sh[k]!r}")
        for f in sh.get("fx") or []:
            if not known(f, compiler.FX):
                out.append(f"shot {i}: unknown fx {f!r}")
        for pr in sh.get("props") or []:
            name = pr.get("id") or pr.get("kind") if isinstance(pr, dict) else pr
            if not known(name, compiler.PROPS):
                out.append(f"shot {i}: unknown prop {name!r}")
        ov = sh.get("overlay")
        if isinstance(ov, dict) and ov.get("kind") and not known(ov["kind"], compiler.OVERLAYS):
            out.append(f"shot {i}: unknown overlay {ov['kind']!r}")
        for c in sh.get("cast") or []:
            for k, allowed in (("pose", compiler.POSES), ("expression", compiler.EXPRS), ("hold", compiler.HOLDS)):
                if c.get(k) and not known(c[k], allowed):
                    out.append(f"shot {i}: {c.get('id')} unknown {k} {c[k]!r}")
    return out


def check(cfg, path):
    raw = json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    probs = [f"missing {k}" for k in ("title", "lines", "shots", "question", "hashtags") if not raw.get(k)]
    script = writer.fix_cast(cfg, writer.normalize(raw))
    probs += [f"safety: {p}" for p in safety.check_script(script)]
    probs += vocab(raw.get("shots") or [])
    if len(raw.get("shots") or []) != len(script["lines"]):
        probs.append(f"{len(raw.get('shots') or [])} shots for {len(script['lines'])} lines (need one per line)")
    if any(not ln["text"].strip() for ln in script["lines"]):
        probs.append("empty line")
    hook = script["lines"][0]["text"].split() if script["lines"] else []
    notes = [f"hook is {len(hook)} words (aim for <= 14)"] if len(hook) > 14 else []
    words = fake_words(script)
    secs = words["duration"]
    if not SECONDS[0] <= secs <= SECONDS[1]:
        probs.append(f"about {secs:.0f} s of speech (want {SECONDS[0]}-{SECONDS[1]})")
    shots, _ = director.plan(cfg, None, script, "kahani", 1)
    plan = compiler.compile_plan(cfg, script, words, shots, "kahani", "check")
    probs += [f"plan: {p}" for p in compiler.check(plan)]
    return probs, notes, secs


def main(paths):
    cfg = common.load_config()
    bad = 0
    for p in paths:
        try:
            probs, notes, secs = check(cfg, p)
        except Exception as e:  # a script that crashes the compiler would crash Make too
            probs, notes, secs = [f"crashed: {type(e).__name__}: {e}"], [], 0
        if probs:
            bad += 1
            print(f"FAIL {p}")
            for x in probs:
                print(f"  - {x}")
        else:
            print(f"OK   {p} (~{secs:.0f} s)" + "".join(f"  note: {n}" for n in notes))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main(sys.argv[1:])
