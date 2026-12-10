"""Checks config.yaml when a run starts: a wrong value stops the run with a message that says what to fix."""

import datetime as dt
import re
import zoneinfo

STYLES = ("2d", "anime", "3d", "toon", "kahani")
TIME = re.compile(r"([01]\d|2[0-3]):[0-5]\d")


class ConfigError(ValueError):
    pass


def _need(cond, msg):
    if not cond:
        raise ConfigError(f"config.yaml: {msg}")


def validate(cfg):
    _need(isinstance(cfg, dict), "file is empty or not a YAML mapping")
    ch = cfg.get("channel") or {}
    _need(ch.get("niche"), "channel.niche is missing (folder name under channels/)")
    # the mental-health channel must show a help line on every end card; other channels may leave it empty
    _need(isinstance(ch.get("help_line", ""), str) and (ch.get("help_line") or ch.get("niche") != "mental_health"), "channel.help_line must be set (every video shows it)")
    _need(str(ch.get("language", "en")).lower() in ("en", "hi"), f"channel.language must be en or hi, got {ch.get('language')!r}")
    rot = (cfg.get("styles") or {}).get("rotate") or []
    _need(rot and all(s in STYLES for s in rot), f"styles.rotate must list only {STYLES}, got {rot}")
    lens = cfg.get("lengths") or []
    _need(lens, "lengths: needs at least one band")
    for b in lens:
        lo, hi = (b.get("seconds") or [0, 0])[:2]
        _need(15 <= lo <= hi <= 290, f"lengths {b.get('name')}: seconds must be 15 <= min <= max <= 290 (under 5 min), got {lo}-{hi}")
        _need(float(b.get("weight", 1)) > 0, f"lengths {b.get('name')}: weight must be > 0")
    _need(cfg.get("frame", "auto") in ("auto", "vertical", "horizontal"), "frame must be auto, vertical or horizontal")
    _need(int(cfg.get("fps", 30)) in (24, 25, 30), "fps must be 24, 25 or 30")
    s = cfg.get("schedule") or {}
    try:
        zoneinfo.ZoneInfo(s.get("timezone", "UTC"))
    except Exception:
        raise ConfigError(f"config.yaml: schedule.timezone {s.get('timezone')!r} is not a tz name like Asia/Kolkata") from None
    times = s.get("times") or []
    _need(times and all(TIME.fullmatch(str(t)) for t in times), 'schedule.times must be a list like ["09:00", "19:30"] (24 h)')
    _need(len(set(times)) == len(times), "schedule.times has a time twice")
    wk = s.get("times_weekend") or []
    _need(all(TIME.fullmatch(str(t)) for t in wk) and len(set(wk)) == len(wk), 'schedule.times_weekend must be a list like ["10:00", "19:30"] with no repeats')
    for d in [*(s.get("holidays") or []), *([s["start"]] if s.get("start") else [])]:
        try:
            dt.date.fromisoformat(str(d))
        except ValueError:
            raise ConfigError(f"schedule.holidays/start: {d!r} is not a date like 2026-12-25") from None
    for k in s.get("extra_slots") or []:
        try:
            dt.datetime.strptime(str(k), "%Y-%m-%d %H:%M")
        except ValueError:
            raise ConfigError(f'schedule.extra_slots: {k!r} is not a slot like "2026-12-10 20:00"') from None
    _need(1 <= int(s.get("make_ahead", 2)) <= 6, "schedule.make_ahead must be 1-6")
    r = cfg.get("render") or {}
    _need(1 <= int(r.get("max_chunks", 16)) <= 40, "render.max_chunks must be 1-40")
    return cfg
