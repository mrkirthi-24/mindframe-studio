"""Rebuild the descriptions and captions of videos not yet fully posted, after the channel's caption rules changed.

    python tools/refresh_captions.py --channel kids_stories            # show the new Instagram captions, change nothing
    python tools/refresh_captions.py --channel kids_stories --apply    # upload the new meta.json to each GitHub Release

Reads meta.json and script.json from each video's GitHub Release (the copy the poster uses), so it runs on any Mac
with `gh`. Only the YouTube description, Instagram caption and Facebook description change: titles and tags stay as
they are in the release (twist titles set later are kept). Covers queued and held videos, and scheduled ones (those
are already on YouTube/Facebook; only their Instagram caption, posted at the slot, changes). The old meta.json is
kept in out/caption-backup/. The video, the queue order and data/ are untouched.

    python tools/refresh_captions.py --channel kids_stories --live      # (in GitHub Actions: Update descriptions)

--live edits the description of videos already uploaded as scheduled posts on Facebook, from each release's
meta.json (run --apply first). Needs META_PAGE_TOKEN. YouTube edits need the youtube scope, which the upload token
does not have: change those in YouTube Studio."""

import argparse
import json
import pathlib
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from studio import common, metadata, platforms  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
STATUSES = ("queued", "held", "scheduled")


def refresh(cfg, meta, script):
    """meta with new descriptions; titles and tags untouched"""
    md = meta["metadata"]
    short = bool(md.get("short", True))
    plan = {"duration": float(meta.get("seconds") or 60), "width": 1080 if short else 1920, "height": 1920 if short else 1080}
    new = metadata.build(cfg, script, plan)
    md["youtube"]["description"] = new["youtube"]["description"]
    md["instagram"]["caption"] = new["instagram"]["caption"]
    md["facebook"]["description"] = new["facebook"]["description"]
    return meta


def live(videos, since):
    """push the release's Facebook description to reels uploaded as scheduled (slot from `since` on; a slot that
    passed while this ran counts too)"""
    import requests

    token, done = platforms.meta_token(), 0
    for v in videos:
        fb = ((v.get("posted") or {}).get("facebook") or {}).get("id")
        if v.get("status") not in ("scheduled", "published") or str(v.get("slot", "")) < since or not fb or not v["id"][:1].isdigit():
            continue
        with tempfile.TemporaryDirectory() as d:
            common.run(["gh", "release", "download", v["tag"], "-p", "meta.json", "-D", d, "--clobber"])
            desc = json.loads((pathlib.Path(d) / "meta.json").read_text())["metadata"]["facebook"]["description"]
        r = requests.post(f"{platforms.GRAPH}/{fb}", data={"description": desc, "access_token": token}, timeout=60)
        print(f"facebook {fb} ({v['id']}): {r.status_code} {r.text[:200]}")
        done += r.ok
    print(f"facebook: {done} descriptions updated")


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--only", help="one video id")
    ap.add_argument("--live", action="store_true", help="edit scheduled Facebook reels' descriptions")
    a = ap.parse_args(argv)
    cfg = common.load_config(a.channel)
    niche = cfg["channel"].get("niche", "")
    todo = [v for v in common.load_history()["videos"] if v.get("status") in STATUSES and (not niche or v.get("channel") == niche)]
    if a.only:
        todo = [v for v in todo if v["id"] == a.only]
    if a.live:
        import datetime as dt
        since = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).strftime("%Y-%m-%d")
        return live([v for v in common.load_history()["videos"] if not niche or v.get("channel") == niche], since)
    backup = ROOT / "out" / "caption-backup"
    done, skipped = 0, []
    for v in todo:
        with tempfile.TemporaryDirectory() as d:
            got = common.run(["gh", "release", "download", v["tag"], "-p", "meta.json", "-p", "script.json", "-D", d, "--clobber"], check=False)
            mp, sp = pathlib.Path(d) / "meta.json", pathlib.Path(d) / "script.json"
            if getattr(got, "returncode", 0) or not mp.exists() or not sp.exists():
                skipped.append(v["id"])
                print(f"SKIP {v['id']}: release has no meta.json/script.json")
                continue
            old = mp.read_text()
            meta = refresh(cfg, json.loads(old), json.loads(sp.read_text()))
            if not a.apply:
                print(f"--- {v['id']} [{v['status']}] {meta['title']}\n{meta['metadata']['instagram']['caption']}\n")
                continue
            backup.mkdir(parents=True, exist_ok=True)
            if not (backup / f"{v['id']}-meta.json").exists():  # keep the first (original) copy
                (backup / f"{v['id']}-meta.json").write_text(old)
            mp.write_text(json.dumps(meta, ensure_ascii=False, indent=1))
            common.run(["gh", "release", "upload", v["tag"], str(mp), "--clobber"])
            print(f"updated {v['tag']} [{v['status']}]")
            done += 1
    print(f"{len(todo)} videos, {done} updated, {len(skipped)} skipped {skipped}" + ("" if a.apply else " (dry run)"))


if __name__ == "__main__":
    main(sys.argv[1:])
