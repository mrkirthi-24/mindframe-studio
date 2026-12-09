"""Upload slots (config.yaml schedule: times in schedule.timezone).

  python -m studio.schedule make   -> make=true when fewer than make_ahead videos are queued (the hourly Make gate)
  python -m studio.schedule due    -> due=true when a slot time has passed (<= GRACE ago) and nothing was posted for it
A video is tied to its slot (v["slot"]) the moment it is picked, so a retried Post never posts twice."""

import datetime as dt
import os
import sys
import zoneinfo

from . import common

GRACE = dt.timedelta(minutes=100)


def tz(cfg):
    return zoneinfo.ZoneInfo(cfg["schedule"].get("timezone", "UTC"))


def times_for(cfg, day):
    """the slot times for one date: schedule.times, or schedule.times_weekend on Sat/Sun and on schedule.holidays
    (ISO dates). schedule.start (ISO date) skips every day before it."""
    sc = cfg["schedule"]
    if sc.get("start") and day < dt.date.fromisoformat(str(sc["start"])):
        return []
    off = day.weekday() >= 5 or day.isoformat() in {str(h) for h in sc.get("holidays") or []}
    return (sc.get("times_weekend") or sc["times"]) if off else sc["times"]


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


def due_slot(cfg, hist, now=None):
    now = now or dt.datetime.now(dt.UTC)
    taken = {v.get("slot") for v in hist["videos"]}
    past = [s for s in slots_between(cfg, now - GRACE, now) if slot_key(s) not in taken]
    return past[-1] if past else None


def need_make(cfg, hist):
    queued = sum(v.get("status") == "queued" for v in hist["videos"])
    return queued < int(cfg["schedule"].get("make_ahead", 2))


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
        _out(make=str(need_make(cfg, hist)).lower())
    else:
        s = due_slot(cfg, hist)
        _out(due=str(s is not None).lower(), slot=slot_key(s) if s else "")
