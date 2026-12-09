"""POST: takes the due slot's video (oldest queued GitHub Release), uploads it to every enabled platform whose secrets
exist, and records each result. A platform that already succeeded for a video is never retried (no double posts);
a failed one is retried on the next Post run, up to 3 times. YouTube keeps a rolling 24 h cap.

  python -m studio.publish            # post only when a slot is due (the timer)
  python -m studio.publish --now      # post the oldest queued video right now (the button)
"""

import datetime as dt
import json
import os
import pathlib
import sys
import tempfile

from . import common, platforms, schedule
from .common import log

MAX_TRIES = 3


def yt_uploads_last_day(hist, now):
    n = 0
    for v in hist["videos"]:
        r = (v.get("posted") or {}).get("youtube") or {}
        if r.get("id") and r.get("at") and now - dt.datetime.fromisoformat(r["at"]) < dt.timedelta(hours=24):
            n += 1
    return n


def pending(v, cfg):
    """platforms still to do for this video"""
    out = []
    for name, ready in platforms.READY.items():
        pc = cfg["platforms"].get(name) or {}
        if not pc.get("enabled", True) or not ready():
            continue
        r = (v.get("posted") or {}).get(name) or {}
        if r.get("id") or r.get("skipped") or int(r.get("tries", 0)) >= MAX_TRIES:
            continue
        out.append(name)
    return out


def download(tag, d):
    common.run(["gh", "release", "download", tag, "-p", "final.mp4", "-p", "meta.json", "-p", "thumb.jpg", "-D", d, "--clobber"])
    return pathlib.Path(d) / "final.mp4", json.loads((pathlib.Path(d) / "meta.json").read_text())


def post_video(cfg, hist, v):
    now = dt.datetime.now(dt.UTC)
    todo = pending(v, cfg)
    if not todo:
        log(f"{v['id']}: nothing to post (no platform ready — check secrets) ")
        return
    with tempfile.TemporaryDirectory() as d:
        video, meta = download(v["tag"], d)
        repo = os.environ.get("GITHUB_REPOSITORY")  # public repo: Instagram can fetch the release file itself
        if repo:
            meta["public_url"] = f"https://github.com/{repo}/releases/download/{v['tag']}/final.mp4"
        posted = v.setdefault("posted", {})
        for name in todo:
            r = posted.setdefault(name, {})
            if name == "instagram" and meta["seconds"] > float(cfg["platforms"]["instagram"].get("max_seconds", 180)):
                r["skipped"] = f"longer than {cfg['platforms']['instagram'].get('max_seconds', 180)} s"
                continue
            if name == "youtube":
                state = common.read_json(common.DATA / "yt_state.json", {})
                if state.get("pause_until") and now < dt.datetime.fromisoformat(state["pause_until"]):
                    log(f"YouTube paused until {state['pause_until']} (limit hit)", "WARN")
                    continue
                if yt_uploads_last_day(hist, now) >= int(cfg["platforms"]["youtube"].get("max_uploads_per_day", 6)):
                    log("YouTube: rolling 24 h cap reached, later", "WARN")
                    continue
            r["tries"] = int(r.get("tries", 0)) + 1
            try:
                res = platforms.UPLOAD[name](video, meta, cfg)
                r.update(res, at=dt.datetime.now(dt.UTC).isoformat(timespec="seconds"))
                r.pop("error", None)
                log(f"{name}: posted {res.get('url')}")
            except platforms.QuotaError as e:
                r["tries"] -= 1  # a limit is not the video's fault
                r["error"] = str(e)
                log(str(e), "WARN")
                if name == "youtube":
                    common.write_json(common.DATA / "yt_state.json", {"pause_until": (now + dt.timedelta(hours=24)).isoformat(timespec="seconds"), "reason": str(e)})
            except Exception as e:  # one platform failing never blocks the others
                r["error"] = str(e)[:500]
                log(f"{name}: {e}", "ERROR")
            common.save_history(hist)  # after every platform: a crash later never causes a double post
    if not pending(v, cfg):
        v["status"] = "published"


def pick(queued, slot):
    """the video planned for this slot (history "calendar" = slot key), else the oldest queued video that is not
    planned for a later slot (a date-tied video such as a birthday story waits for its day)"""
    for v in queued:
        if v.get("calendar") == slot:
            return v
    for v in queued:
        if not v.get("calendar") or slot.startswith("manual") or v["calendar"] <= slot:
            return v
    return None


def main(argv):
    cfg = common.load_config()
    if cfg.get("paused"):
        log("paused: true -> nothing posted")
        return
    hist = common.load_history()
    log(f"platform secrets present: {platforms.summary()}")
    if not any((cfg["platforms"].get(n) or {}).get("enabled", True) and ready() for n, ready in platforms.READY.items()):
        log("no platform has its secrets yet: the queue is kept as it is (see SETUP.md)", "WARN")
        return
    # retries first: videos already tied to a slot that still have platforms to do
    for v in hist["videos"]:
        if v.get("status") == "posting" and pending(v, cfg):
            post_video(cfg, hist, v)
    queued = [v for v in hist["videos"] if v.get("status") == "queued"]
    if not queued:
        log("no queued video")
        common.save_history(hist)
        return
    if "--now" in argv:
        slot = "manual " + dt.datetime.now(dt.UTC).strftime("%Y-%m-%d %H:%M")
    else:
        s = schedule.due_slot(cfg, hist)
        if not s:
            log("no slot due")
            common.save_history(hist)
            return
        slot = schedule.slot_key(s)
    v = pick(queued, slot)
    if v is None:
        log(f"slot {slot}: every queued video is planned for a later slot")
        common.save_history(hist)
        return
    v["status"] = "posting"
    v["slot"] = slot
    common.save_history(hist)
    log(f"posting {v['id']} ({v['title']}) for slot {slot}")
    post_video(cfg, hist, v)
    common.save_history(hist)


if __name__ == "__main__":
    main(sys.argv[1:])
