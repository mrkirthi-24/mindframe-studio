"""Comment votes: viewers pick the next part of a story series in the comments ("सज़ा या माफ़ी? कमेंट में बताइए").

Every possible next part is made ahead and added as "held" (tools/queue_videos.py --vote-on), with its calendar slot
(a schedule.extra_slots time, kept for it) and a vote block:
    "vote": {"on": "<id of the video that asks>", "words": ["सज़ा", "saza"], "hours": 24, "tie": true}
vote["hours"] after the asking video's slot, Post (studio/publish.py) reads that video's Instagram and Facebook comments
up to that moment and counts one vote per person (their latest comment that names a choice) for the choice whose words
it uses; a comment naming two choices counts for none. The winner is queued for its slot, the others are dropped.
A tie (no votes at all included) goes to the choice marked "tie". If the comments cannot be read (an error, or
Instagram returns far fewer than it says it has), nothing is guessed: each part opens with "most of you said ...", so
the choices stay held, Post tries again on every run until the slot, and the log says the owner must choose.
Only counts reach the logs and data/history.json (both public): never who commented or what they wrote.

    python -m studio.vote                  # the tally so far for every open vote (reads only)
    python -m studio.vote <video id> ...   # can the bot read these posted videos' comments? (reads only)
"""

import datetime as dt
import os
import sys
import unicodedata

import requests

from . import common, platforms, schedule
from .common import log



class VoteError(Exception):
    pass


def norm(text):
    """lower case without Devanagari nukta or joiners: "सज़ा" reads as "सजा", "Maafi" as "maafi\""""
    s = unicodedata.normalize("NFD", text or "").lower()
    return "".join(c for c in s if c not in "़‌‍")


def choice(text, cands):
    """the choice this comment votes for: the only one whose words it uses, else None"""
    t = norm(text)
    hits = [c for c in cands if any(norm(w) in t for w in c["vote"]["words"])]
    return hits[0] if len(hits) == 1 else None


def _safe(e, token):
    """an error message without the token (request errors can quote the URL, which carries it)"""
    return str(e).replace(token, "***")[:300] if token else str(e)[:300]


def _pages(url, params):
    """every item of a Graph API list, following paging.next"""
    out = []
    while url:
        data = platforms._check(requests.get(url, params=params, timeout=60), "comments")
        out += data.get("data", [])
        url, params = (data.get("paging") or {}).get("next"), None
    return out


def _own_ig(token):
    """the page's own Instagram username (its own comments are not votes)"""
    ig = os.environ.get("IG_USER_ID", "")
    try:
        return requests.get(f"{platforms.GRAPH}/{ig}", params={"fields": "username", "access_token": token}, timeout=60).json().get("username", "")
    except Exception:
        return ""


def _ig_count(media, token):
    """how many comments Instagram says a post has (basic permission)"""
    try:
        return requests.get(f"{platforms.GRAPH}/{media}", params={"fields": "comments_count", "access_token": token}, timeout=60).json().get("comments_count") or 0
    except Exception:
        return 0


def _when(s):
    """Graph API time ("2026-12-14T10:00:00+0000") -> aware datetime"""
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%S%z")


def read_comments(v, until=None):
    """{platform: [(voter, time, text)], or an error message} for a posted video's Instagram + Facebook comments up to
    until. voter = ("ig", username) / ("fb", user id), or the comment id when the platform hides who wrote it."""
    token = platforms.meta_token()
    posted = v.get("posted") or {}
    out = {}
    ig = (posted.get("instagram") or {}).get("id")
    if ig:
        try:
            own = _own_ig(token)
            rows = _pages(f"{platforms.GRAPH}/{ig}/comments", {"fields": "id,text,timestamp,username", "limit": 50, "access_token": token})
            said = _ig_count(ig, token)
            if said >= 4 and len(rows) < said / 2:  # the app is not shown other people's comments: a count would be wrong
                raise VoteError(f"Instagram says {said} comments but returned {len(rows)}")
            out["instagram"] = [(("ig", r.get("username") or r["id"]), _when(r["timestamp"]), r.get("text", ""))
                                for r in rows if not own or r.get("username") != own]
        except Exception as e:
            out["instagram"] = _safe(e, token)
    fb = (posted.get("facebook") or {}).get("id")
    if fb:
        try:
            page = os.environ.get("FB_PAGE_ID", "")
            rows = _pages(f"{platforms.GRAPH}/{fb}/comments", {"fields": "id,message,created_time,from", "filter": "toplevel", "limit": 100, "access_token": token})
            out["facebook"] = [(("fb", (r.get("from") or {}).get("id") or r["id"]), _when(r["created_time"]), r.get("message", ""))
                               for r in rows if not page or (r.get("from") or {}).get("id") != page]
        except Exception as e:
            out["facebook"] = _safe(e, token)
    if until:
        out = {k: [c for c in rows if c[1] <= until] if isinstance(rows, list) else rows for k, rows in out.items()}
    return out


def tally(asking, cands, until):
    """({choice id: votes}, {platform: comments read, or "error: ..."}) from the asking video's comments up to until"""
    got = read_comments(asking, until)
    if not got:
        raise VoteError(f"{asking['id']} has no Instagram or Facebook post to read")
    bad = {k: e for k, e in got.items() if isinstance(e, str)}
    if bad:  # half the votes would be a guess too
        raise VoteError("cannot read the comments: " + "; ".join(f"{k}: {e}" for k, e in bad.items()))
    votes = {}
    for who, _, text in sorted((c for rows in got.values() if isinstance(rows, list) for c in rows), key=lambda c: c[1]):
        c = choice(text, cands)
        if c:
            votes[who] = c["id"]  # a later comment that names a choice replaces an earlier one
    counts = {c["id"]: 0 for c in cands}
    for cid in votes.values():
        counts[cid] += 1
    return counts, {k: len(rows) if isinstance(rows, list) else "error: " + rows[:200] for k, rows in got.items()}


def close_due(cfg, hist, now=None):
    """count every vote whose time has come: its winner is queued for its slot, the others dropped. Returns winners."""
    now = now or dt.datetime.now(dt.UTC)
    won = []
    for asking, cands, closes in schedule.votes_due(cfg, hist, now):
        slots = [schedule.slot_time(cfg, c["calendar"]) for c in cands if c.get("calendar")]
        slot = min(slots) if slots else closes + dt.timedelta(days=1)
        if now >= slot:
            continue  # too late for its slot: the owner decides (tools/queue_videos.py)
        try:
            counts, read = tally(asking, cands, closes)
        except Exception as e:
            log(f"vote on {asking['id']}: {e}. Nothing is guessed; trying again next run. If this lasts, the owner must "
                f"pick the part (it is held for {min(c.get('calendar') or '' for c in cands)})", "ERROR")
            continue
        win = max(cands, key=lambda c: (counts[c["id"]], bool(c["vote"].get("tie"))))
        for c in cands:
            c["vote"]["result"] = {"counts": counts, "read": read, "closed": now.isoformat(timespec="seconds"), "won": c is win}
            c["status"] = "queued" if c is win else "dropped"
        log(f"vote on {asking['id']} closed: " + ", ".join(f"{c['title'][:40]} {counts[c['id']]}" for c in cands)
            + f" (comments read: {read}) -> {win['id']} queued for {win.get('calendar')}")
        won.append(win)
        common.save_history(hist)
    return won


def main(argv):
    hist = common.load_history()
    by_id = {v["id"]: v for v in hist["videos"]}
    groups = {}
    for v in hist["videos"]:
        if v.get("status") == "held" and v.get("vote"):
            groups.setdefault(v["vote"]["on"], []).append(v)
    token = platforms.meta_token()
    try:  # which permissions the token has (names only)
        d = requests.get(f"{platforms.GRAPH}/debug_token", params={"input_token": token, "access_token": token}, timeout=60).json()
        print("token permissions:", ", ".join(sorted((d.get("data") or {}).get("scopes") or [])) or f"not shown ({_safe((d.get('error') or {}).get('message', ''), token)})")
    except Exception as e:
        print("token permissions: not shown", _safe(e, token))
    for vid in argv or list(groups) or [None]:
        v = by_id.get(vid)
        if not v:
            print("no open vote" if vid is None else f"{vid}: not in data/history.json")
            continue
        posted = v.get("posted") or {}
        ig, fb = (posted.get("instagram") or {}).get("id"), (posted.get("facebook") or {}).get("id")
        said = {}
        try:  # the counts the platforms report need only the basic permissions: compare with what can be read
            if ig:
                said["instagram"] = requests.get(f"{platforms.GRAPH}/{ig}", params={"fields": "comments_count", "access_token": token}, timeout=60).json().get("comments_count", "?")
            if fb:
                said["facebook"] = (requests.get(f"{platforms.GRAPH}/{fb}", params={"fields": "comments.limit(0).summary(true)", "access_token": token}, timeout=60).json().get("comments") or {}).get("summary", {}).get("total_count", "?")
        except Exception as e:
            print("comment counts: not shown", _safe(e, token))
        for k, rows in read_comments(v).items():
            print(f"{vid} {k}: {f'{len(rows)} comments read' if isinstance(rows, list) else f'cannot read comments: {rows}'} (the platform reports {said.get(k, '?')})")
        if ig:  # raw rows, before the page's own comments are left out (counts only)
            try:
                own = _own_ig(token)
                rows = _pages(f"{platforms.GRAPH}/{ig}/comments", {"fields": "id,timestamp,username,hidden", "limit": 50, "access_token": token})
                print(f"{vid} instagram raw: {len(rows)} rows, {sum(r.get('username') == own for r in rows)} by the page itself, "
                      f"{sum(bool(r.get('hidden')) for r in rows)} hidden, own username known: {bool(own)}")
            except Exception as e:
                print(f"{vid} instagram raw: {_safe(e, token)}")
        if vid in groups:
            try:
                counts, read = tally(v, groups[vid], dt.datetime.now(dt.UTC))
                print(f"{vid} vote so far: " + ", ".join(f"{c['title'][:40]} {counts[c['id']]}" for c in groups[vid]))
            except VoteError as e:
                print(f"{vid} vote so far: {e}")


if __name__ == "__main__":
    main(sys.argv[1:])
