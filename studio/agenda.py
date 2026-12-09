"""The posting calendar and the page's own numbers, as inputs for the writer and the poster.

- calendar (channel.yaml `calendar:`, e.g. channels/content-calendar.md): one markdown table row per planned video,
  | Date | Day | Time | Page | Video | Series | Status |. Make writes the earliest planned video nobody has made yet;
  Post sends a video in its own calendar slot. A row's key is "YYYY-MM-DD HH:MM", the same as a schedule slot key.
- data/learnings.md (written by studio/analytics.py): what has worked so far, fed to the idea and script prompts.
- data/performance.json (same): the numbers; best_recent() picks the video a SEQUEL slot copies."""

import datetime as dt
import json
import re
import zoneinfo

from . import common

ROW = re.compile(r"^\|\s*(\d{4}-\d{2}-\d{2})\s*\|[^|]*\|\s*(\d{2}:\d{2})\s*\|([^|]*)\|([^|]*)\|([^|]*)\|([^|]*)\|\s*$")


def rows(cfg):
    path = cfg.get("calendar")
    if not path or not (common.ROOT / path).exists():
        return []
    out = []
    for line in (common.ROOT / path).read_text(encoding="utf-8").splitlines():
        m = ROW.match(line)
        if m:
            date, time, page, video, series, status = (x.strip() for x in m.groups())
            out.append({"key": f"{date} {time}", "date": date, "time": time, "page": page, "video": video,
                        "series": series, "status": status, "sequel": video.upper().startswith("SEQUEL")})
    return sorted(out, key=lambda r: r["key"])


def title_of(video):
    """'NEW प्यासा कौआ (fable)' -> 'प्यासा कौआ (fable)'; '#08 गिनती का जादूगर' -> 'गिनती का जादूगर'"""
    return re.sub(r"^(NEW\s+|#\d+\s+)", "", video).strip()


def next_planned(cfg, hist, today=None):
    """the earliest calendar row still to be made (status 'make…', not yet in history), from today on"""
    today = today or dt.datetime.now(dt.UTC).astimezone(common_tz(cfg)).date()
    taken = {v.get("calendar") for v in hist.get("videos", []) if v.get("calendar") and v.get("status") != "dropped"}
    for r in rows(cfg):
        if r["key"] in taken or not r["status"].lower().startswith("make"):
            continue
        if dt.date.fromisoformat(r["date"]) >= today:
            return r
    return None


def common_tz(cfg):
    return zoneinfo.ZoneInfo(cfg["schedule"].get("timezone", "UTC"))


def learnings_text():
    p = common.DATA / "learnings.md"
    if p.exists():
        return p.read_text(encoding="utf-8").strip()[:3000]
    return "- No numbers yet: the page is new. Follow the story craft rules."


def best_recent(days=7, min_hours=48, now=None):
    """the best video posted in the last `days` days that has had at least `min_hours` to collect views"""
    p = common.DATA / "performance.json"
    if not p.exists():
        return None
    perf = json.loads(p.read_text(encoding="utf-8"))
    now = now or dt.datetime.now(dt.UTC)
    best = None
    for v in perf.get("videos", {}).values():
        if not v.get("posted_at"):
            continue
        age = now - dt.datetime.fromisoformat(v["posted_at"])
        if dt.timedelta(hours=min_hours) <= age <= dt.timedelta(days=days) and (best is None or v.get("score", 0) > best.get("score", 0)):
            best = v
    return best


def plan_brief(cfg, hist):
    """-> (row or None, text for the ideas prompt)"""
    r = next_planned(cfg, hist)
    if not r:
        return None, ("- nothing planned in the calendar: choose the story type that the numbers above favour; without "
                      "numbers keep the mix 40% clever folk tales, 35% true stories of great Indians, 25% fables/originals.")
    if r["sequel"]:
        b = best_recent()
        if b:
            return r, (f"- SEQUEL slot: a NEW story in the same shape as our best recent video "
                       f"\"{b.get('title')}\" ({b.get('topic', '')}; series {b.get('label') or b.get('series', '')}): "
                       f"same kind of hero and structure, a different story.")
        return r, "- SEQUEL slot, no numbers yet: a classic Akbar-Birbal story not made yet."
    return r, f"- {title_of(r['video'])} (series: {r['series']})"
