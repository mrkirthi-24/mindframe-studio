"""Upload slots (config.yaml schedule: times in schedule.timezone).

  python -m studio.schedule make   -> make=true when fewer than make_ahead videos are queued, or when a slot in the next
                                      schedule.make_days has no video and the inbox holds a script (the Make gate).
                                      Never without a script source: an inbox script, or free models (HAS_LLM=true).
  python -m studio.schedule due    -> due=true when a slot time has passed (<= GRACE ago) and nothing was posted for it,
                                      when a scheduled video's slot has come (its Instagram post), or when a free slot
                                      in the next schedule.ahead_days can be given a video (scheduled now, published later)
A video is tied to its slot (v["slot"]) the moment it is picked, so a retried Post never posts twice."""

import datetime as dt
import os
import sys
import zoneinfo

from . import common

GRACE = dt.timedelta(minutes=100)
LEAD = dt.timedelta(minutes=30)  # schedule ahead only slots at least this far away (Facebook wants >= 10 min)


def tz(cfg):
    return zoneinfo.ZoneInfo(cfg["schedule"].get("timezone", "UTC"))


def times_for(cfg, day):
    """the slot times for one date: schedule.times, or schedule.times_weekend on Sat/Sun and on schedule.holidays
    (ISO dates), plus that date's schedule.extra_slots ("2026-12-10 20:00": a one-off slot, e.g. a series posted
    alongside the daily videos; give each one its video with tools/queue_videos.py --calendar, or the oldest queued
    video takes it). schedule.start (ISO date) skips every day before it."""
    sc = cfg["schedule"]
    if sc.get("start") and day < dt.date.fromisoformat(str(sc["start"])):
        return []
    off = day.weekday() >= 5 or day.isoformat() in {str(h) for h in sc.get("holidays") or []}
    base = (sc.get("times_weekend") or sc["times"]) if off else sc["times"]
    extra = [str(k)[11:16] for k in sc.get("extra_slots") or [] if str(k)[:10] == day.isoformat()]
    return sorted({*base, *extra}) if extra else base


def slots_between(cfg, a, b):
    """slot datetimes (aware, schedule tz) in [a, b]"""
    z = tz(cfg)
    a, b = a.astimezone(z), b.astimezone(z)
    out = []
    day = a.date() - dt.timedelta(days=1)
    while day <= b.date():
        for t in times_for(cfg, day):
            hh, mm = map(int, t.split(":"))
            s = dt.datetime(day.year, day.month, day.day, hh, mm, tzinfo=z)
            if a <= s <= b:
                out.append(s)
        day += dt.timedelta(days=1)
    return sorted(out)


def slot_key(s):
    return s.strftime("%Y-%m-%d %H:%M")


def slot_time(cfg, key):
    """"2026-12-10 12:30" -> aware datetime in the schedule tz"""
    return dt.datetime.strptime(key, "%Y-%m-%d %H:%M").replace(tzinfo=tz(cfg))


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


def ahead_slots(cfg, hist, now=None):
    """free slots from now + LEAD to now + schedule.ahead_days (0 = off), each with the queued video it would get"""
    days = float(cfg["schedule"].get("ahead_days", 0) or 0)
    if days <= 0:
        return []
    now = now or dt.datetime.now(dt.UTC)
    taken = {v.get("slot") for v in hist["videos"]}
    queued = [v for v in hist["videos"] if v.get("status") == "queued"]
    out = []
    for s in slots_between(cfg, now + LEAD, now + dt.timedelta(days=days)):
        k = slot_key(s)
        if k in taken:
            continue
        v = pick(queued, k)
        if v:
            queued.remove(v)
            out.append((s, v))
    return out


def arrived(cfg, hist, now=None):
    """scheduled videos whose slot time has come: their remaining platforms (Instagram) post now"""
    now = now or dt.datetime.now(dt.UTC)
    return [v for v in hist["videos"] if v.get("status") == "scheduled" and slot_time(cfg, v["slot"]) <= now]


def due_slot(cfg, hist, now=None):
    now = now or dt.datetime.now(dt.UTC)
    taken = {v.get("slot") for v in hist["videos"]}
    past = [s for s in slots_between(cfg, now - GRACE, now) if slot_key(s) not in taken]
    return past[-1] if past else None


def inbox_scripts(cfg, hist):
    """scripts waiting in channels/<page>/inbox/ (written ahead, one video each) that no video was made from yet"""
    d = common.niche_dir(cfg) / "inbox"
    used = {v.get("script_file") for v in hist["videos"]}
    return [p for p in sorted(d.glob("*.json")) if p.name not in used] if d.is_dir() else []


def empty_slots(cfg, hist, now=None):
    """slots in the next schedule.make_days that no ready video can fill (a date-tied video waits for its day)"""
    days = float(cfg["schedule"].get("make_days", 0) or 0)
    if days <= 0:
        return []
    now = now or dt.datetime.now(dt.UTC)
    taken = {v.get("slot") for v in hist["videos"]}
    queued = [v for v in hist["videos"] if v.get("status") == "queued"]
    out = []
    for s in slots_between(cfg, now, now + dt.timedelta(days=days)):
        k = slot_key(s)
        if k in taken:
            continue
        v = pick(queued, k)
        if v:
            queued.remove(v)
        else:
            out.append(s)
    return out


def need_make(cfg, hist, now=None, has_llm=False):
    ready = sum(v.get("status") in ("queued", "scheduled") and v.get("kind") != "compilation" for v in hist["videos"])
    inbox = bool(inbox_scripts(cfg, hist))
    if not inbox and not has_llm:
        return False  # nothing to make from (the offline bank would only repeat old stories)
    if ready >= int(cfg["schedule"].get("make_max", 40)):
        return False
    if ready < int(cfg["schedule"].get("make_ahead", 2)):
        return True
    return inbox and bool(empty_slots(cfg, hist, now))


def _out(**kv):
    path = os.environ.get("GITHUB_OUTPUT")
    for k, v in kv.items():
        print(f"{k}={v}")
        if path:
            with open(path, "a") as f:
                f.write(f"{k}={v}\n")


if __name__ == "__main__":
    cfg = common.load_config()
    hist = common.load_history()
    what = sys.argv[1] if len(sys.argv) > 1 else "due"
    if cfg.get("paused"):
        _out(make="false", due="false")
    elif what == "make":
        _out(make=str(need_make(cfg, hist, has_llm=os.environ.get("HAS_LLM") == "true")).lower())
    else:
        s = due_slot(cfg, hist)
        due = s is not None or bool(arrived(cfg, hist)) or bool(ahead_slots(cfg, hist))
        _out(due=str(due).lower(), slot=slot_key(s) if s else "")
