"""THE PIPELINE. Three stages so GitHub can render one video on many machines at once:

  prepare   idea -> script (writer + critic + safety) -> voice -> director -> compiler -> judge stills (one revision)
            -> sound mix -> out/<vid>/ (plan.json, master.wav, meta) + frame ranges for the render farm
  chunk     render one frame range of the plan (muted) -> out/<vid>/chunks/<first>.mp4   (one GitHub job per range)
  assemble  join chunks + master.wav -> final.mp4 -> QC -> metadata -> GitHub Release (= the posting queue) + history

  all       everything on this machine (local runs; long 3D videos take a while)

  python -m studio.produce all --test                       # sample video: offline script, no keys, nothing queued
  python -m studio.produce all --style anime --length short
"""

import argparse
import datetime as dt
import json
import os
import random
import sys

from . import common, compiler, director, judge, llm, metadata, qc, render, schedule, sound, voice, writer
from .common import OUT, log


def choose(cfg, style=None, length=None, seed=0):
    hist = common.load_history()["videos"]
    rot = cfg["styles"]["rotate"]
    made = [v for v in hist if v.get("status") in ("queued", "published", "posting")]
    style = style if style in compiler.STYLES else rot[len(made) % len(rot)]
    bands = cfg["lengths"]
    rng = random.Random(seed)
    band = next((b for b in bands if b["name"] == length), None) or rng.choices(bands, weights=[float(b.get("weight", 1)) for b in bands])[0]
    lo, hi = band["seconds"][:2]
    return style, band["name"], rng.uniform(lo, hi)


def gh_output(**kv):
    path = os.environ.get("GITHUB_OUTPUT")
    for k, v in kv.items():
        print(f"{k}={v}")
        if path:
            with open(path, "a") as f:
                f.write(f"{k}={v}\n")


def prepare(cfg, args):
    now = dt.datetime.now(dt.UTC)
    seed = common.stable_seed(now.isoformat())
    style, band, seconds = choose(cfg, args.style, args.length, seed)
    vid = f"{now:%Y%m%d-%H%M}-{style}"
    work = OUT / vid
    work.mkdir(parents=True, exist_ok=True)
    log(f"=== {vid}: style {style}, length band {band} (~{seconds:.0f} s){' TEST' if args.test else ''}")
    sess = None if args.test else llm.session_or_none(cfg, seed)
    nxt = None if (args.script or args.test) else next(iter(schedule.inbox_scripts(cfg, common.load_history())), None)
    if args.script:
        script, info = writer.fix_cast(cfg, writer.normalize(json.loads(open(args.script).read()))), {"source": "file"}
    elif nxt:  # a script written ahead (channels/<page>/inbox/): it brings its own shots
        log(f"script from the inbox: {nxt.name}")
        raw = json.loads(nxt.read_text())
        script, info = writer.fix_cast(cfg, writer.normalize(raw)), {"source": "inbox", "file": nxt.name}
        if raw.get("calendar"):  # "YYYY-MM-DD HH:MM": made for that content-calendar row, posted in that slot
            info["idea"] = {"calendar": raw["calendar"]}
    else:
        script, info = writer.write(cfg, sess, seconds, seed)
    from .safety import check_script

    probs = check_script(script)
    if probs:
        raise SystemExit(f"script failed the safety gate: {probs}")
    common.write_json(work / "script.json", script)
    words = voice.synth(cfg, script, work, engine=args.voice)
    shots, dinfo = director.plan(cfg, sess, script, style, seed)
    plan = compiler.compile_plan(cfg, script, words, shots, style, vid)
    bad = compiler.check(plan)
    if bad:
        raise SystemExit(f"plan failed checks: {bad}")
    plan_path = render.write_plan(plan, work / "plan.json")
    score, notes, sheet = (None, [], None) if args.no_judge else judge.judge(cfg, sess, plan, plan_path, work)
    if score is not None and score < float(cfg["freellm"].get("judge_min_score", 7)) and notes:
        log("judge: below the bar -> one director revision")
        shots2, _ = director.plan(cfg, sess, script, style, seed + 1, notes=notes)
        plan2 = compiler.compile_plan(cfg, script, words, shots2, style, vid)
        p2 = render.write_plan(plan2, work / "plan_v2.json")
        score2, _, sheet2 = judge.judge(cfg, sess, plan2, p2, work)
        if score2 is not None and score2 > score:
            log(f"judge: revision wins ({score2} > {score})")
            plan, score, sheet = plan2, score2, sheet2
            render.write_plan(plan, plan_path)
    floor = float(cfg["freellm"].get("judge_floor", 5))
    if score is not None and score < floor:  # a clearly broken video never reaches the queue (kids' quality rules)
        if info.get("source") == "inbox":
            log(f"judge: {score} < {floor} on a reviewed inbox script, shipping anyway", "WARN")
        else:
            raise SystemExit(f"judge score {score} < judge_floor {floor}: not made (notes: {str(notes)[:300]})")
    sound.mix(cfg, plan, work / "voice.wav", work / "master.wav", seed=seed % 1000)
    meta = {
        "id": vid,
        "style": style,
        "band": band,
        "seconds": plan["duration"],
        "title": script.get("title"),
        "topic": script.get("topic") or script.get("title"),
        "hook": script["lines"][0]["text"] if script.get("lines") else "",
        "cast": [c["id"] for c in script.get("cast", [])],
        "language": common.language(cfg),
        "voice": words["engine"],
        "writer": info,
        "director": dinfo,
        "judge_score": score,
        "test": bool(args.test),
        "metadata": metadata.build(cfg, script, plan),
    }
    common.write_json(work / "meta.json", meta)
    rr = render.ranges(cfg, plan)
    log(f"render farm: {len(rr)} chunk(s) {rr}")
    gh_output(vid=vid, ranges=json.dumps(rr), style=style)
    return vid, rr


def chunk(cfg, args):
    work = OUT / args.vid
    (work / "chunks").mkdir(exist_ok=True)
    first = args.range.split("-")[0]
    out = work / "chunks" / f"{int(first):06d}.mp4"
    render.chunk(cfg, work / "plan.json", args.range, out)
    return out


def release(vid, work, meta):
    tag = f"video-{vid}"
    notes = f"{meta['title']}\n\nstyle {meta['style']}, {meta['seconds']:.0f} s, voice {meta['voice']}, judge {meta.get('judge_score')}"
    files = [work / "final.mp4", work / "meta.json", work / "thumb.jpg", work / "script.json"]
    common.run(["gh", "release", "create", tag, *[f for f in files if f.exists()], "--title", meta["title"][:100] or vid, "--notes", notes, "--latest=false"])
    return tag


def assemble(cfg, args):
    work = OUT / args.vid
    plan = json.loads((work / "plan.json").read_text())
    meta = json.loads((work / "meta.json").read_text())
    chunks = sorted((work / "chunks").glob("*.mp4"))
    if not chunks:
        raise SystemExit("no rendered chunks found")
    final = render.join(chunks, work / "master.wav", work / "final.mp4", plan["fps"])
    common.run(["ffmpeg", "-v", "error", "-y", "-ss", "1.2", "-i", final, "-frames:v", "1", "-q:v", "3", work / "thumb.jpg"], check=False)
    probs = qc.check(final, plan)
    if probs:
        raise SystemExit(f"QC failed: {probs}")
    if args.test or not args.release:
        log(f"done (not queued): {final}")
        return final
    tag = release(args.vid, work, meta)
    script = json.loads((work / "script.json").read_text()) if (work / "script.json").exists() else {}
    queue(cfg, args.vid, tag, meta, script)
    log(f"queued {tag}")
    return final


def queue(cfg, vid, tag, meta, script=None, calendar=None, series=None, vote=None):
    """add a released video to data/history.json as queued (Post picks the oldest queued one per slot). The script's
    tag label and hashtags ride along so studio/analytics.py can compare series. series names a story told in parts
    (cliffhangers): such parts stay out of the weekly compilation (studio/compilation.py). vote (studio/vote.py)
    holds the video back (status "held") until it wins a comment vote."""
    script = script or {}
    h = common.load_history()
    h["videos"].append({
        "id": vid,
        "channel": cfg["channel"].get("niche", ""),
        "tag": tag,
        "status": "held" if vote else "queued",
        "created": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"),
        "title": meta["title"],
        "topic": meta["topic"],
        "hook": meta.get("hook", ""),
        "cast": meta.get("cast", []),
        "style": meta["style"],
        "seconds": round(meta["seconds"], 1),
        "voice": meta["voice"],
        "judge_score": meta.get("judge_score"),
        "writer": meta["writer"].get("source"),
        "script_file": meta["writer"].get("file"),
        "director": meta["director"].get("director"),
        "calendar": calendar or ((meta.get("writer") or {}).get("idea") or {}).get("calendar"),
        "label": script.get("tag", ""),
        "hashtags": list(script.get("hashtags") or [])[:4],
        **({"series": series} if series else {}),
        **({"vote": vote} if vote else {}),
    })
    common.save_history(h)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["prepare", "chunk", "assemble", "all"])
    ap.add_argument("--test", action="store_true", help="no models, nothing queued")
    ap.add_argument("--release", action="store_true", help="queue the video as a GitHub Release")
    ap.add_argument("--style", default=None)
    ap.add_argument("--length", default=None)
    ap.add_argument("--script", default=None, help="your own script JSON (same shape as channels/*/offline_scripts.json)")
    ap.add_argument("--voice", default="auto", choices=["auto", "elevenlabs", "gemini", "parler", "edge", "kokoro", "fake"])
    ap.add_argument("--channel", default=None, help="channels/<name>/channel.yaml on top of config.yaml (or set CHANNEL)")
    ap.add_argument("--no-judge", action="store_true")
    ap.add_argument("--vid")
    ap.add_argument("--range")
    args = ap.parse_args(argv)
    cfg = common.load_config(args.channel)
    if cfg.get("paused") and not args.test:
        log("paused: true in config.yaml -> nothing made")
        return
    if args.stage == "prepare":
        prepare(cfg, args)
    elif args.stage == "chunk":
        chunk(cfg, args)
    elif args.stage == "assemble":
        assemble(cfg, args)
    else:
        vid, rr = prepare(cfg, args)
        args.vid = vid
        args.range = f"0-{render.frames(json.loads((OUT / vid / 'plan.json').read_text())) - 1}"
        chunk(cfg, args)
        assemble(cfg, args)


if __name__ == "__main__":
    main(sys.argv[1:])
