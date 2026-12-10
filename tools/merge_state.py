"""git merge driver for data/*.json (Make and Post can save state at the same moment): merges instead of conflicting.
history.json: union of videos by id; per video the furthest status wins (held < queued < scheduled < posting <
published < dropped) and per-platform results are combined.
freellm_usage.json: per month, the larger counters win. Anything else: keep ours.
Registered by tools/save_state.sh; .gitattributes maps data/*.json to it."""

import json
import sys

RANK = {"held": -1, "queued": 0, "scheduled": 1, "posting": 2, "published": 3, "dropped": 4}


def merge_history(a, b):
    by = {v["id"]: v for v in a.get("videos", [])}
    order = [v["id"] for v in a.get("videos", [])]
    for v in b.get("videos", []):
        if v["id"] not in by:
            by[v["id"]] = v
            order.append(v["id"])
            continue
        mine = by[v["id"]]
        if RANK.get(v.get("status"), 0) > RANK.get(mine.get("status"), 0):
            mine["status"] = v["status"]
        mine.setdefault("slot", v.get("slot"))
        posted = mine.setdefault("posted", {})
        for k, r in (v.get("posted") or {}).items():
            if r.get("id") or k not in posted:
                posted[k] = r
    return {**a, "videos": [by[i] for i in order]}


def merge_usage(a, b):
    out = dict(a)
    for month, m in b.items():
        if month not in out:
            out[month] = m
            continue
        for k in ("calls", "prompt_tokens", "completion_tokens"):
            out[month][k] = max(out[month].get(k, 0), m.get(k, 0))
    return out


def main(base, ours, theirs):
    a = json.load(open(ours))
    b = json.load(open(theirs))
    if isinstance(a, dict) and "videos" in a:
        res = merge_history(a, b)
    elif isinstance(a, dict) and all(len(k) == 7 and k[4] == "-" for k in a):
        res = merge_usage(a, b)
    else:
        res = a
    with open(ours, "w") as f:
        f.write(json.dumps(res, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:4])
