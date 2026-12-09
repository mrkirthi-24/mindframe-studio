"""MEASURE: once a day, pull every posted video's numbers from YouTube, Instagram and Facebook, then write
  data/performance.json  per video: numbers per platform, a daily views snapshot, a score; plus page totals
  data/learnings.md      what has worked so far, in plain words: fed to the idea and script prompts (studio/agenda.py)
                         and read by the 8 AM brief.

    python -m studio.analytics            # needs the same secrets as Post (read scopes, see SETUP.md)

A platform whose secrets or permissions are missing is skipped and noted; nothing here ever posts or changes a video.
Numbers are only what the platforms return: nothing is estimated."""

import datetime as dt
import json
import statistics
import sys

import requests

from . import common, platforms
from .common import log

YT_SCOPES = ["https://www.googleapis.com/auth/youtube.readonly", "https://www.googleapis.com/auth/yt-analytics.readonly"]
IG_METRICS = ["views", "reach", "shares", "saved", "likes", "comments", "ig_reels_avg_watch_time"]
FB_METRICS = ["fb_reels_total_plays", "post_video_avg_time_watched", "total_video_views", "total_video_avg_time_watched"]
HEALTHY = {"yt_avg_pct": 90.0, "ig_shares_per_1k": 10.0}


# ---------------- YouTube ----------------
def _yt_creds():
    from google.oauth2.credentials import Credentials

    return Credentials(None, refresh_token=common.env("YT_REFRESH_TOKEN", True), client_id=common.env("YT_CLIENT_ID", True),
                       client_secret=common.env("YT_CLIENT_SECRET", True), token_uri="https://oauth2.googleapis.com/token", scopes=YT_SCOPES)


def youtube(ids, since, notes):
    """{video id: {views, likes, comments, avg_pct, avg_seconds, shares, subs}}"""
    from googleapiclient.discovery import build

    out = {i: {} for i in ids}
    if not ids:
        return out
    creds = _yt_creds()
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    for k in range(0, len(ids), 50):
        res = yt.videos().list(part="statistics,status", id=",".join(ids[k:k + 50])).execute()
        for it in res.get("items", []):
            s = it.get("statistics", {})
            out[it["id"]].update(views=int(s.get("viewCount", 0)), likes=int(s.get("likeCount", 0)),
                                 privacy=it.get("status", {}).get("privacyStatus", ""))
    try:
        ya = build("youtubeAnalytics", "v2", credentials=creds, cache_discovery=False)
        for k in range(0, len(ids), 200):
            rep = ya.reports().query(ids="channel==MINE", startDate=since, endDate=dt.date.today().isoformat(),
                                     metrics="views,averageViewDuration,averageViewPercentage,shares,subscribersGained",
                                     dimensions="video", filters="video==" + ",".join(ids[k:k + 200]), maxResults=200).execute()
            for row in rep.get("rows") or []:
                vid, _views, dur, pct, shares, subs = row
                out.setdefault(vid, {}).update(avg_seconds=round(float(dur), 1), avg_pct=round(float(pct), 1), shares=int(shares), subs=int(subs))
    except Exception as e:  # usually: the refresh token was made before yt-analytics.readonly was added
        notes.append(f"YouTube Analytics (watch %) unavailable: {str(e)[:160]}. Re-run tools/youtube_auth.py.")
    return out


# ---------------- Instagram / Facebook ----------------
def _insights(url, metrics, token, notes, what):
    """ask for all metrics at once; if the API rejects one, ask one by one and keep what works"""
    got = {}

    def ask(ms):
        r = requests.get(url, params={"metric": ",".join(ms), "access_token": token}, timeout=60)
        data = r.json()
        if "error" in data:
            raise RuntimeError(data["error"].get("message", str(data["error"])))
        for m in data.get("data", []):
            vals = m.get("values") or [{}]
            v = vals[-1].get("value", m.get("total_value", {}).get("value"))
            if isinstance(v, (int, float)):
                got[m["name"]] = v
    try:
        ask(metrics)
    except Exception:
        for m in metrics:
            try:
                ask([m])
            except Exception as e:
                if "permission" in str(e).lower() and not any(what in n for n in notes):
                    notes.append(f"{what} insights need a permission the token lacks: {str(e)[:140]}. Re-run tools/meta_tokens.py.")
    return got


def instagram(media_id, token, notes):
    g = _insights(f"{platforms.GRAPH}/{media_id}/insights", IG_METRICS, token, notes, "Instagram")
    out = {k: g[k] for k in ("views", "reach", "shares", "saved", "likes", "comments") if k in g}
    if "ig_reels_avg_watch_time" in g:
        out["avg_seconds"] = round(g["ig_reels_avg_watch_time"] / 1000, 1)  # returned in ms
    return out


def facebook(video_id, token, notes):
    g = _insights(f"{platforms.GRAPH}/{video_id}/video_insights", FB_METRICS, token, notes, "Facebook")
    views = g.get("fb_reels_total_plays", g.get("total_video_views"))
    avg = g.get("post_video_avg_time_watched", g.get("total_video_avg_time_watched"))
    out = {}
    if views is not None:
        out["views"] = int(views)
    if avg is not None:
        out["avg_seconds"] = round(avg / 1000, 1)
    return out


# ---------------- putting it together ----------------
def posted_at(v):
    now = dt.datetime.now(dt.UTC).isoformat()
    ats = [r["at"] for r in (v.get("posted") or {}).values() if r.get("id") and r.get("at") and r["at"] <= now]  # not scheduled ones
    return min(ats) if ats else None


def score(rec, now):
    """views per day over the video's first week (capped), so a 2-day-old and a 6-day-old video compare fairly"""
    total = sum((p.get("views") or 0) for p in rec["platforms"].values())
    age_days = (now - dt.datetime.fromisoformat(rec["posted_at"])).total_seconds() / 86400
    return round(total / max(1.0, min(age_days, 7.0)), 1), total


def collect(hist, old, now):
    notes = []
    vids = [v for v in hist["videos"] if posted_at(v)]
    since = min((posted_at(v)[:10] for v in vids), default=now.date().isoformat())
    yt_ids = [v["posted"]["youtube"]["id"] for v in vids if (v["posted"].get("youtube") or {}).get("id")]
    yt = {}
    if platforms.youtube_ready():
        try:
            yt = youtube(yt_ids, since, notes)
        except Exception as e:
            notes.append(f"YouTube: {str(e)[:200]}")
    else:
        notes.append("YouTube: secrets missing, skipped")
    token = common.env("META_PAGE_TOKEN")
    if not token:
        notes.append("Instagram/Facebook: META_PAGE_TOKEN missing, skipped")
    videos = {}
    for v in vids:
        rec = {"title": v.get("title", ""), "topic": v.get("topic", ""), "hook": v.get("hook", ""), "label": v.get("label", ""),
               "hashtags": v.get("hashtags", []), "calendar": v.get("calendar"), "seconds": v.get("seconds"),
               "posted_at": posted_at(v), "urls": {k: r.get("url") for k, r in v["posted"].items() if r.get("id")}, "platforms": {}}
        p = v["posted"]
        if (p.get("youtube") or {}).get("id") in yt:
            rec["platforms"]["youtube"] = yt[p["youtube"]["id"]]
        if token and (p.get("instagram") or {}).get("id"):
            rec["platforms"]["instagram"] = instagram(p["instagram"]["id"], token, notes)
        if token and (p.get("facebook") or {}).get("id"):
            rec["platforms"]["facebook"] = facebook(p["facebook"]["id"], token, notes)
        rec["score"], rec["views"] = score(rec, now)
        snaps = dict((old.get("videos", {}).get(v["id"]) or {}).get("daily", {}))
        snaps[now.date().isoformat()] = rec["views"]
        rec["daily"] = dict(sorted(snaps.items())[-60:])
        videos[v["id"]] = rec
    totals = {pl: sum((r["platforms"].get(pl) or {}).get("views", 0) or 0 for r in videos.values()) for pl in ("youtube", "instagram", "facebook")}
    return {"updated": now.isoformat(timespec="seconds"), "totals": {**totals, "all": sum(totals.values())},
            "notes": sorted(set(notes)), "videos": videos}


def learnings(perf, now):
    """plain-words summary of what works, for the writer's prompts and the owner"""
    vids = [v for v in perf["videos"].values() if now - dt.datetime.fromisoformat(v["posted_at"]) >= dt.timedelta(hours=48)]
    t = perf["totals"]
    lines = [f"Updated {perf['updated'][:16]} UTC. {len(perf['videos'])} videos posted; total views {t['all']:,} "
             f"(YouTube {t['youtube']:,}, Instagram {t['instagram']:,}, Facebook {t['facebook']:,})."]
    if len(vids) < 3:
        lines.append("- Too early to judge (fewer than 3 videos are 48 hours old). Keep following the story craft rules.")
        return "\n".join(lines) + "\n"
    by = {}
    for v in vids:
        key = v.get("label") or (v.get("hashtags") or ["other"])[0]
        by.setdefault(key, []).append(v["score"])
    ranked = sorted(by.items(), key=lambda kv: -statistics.mean(kv[1]))
    lines.append("Story types by views per day (videos at least 48 h old):")
    lines += [f"- {k}: {statistics.mean(s):,.0f} a day over {len(s)} videos" for k, s in ranked]
    top = sorted(vids, key=lambda v: -v["score"])
    lines.append("Best videos (copy their shape: same kind of hero, hook and turn):")
    lines += [f"- {v['title']} ({v.get('label', '')}): {v['score']:,.0f} views a day. Hook: \"{v.get('hook', '')}\"" for v in top[:3]]
    lines.append("Weakest videos (avoid their shape):")
    lines += [f"- {v['title']} ({v.get('label', '')}): {v['score']:,.0f} views a day. Hook: \"{v.get('hook', '')}\"" for v in top[-3:][::-1]]
    pcts = [v["platforms"].get("youtube", {}).get("avg_pct") for v in vids]
    pcts = [p for p in pcts if p is not None]
    if pcts:
        med = statistics.median(pcts)
        lines.append(f"YouTube average % viewed (median): {med:.0f}% (healthy above {HEALTHY['yt_avg_pct']:.0f}%)."
                     + ("" if med >= HEALTHY["yt_avg_pct"] else " Below healthy: make the first 2 seconds stronger and the end card shorter."))
    # sends per reach: Instagram's strongest signal for non-followers (Mosseri); reach falls back to views
    sh = [(ig.get("shares"), ig.get("reach") or ig.get("views")) for ig in (v["platforms"].get("instagram", {}) for v in vids)]
    sh = [s / max(n, 1) * 1000 for s, n in sh if s is not None and n]
    if sh:
        med = statistics.median(sh)
        lines.append(f"Instagram shares per 1,000 accounts reached (median): {med:.1f} (healthy above {HEALTHY['ig_shares_per_1k']:.0f}).")
    wp = {v["title"]: ig_watch_pct(v) for v in vids}
    wp = {k: p for k, p in wp.items() if p is not None}
    if wp:
        lines.append(f"Instagram average % of the reel watched (median): {statistics.median(wp.values()):.0f}%. "
                     "Watch time is Instagram's top ranking signal.")
    lines += length_test(vids)
    return "\n".join(lines) + "\n"


def ig_watch_pct(v):
    ig = v["platforms"].get("instagram", {})
    if ig.get("avg_seconds") is None or not v.get("seconds"):
        return None
    return min(100.0, ig["avg_seconds"] / v["seconds"] * 100)


SHORT_MAX = 35  # seconds: the "15-30 s reels" claim, tested on our own numbers instead of taken on faith


def length_test(vids):
    """short vs normal reels, once both sides have 3+ videos: views a day and Instagram watch %"""
    sides = {"short (35 s or less)": [v for v in vids if v.get("seconds") and v["seconds"] <= SHORT_MAX],
             "normal (over 35 s)": [v for v in vids if v.get("seconds") and v["seconds"] > SHORT_MAX]}
    if any(len(s) < 3 for s in sides.values()):
        return []
    out = ["Length test (videos at least 48 h old):"]
    for name, s in sides.items():
        pcts = [p for p in map(ig_watch_pct, s) if p is not None]
        pct = f", Instagram watch {statistics.median(pcts):.0f}%" if pcts else ""
        out.append(f"- {name}: {statistics.mean(v['score'] for v in s):,.0f} views a day over {len(s)} videos{pct}")
    return out


def main(argv):
    cfg = common.load_config()
    if cfg.get("paused"):
        log("paused: true -> no analytics")
        return
    now = dt.datetime.now(dt.UTC)
    old = common.read_json(common.DATA / "performance.json", {})
    perf = collect(common.load_history(), old, now)
    common.write_json(common.DATA / "performance.json", perf)
    (common.DATA / "learnings.md").write_text(learnings(perf, now), encoding="utf-8")
    for n in perf["notes"]:
        log(n, "WARN")
    log(f"analytics: {len(perf['videos'])} videos, {perf['totals']['all']:,} views in total")


if __name__ == "__main__":
    main(sys.argv[1:])
