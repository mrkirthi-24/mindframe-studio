"""Rebuild the titles and captions of videos that are already queued, after the channel's caption rules changed.

    python tools/refresh_captions.py --channel kids_stories            # show the new Instagram captions, change nothing
    python tools/refresh_captions.py --channel kids_stories --apply    # upload the new meta.json to each GitHub Release

Needs the render folder out/<id>/ (script.json, plan.json, meta.json) of each queued video, so run it on the Mac that
rendered them. Only meta.json in the release changes; the video, the queue order and data/ are untouched."""

import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from studio import common, metadata  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--channel", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args(argv)
    cfg = common.load_config(a.channel)
    queued = [v for v in common.load_history()["videos"] if v.get("status") == "queued"]
    done = missing = 0
    for v in queued:
        work = ROOT / "out" / v["id"]
        if not all((work / n).exists() for n in ("script.json", "plan.json", "meta.json")):
            print(f"SKIP {v['id']}: no render folder here")
            missing += 1
            continue
        meta = json.loads((work / "meta.json").read_text())
        meta["metadata"] = metadata.build(cfg, json.loads((work / "script.json").read_text()), json.loads((work / "plan.json").read_text()))
        if not a.apply:
            print(f"--- {v['id']} ({v.get('calendar')})\n{meta['metadata']['instagram']['caption']}\n")
            continue
        (work / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1))
        common.run(["gh", "release", "upload", v["tag"], str(work / "meta.json"), "--clobber"])
        print(f"updated {v['tag']}")
        done += 1
    print(f"{len(queued)} queued, {done} updated, {missing} without a render folder" + ("" if a.apply else " (dry run)"))


if __name__ == "__main__":
    main(sys.argv[1:])
