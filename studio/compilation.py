"""COMPILE: once a week, join published Shorts into one 8-15 min long-form video (16:9, chapters) and schedule it on
YouTube and Facebook for the channel.yaml `compilation` slot. Long-form earns watch hours toward YouTube's 4,000-hour
gate (Shorts views never count there) and pays more per view; kids' compilations get watched on TVs and on repeat.
Instagram is skipped by length. Each Short goes into one compilation only (history "parts").

  python -m studio.compilation            # build + release + schedule (the weekly workflow)
  python -m studio.compilation --dry-run  # only say which videos would go in
  python -m studio.compilation --local DIR  # build from DIR/<id>.mp4 files into DIR/out (no release, no posting)
"""

import datetime as dt
import json
import pathlib
import sys
import tempfile

from . import common, publish, schedule
from .common import log

W, H, FPS = 1920, 1080, 30


def settings(cfg):
    c = cfg.get("compilation") or {}
    return {"min_parts": int(c.get("min_parts", 8)), "max_parts": int(c.get("max_parts", 12)),
            "weekday": int(c.get("weekday", 6)), "time": c.get("time", "11:30"), "series": c.get("series") or {},
            "mix": c.get("mix") or {}}


def candidates(hist):
    """published Shorts with a YouTube upload that are in no compilation yet, oldest first. Parts of a serial story
    (history "series", tools/queue_videos.py --series) stay out: a cliffhanger in a mix of stories has no ending."""
    used = {p for v in hist["videos"] if v.get("kind") == "compilation" for p in v.get("parts", [])}
    out = []
    for v in hist["videos"]:
        if v.get("kind") == "compilation" or v["id"] in used or v.get("status") != "published" or v.get("series"):
            continue
        if ((v.get("posted") or {}).get("youtube") or {}).get("id"):
            out.append(v)
    return out


def choose(cfg, hist):
    """-> (group dict, parts) or (None, []): the biggest series with min_parts videos, else a mix of everything"""
    s = settings(cfg)
    cands = candidates(hist)
    by = {}
    for v in cands:
        by.setdefault(v.get("label") or "", []).append(v)
    for label, vs in sorted(by.items(), key=lambda kv: -len(kv[1])):
        if label in s["series"] and len(vs) >= s["min_parts"]:
            return {"label": label, **s["series"][label]}, vs[: s["max_parts"]]
    if len(cands) >= s["min_parts"]:
        return {"label": "", **s["mix"]}, cands[: s["max_parts"]]
    return None, []


def next_slot(cfg, now):
    """the next compilation day/time at least a few hours away -> (key, aware datetime)"""
    s, z = settings(cfg), schedule.tz(cfg)
    local = now.astimezone(z)
    hh, mm = map(int, s["time"].split(":"))
    for d in range(0, 9):
        day = local.date() + dt.timedelta(days=d)
        t = dt.datetime(day.year, day.month, day.day, hh, mm, tzinfo=z)
        if day.weekday() == s["weekday"] and t - now >= dt.timedelta(hours=3):
            return schedule.slot_key(t), t
    raise RuntimeError("no compilation slot found")


def fmt_ts(sec):
    sec = int(sec)
    return f"{sec // 3600}:{sec % 3600 // 60:02d}:{sec % 60:02d}" if sec >= 3600 else f"{sec // 60}:{sec % 60:02d}"


def duration(path):
    r = common.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path], capture=True)
    return float(r.stdout.strip())


def widen(src, dst):
    """vertical Short -> 1920x1080: the video centred over a blurred, darkened copy of itself"""
    vf = (f"[0:v]scale=480:270:force_original_aspect_ratio=increase,crop=480:270,boxblur=12:2,scale={W}:{H},"
          f"eq=brightness=-0.12[bg];[0:v]scale=-2:{H}[fg];[bg][fg]overlay=(W-w)/2:0,fps={FPS},format=yuv420p[v]")
    common.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", vf, "-map", "[v]", "-map", "0:a",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-c:a", "aac", "-ar", "48000", "-ac", "2",
                "-b:a", "160k", dst])


def build_video(files, work):
    """files: [(title, path)] -> (final.mp4, thumb.jpg, chapters [(start s, title)], total s)"""
    parts, chapters, t = [], [], 0.0
    for i, (title, f) in enumerate(files):
        out = work / f"part{i:02d}.mp4"
        widen(f, out)
        parts.append(out)
        chapters.append((t, title))
        t += duration(out)
    lst = work / "parts.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in parts))
    final = work / "final.mp4"
    common.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", "-movflags", "+faststart", final])
    thumb = work / "thumb.jpg"
    common.run(["ffmpeg", "-v", "error", "-y", "-ss", "1.5", "-i", parts[0], "-frames:v", "1", "-q:v", "2", thumb])
    return final, thumb, chapters, duration(final)


def metadata(cfg, group, parts, chapters, seconds):
    cc = cfg.get("captions") or {}
    n = len(parts)
    title = group.get("title", "{n} नई हिंदी कहानियाँ").format(n=n)
    kw = group.get("keyword", cc.get("keyword_default", "Hindi Kahani"))
    yt_title = " | ".join(p for p in [title, kw, "Hindi Moral Stories for Kids"] if p)[:100]
    chap = "\n".join(f"{fmt_ts(s)} {' '.join(str(t).split())}" for s, t in chapters)
    tags = ["hindi kahani", "moral stories in hindi", "bacchon ki kahani", "hindi kahaniyan", "kids stories hindi",
            kw.lower(), "kahani", "stories for kids"]
    intro = group.get("intro", "एक साथ {n} कहानियाँ: बच्चों के साथ बैठकर देखिए ✨").format(n=n)
    yt_desc = "\n\n".join(p for p in [intro, "कहानियाँ:\n" + chap, cc.get("youtube_end", ""), cc.get("youtube_about", ""),
                                       " ".join(cfg["channel"].get("hashtags") or [])] if p)
    fb_desc = "\n\n".join(p for p in [f"{cc.get('facebook_lead', '')} {intro}".strip(), chap, cc.get("send_line", ""),
                                       " ".join(cfg["channel"].get("hashtags") or [])] if p)
    return {"short": False,
            "youtube": {"title": yt_title, "description": yt_desc[:4900], "tags": list(dict.fromkeys(tags))},
            "facebook": {"title": title[:250], "description": fb_desc},
            "instagram": {"caption": title}}


def main(argv):
    cfg = common.load_config()
    if not cfg.get("compilation"):
        log("no compilation section in the channel config: nothing to do")
        return
    hist = common.load_history()
    group, parts = choose(cfg, hist)
    if "--local" in argv:  # test build from local files: DIR/<id>.mp4, or every mp4 in DIR in name order
        d = pathlib.Path(argv[argv.index("--local") + 1])
        files = [(f.stem, f) for f in sorted(d.glob("*.mp4"))][: settings(cfg)["max_parts"]]
        work = d / "out"
        work.mkdir(exist_ok=True)
        final, thumb, chapters, secs = build_video(files, work)
        meta = metadata(cfg, settings(cfg)["mix"], files, chapters, secs)
        (work / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
        log(f"local build: {final} ({secs / 60:.1f} min)")
        return
    if not parts:
        log(f"compilation: only {len(candidates(hist))} unused published Shorts (need {settings(cfg)['min_parts']}): next week")
        return
    now = dt.datetime.now(dt.UTC)
    key, at = next_slot(cfg, now)
    if any(v.get("kind") == "compilation" and v.get("slot") == key for v in hist["videos"]):
        log(f"compilation for {key} already made")
        return
    log(f"compilation for {key}: {group.get('label') or 'mix'}, {len(parts)} Shorts: {[v['id'] for v in parts]}")
    if "--dry-run" in argv:
        return
    vid = f"comp-{at:%Y%m%d}"
    with tempfile.TemporaryDirectory() as d:
        work = pathlib.Path(d)
        files = []
        for v in parts:
            sub = work / v["id"]
            sub.mkdir()
            common.run(["gh", "release", "download", v["tag"], "-p", "final.mp4", "-D", sub, "--clobber"])
            files.append((v["title"], sub / "final.mp4"))
        final, thumb, chapters, secs = build_video(files, work)
        meta = {"id": vid, "style": "compilation", "seconds": secs, "title": group.get("title", "").format(n=len(parts)),
                "metadata": metadata(cfg, group, parts, chapters, secs)}
        (work / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
        tag = f"video-{vid}"
        common.run(["gh", "release", "create", tag, final, work / "meta.json", thumb, "--title", meta["title"][:100] or vid,
                    "--notes", f"Compilation, {secs / 60:.1f} min: " + ", ".join(v["id"] for v in parts), "--latest=false"])
    v = {"id": vid, "kind": "compilation", "channel": cfg["channel"].get("niche", ""), "tag": tag, "status": "scheduled",
         "slot": key, "created": now.isoformat(timespec="seconds"), "title": meta["title"], "label": "संकलन",
         "seconds": round(secs, 1), "parts": [p["id"] for p in parts]}
    hist["videos"].append(v)
    common.save_history(hist)
    publish.post_video(cfg, hist, v, publish_at=at)  # YouTube + Facebook scheduled; Instagram is skipped by length later
    common.save_history(hist)
    log(f"compilation {vid} scheduled for {key} ({secs / 60:.1f} min)")


if __name__ == "__main__":
    main(sys.argv[1:])
