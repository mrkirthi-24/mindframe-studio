"""Queue videos that were rendered on this Mac (out/<id>/) for posting, in the order given, without rendering again.

    python tools/queue_videos.py --channel kids_stories out/20261209-0546-kahani out/20261209-0549-kahani ...
    python tools/queue_videos.py --channel kids_stories --dry-run out/...        # check only, change nothing
    python tools/queue_videos.py --channel kids_stories --drop-queued out/...    # first take any other queued videos
                                                                                  # off the queue (status "dropped")
    python tools/queue_videos.py --channel kids_stories --series "Birbal Files S1" \
        --calendar "2026-12-10 20:00,2026-12-11 20:00" out/A out/B   # a story in parts: each in its own slot (a time
                                                                      # off the daily ones: schedule.extra_slots)
    python tools/queue_videos.py --channel kids_stories --series "Birbal Files S1" --calendar "2026-12-15 20:00" \
        --vote-on <id of the video that asks> --vote-words "सज़ा,saza" out/A   # held until it wins a comment vote
                                                                              # (studio/vote.py); one call per choice

For each folder: final.mp4, meta.json, script.json and plan.json must exist, the voice must be one of --voices
(default gemini, the owner's pick), and QC must pass. The captions are rebuilt with the channel's current rules, the
video becomes a GitHub Release (the queue) and a "queued" entry in data/history.json. Commit data/ afterwards
(tools/save_state.sh) so the Post workflow sees it."""

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from studio import common, metadata, produce, qc  # noqa: E402


def check(cfg, work, voices):
    probs = [f"missing {n}" for n in ("final.mp4", "meta.json", "script.json", "plan.json") if not (work / n).exists()]
    if probs:
        return probs, None, None
    meta = json.loads((work / "meta.json").read_text())
    script = json.loads((work / "script.json").read_text())
    plan = json.loads((work / "plan.json").read_text())
    if meta.get("voice") not in voices:
        probs.append(f"voice {meta.get('voice')!r} is not one of {sorted(voices)}")
    probs += qc.check(work / "final.mp4", plan)
    meta["metadata"] = metadata.build(cfg, script, plan)
    meta["test"] = False
    return probs, meta, script


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("folders", nargs="+")
    ap.add_argument("--channel", required=True)
    ap.add_argument("--voices", default="gemini", help="comma list of voice engines allowed (meta.json 'voice')")
    ap.add_argument("--drop-queued", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--calendar", default="", help="comma list of calendar slot keys ('2026-12-22 10:00'), one per folder, in order; empty entries = none")
    ap.add_argument("--series", default="", help="these videos are parts of one story (cliffhangers): kept out of the weekly compilation")
    ap.add_argument("--vote-on", default="", help="hold this video for a comment vote on that posted video id (studio/vote.py); needs --calendar")
    ap.add_argument("--vote-words", default="", help="with --vote-on: comma list of words that vote for this video")
    ap.add_argument("--vote-tie", action="store_true", help="with --vote-on: this video wins a tie, and a vote whose comments cannot be read")
    ap.add_argument("--vote-hours", type=float, default=24, help="with --vote-on: count comments this long after the asking video's slot")
    a = ap.parse_args(argv)
    cfg = common.load_config(a.channel)
    voices = set(a.voices.split(","))
    h = common.load_history()
    known = {v["id"] for v in h["videos"]}
    vote = None
    if a.vote_on:
        words = [w.strip() for w in a.vote_words.split(",") if w.strip()]
        if a.vote_on not in known:
            sys.exit(f"--vote-on: {a.vote_on} is not in data/history.json")
        if not words or len(a.folders) != 1 or not a.calendar.strip():
            sys.exit("--vote-on: one folder per call, with --vote-words and --calendar (the slot the winner posts in)")
        vote = {"on": a.vote_on, "words": words, "hours": a.vote_hours, **({"tie": True} if a.vote_tie else {})}
    jobs, bad = [], 0
    for f in a.folders:
        work = pathlib.Path(f).resolve()
        probs, meta, script = check(cfg, work, voices)
        if work.name in known:
            probs.append("already in data/history.json")
        print(f"{'OK  ' if not probs else 'FAIL'} {work.name}  {meta and meta['metadata']['youtube']['title']}  {'; '.join(probs)}")
        bad += bool(probs)
        jobs.append((work, meta, script))
    if bad:
        sys.exit(f"{bad} folder(s) failed: nothing queued")
    if a.dry_run:
        print("dry run: nothing changed")
        return
    if a.drop_queued:
        for v in h["videos"]:
            if v.get("status") == "queued":
                v["status"] = "dropped"
                print(f"dropped from the queue: {v['id']} {v.get('title')}")
        common.save_history(h)
    keys = a.calendar.split(",") if a.calendar else [""] * len(jobs)
    if len(keys) != len(jobs):
        sys.exit(f"--calendar has {len(keys)} entries for {len(jobs)} folders")
    for (work, meta, script), key in zip(jobs, keys):
        (work / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
        tag = produce.release(work.name, work, meta)
        produce.queue(cfg, work.name, tag, meta, script, calendar=key.strip() or None, series=a.series.strip() or None, vote=vote)
        print(f"{'held for the vote' if vote else 'queued'} {tag}")


if __name__ == "__main__":
    main(sys.argv[1:])
