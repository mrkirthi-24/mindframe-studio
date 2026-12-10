"""POST: takes the due slot's video (oldest queued GitHub Release), uploads it to every enabled platform whose secrets
exist, and records each result. A platform that already succeeded for a video is never retried (no double posts);
a failed one is retried on the next Post run, up to 3 times. YouTube keeps a daily upload cap, counted the way Google
counts the API quota: per Pacific-time day (it resets at midnight PT = 13:30 IST, 12:30 IST in summer).

Scheduling ahead (schedule.ahead_days > 0): every free slot in that window gets its video now, which goes to the
platforms that can hold a post until a set time (YouTube publishAt, Facebook scheduled reel: platforms.SCHEDULES).
The video is then "scheduled"; when its slot comes, Post sends the rest (Instagram has no API scheduling).

Comment votes (studio/vote.py): when a vote's counting time has come, its winning video is queued for its slot first.

  python -m studio.publish            # post only when a slot is due (the timer)
  python -m studio.publish --now      # post the oldest queued video right now (the button)
"""

import datetime as dt
import json
import os
import pathlib
import sys
import tempfile
from zoneinfo import ZoneInfo

from . import common, platforms, schedule, vote
from .common import log

MAX_TRIES = 3


PT = ZoneInfo("America/Los_Angeles")  # the YouTube Data API quota resets at midnight Pacific time


def quota_day_start(now):
    return now.astimezone(PT).replace(hour=0, minute=0, second=0, microsecond=0)


def yt_uploads_today(hist, now):
    """YouTube uploads in the current quota day (Pacific time)"""
    start, n = quota_day_start(now), 0
    for v in hist["videos"]:
        r = (v.get("posted") or {}).get("youtube") or {}
        up = r.get("uploaded") or r.get("at")  # "at" of a scheduled upload is its future publish time
        if r.get("id") and up and start <= dt.datetime.fromisoformat(up) <= now:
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


def post_video(cfg, hist, v, publish_at=None):
    """publish_at (aware datetime): schedule on the platforms that can, for that time; the others wait for the slot"""
    now = dt.datetime.now(dt.UTC)
    todo = pending(v, cfg)
    if publish_at:
        posted = v.get("posted") or {}
        todo = [n for n in todo if n in platforms.SCHEDULES and not (posted.get(n) or {}).get("schedule_failed")]
        if not todo:
            return
    elif not todo:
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
                if yt_uploads_today(hist, now) >= int(cfg["platforms"]["youtube"].get("max_uploads_per_day", 6)):
                    log("YouTube: today's upload cap reached (resets at midnight Pacific time), later", "WARN")
                    continue
            r["tries"] = int(r.get("tries", 0)) + 1
            try:
                if publish_at:
                    res = platforms.UPLOAD[name](video, meta, cfg, publish_at=publish_at)
                    up = dt.datetime.now(dt.UTC).isoformat(timespec="seconds")
                    r.update(res, at=publish_at.astimezone(dt.UTC).isoformat(timespec="seconds"), uploaded=up, scheduled=True)
                    log(f"{name}: scheduled for {v['slot']} {res.get('url')}")
                else:
                    res = platforms.UPLOAD[name](video, meta, cfg)
                    r.update(res, at=dt.datetime.now(dt.UTC).isoformat(timespec="seconds"))
                    log(f"{name}: posted {res.get('url')}")
                r.pop("error", None)
            except platforms.QuotaError as e:
                r["tries"] -= 1  # a limit is not the video's fault
                r["error"] = str(e)
                log(str(e), "WARN")
                if name == "youtube":
                    common.write_json(common.DATA / "yt_state.json", {"pause_until": (quota_day_start(now) + dt.timedelta(days=1, minutes=5)).astimezone(dt.UTC).isoformat(timespec="seconds"), "reason": str(e)})
            except Exception as e:  # one platform failing never blocks the others
                if publish_at:  # could not schedule: this platform posts the normal way when the slot comes
                    r["tries"] -= 1
                    r["schedule_failed"] = str(e)[:500]
                    log(f"{name}: could not schedule, will post at {v['slot']}: {e}", "WARN")
                else:
                    r["error"] = str(e)[:500]
                    log(f"{name}: {e}", "ERROR")
            common.save_history(hist)  # after every platform: a crash later never causes a double post
    if not pending(v, cfg):
        v["status"] = "published"


pick = schedule.pick


def schedule_ahead(cfg, hist, now):
    """tie every free slot in the next schedule.ahead_days to a video, then schedule each scheduled video still in the
    future on the platforms that can hold it, nearest slot first, so the YouTube cap is spent on the soonest videos
    (an upload the cap put off is tried again here)"""
    for s, v in schedule.ahead_slots(cfg, hist, now):
        v["status"], v["slot"] = "scheduled", schedule.slot_key(s)
        log(f"slot {v['slot']}: {v['id']} ({v['title']})")
    common.save_history(hist)
    for v in sorted((v for v in hist["videos"] if v.get("status") == "scheduled"), key=lambda v: v["slot"]):
        at = schedule.slot_time(cfg, v["slot"])
        if at - now >= schedule.LEAD:
            post_video(cfg, hist, v, publish_at=at)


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
    # scheduled videos whose slot has come: Instagram (and anything that could not be scheduled) posts now
    for v in schedule.arrived(cfg, hist):
        v["status"] = "posting"
        log(f"slot {v['slot']} has come: posting {v['id']} on the rest")
        post_video(cfg, hist, v)
        common.save_history(hist)
    try:  # a comment vote whose time has come queues its winner, which schedule_ahead then gives its slot
        vote.close_due(cfg, hist)
    except Exception as e:  # a vote never blocks posting
        log(f"vote: {e}", "ERROR")
    if "--now" not in argv:
        schedule_ahead(cfg, hist, dt.datetime.now(dt.UTC))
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
    v = pick(queued, slot, schedule.reserved(cfg))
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
