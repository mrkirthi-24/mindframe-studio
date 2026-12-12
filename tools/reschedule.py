"""Move videos already scheduled on the platforms into new slot times, after schedule.times changed.

    python tools/reschedule.py --channel kids_stories            # show the plan, change nothing
    python tools/reschedule.py --channel kids_stories --apply    # in GitHub Actions (Reschedule): needs META_PAGE_TOKEN

Every video with status "scheduled" whose slot is still ahead gets a new slot from the current schedule, in the order
it had: a series part (history "series", e.g. Birbal Files) takes the last slot of its own day; the others fill the free
slots from now on, skipping kept slots (schedule.extra_slots) and slots an unused inbox script or a queued video is
planned for ("calendar"). Then, per video:
- Facebook: the scheduled reel's publish time is changed; if Facebook refuses, the unpublished reel is deleted and
  Post uploads it again for its new slot (it schedules every future slot it ties to a video).
- YouTube: the upload token cannot edit videos (youtube.upload scope), so the plan lists each one to change in
  YouTube Studio by hand; history gets the new time.
- Instagram posts at the slot anyway.
Queued and held videos keep a "calendar" key only when it still names a real slot or the date matters (a series part,
a vote choice, a festival "special"): those move to that day's last slot. Other planned rows are dropped, so those
videos take the next free slot in queue order. --test-time keeps that daily time free from --test-from on for the
short-form test scripts (planned in the inbox).
Run it while config `paused: true`, so Post does not tie the new slots to other videos first."""

import argparse
import datetime as dt
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from studio import common, schedule  # noqa: E402

def dated(item):
    """the video's day matters: a series part, a vote choice, a festival special"""
    return bool(item.get("series") or item.get("vote") or "special" in str(item.get("topic", "")).lower())


def remap_calendar(cfg, cal, keep):
    """an old planned slot key -> a slot key that exists now, or None (the video floats)"""
    if not cal or len(cal) < 16:
        return None
    day = dt.date.fromisoformat(cal[:10])
    times = schedule.times_for(cfg, day)
    if cal[11:16] in times:
        return cal
    return f"{cal[:10]} {times[-1]}" if keep and times else None


def plan(cfg, hist, inbox_cals, now, test_time="", test_from=""):
    """[(video, new slot key)] for scheduled videos still ahead; new calendar keys for queued/held videos"""
    moving = sorted((v for v in hist["videos"] if v.get("status") == "scheduled" and v.get("kind") != "compilation"
                     and v.get("slot", "")[:4].isdigit() and schedule.slot_time(cfg, v["slot"]) > now + schedule.LEAD),
                    key=lambda v: v["slot"])
    cals, seen = {}, set()
    for v in sorted((v for v in hist["videos"] if v.get("status") in ("queued", "held") and v.get("calendar")), key=lambda v: not dated(v)):
        new = remap_calendar(cfg, v["calendar"], dated(v))
        if (new in seen and not v.get("vote")) or (new in schedule.reserved(cfg) and not dated(v)):
            new = None  # one video per slot (a vote's choices share theirs); a kept slot is for its own planned video
        seen.add(new)
        cals[v["id"]] = new
    taken = set(schedule.reserved(cfg)) | set(inbox_cals)
    taken |= {c for v in hist["videos"] if v.get("status") == "queued" and (c := cals.get(v["id"]))}
    out = []
    for v in moving:
        if v.get("series"):
            day = dt.date.fromisoformat(v["slot"][:10])
            key = f"{day} {schedule.times_for(cfg, day)[-1]}"
            out.append((v, key))
            taken.add(key)
    free = [schedule.slot_key(s) for s in schedule.slots_between(cfg, now + schedule.LEAD, now + dt.timedelta(days=60))]
    free = [k for k in free if k not in taken and not (test_time and k[11:16] == test_time and k[:10] >= test_from)]
    for v in moving:
        if not v.get("series"):
            out.append((v, free.pop(0)))
    out.sort(key=lambda p: p[1])
    return out, cals


def facebook_move(fb_id, at):
    """True if Facebook took the new time; False after deleting the unpublished reel (Post uploads it again)"""
    import requests

    from studio import platforms

    token, ts = platforms.meta_token(), int(at.timestamp())
    r = requests.post(f"{platforms.GRAPH}/{fb_id}", data={"scheduled_publish_time": str(ts), "access_token": token}, timeout=60)
    print(f"  facebook {fb_id}: update {r.status_code} {r.text[:200]}")
    if r.ok:
        got = requests.get(f"{platforms.GRAPH}/{fb_id}", params={"fields": "scheduled_publish_time,published", "access_token": token}, timeout=60)
        print(f"  facebook {fb_id}: now {got.status_code} {got.text[:200]}")
        try:
            body = got.json()
            when = body.get("scheduled_publish_time")
            if got.ok and not body.get("published") and when is not None:
                if str(when).isdigit():
                    return int(when) == ts
                return abs(dt.datetime.fromisoformat(str(when).replace("Z", "+00:00")).timestamp() - ts) < 60
        except ValueError:
            pass
    d = requests.delete(f"{platforms.GRAPH}/{fb_id}", params={"access_token": token}, timeout=60)
    print(f"  facebook {fb_id}: delete {d.status_code} {d.text[:200]}")
    if not d.ok:
        raise SystemExit(f"Facebook reel {fb_id} could neither move nor be deleted: stop, nothing saved")
    return False


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--test-time", default="", help="daily time kept for the test scripts, e.g. 09:00")
    ap.add_argument("--test-from", default="", help="first date of --test-time, e.g. 2026-12-15")
    a = ap.parse_args(argv)
    cfg = common.load_config(a.channel)
    hist = common.load_history()
    now = dt.datetime.now(dt.UTC)
    inbox_cals = set()
    for p in schedule.inbox_scripts(cfg, hist):
        sc = common.read_json(p, {})
        c = remap_calendar(cfg, str(sc.get("calendar") or ""), dated(sc))
        if c:
            inbox_cals.add(c)
    moves, cals = plan(cfg, hist, inbox_cals, now, a.test_time, a.test_from)
    studio_todo = []
    for v, key in moves:
        at = schedule.slot_time(cfg, key)
        posted = v.setdefault("posted", {})
        print(f"{v['slot']} -> {key}  {v['id']}  {v.get('title', '')}")
        if key == v["slot"]:
            continue
        yt = posted.get("youtube") or {}
        if yt.get("id"):
            studio_todo.append(f"YouTube Studio: {yt['url']} ({v.get('title', '')}) -> {key} IST")
            if a.apply:
                yt["at"] = at.astimezone(dt.UTC).isoformat(timespec="seconds")
        fb = posted.get("facebook") or {}
        if a.apply and fb.get("id"):
            if facebook_move(fb["id"], at):
                fb["at"] = at.astimezone(dt.UTC).isoformat(timespec="seconds")
            else:
                posted.pop("facebook")
        if a.apply:
            v["slot"] = key
            common.save_history(hist)  # after each video: a stop halfway keeps what was done
    for v in hist["videos"]:
        if v["id"] in cals:
            new = cals[v["id"]]
            if new != v.get("calendar"):
                print(f"calendar {v.get('calendar')} -> {new}  {v['id']}  {v.get('title', '')}")
                if a.apply:
                    if new:
                        v["calendar"] = new
                    else:
                        v.pop("calendar", None)
    if a.apply:
        common.save_history(hist)
    print("\n".join(["", *studio_todo]) if studio_todo else "")
    print("applied" if a.apply else "dry run: nothing changed")


if __name__ == "__main__":
    main(sys.argv[1:])
