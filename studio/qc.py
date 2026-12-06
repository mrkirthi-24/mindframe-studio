"""QC: the finished file must match the plan before it can be queued (duration, size, audio, loudness, no black)."""

import re

from .common import ffprobe, log, run


def check(path, plan):
    probs = []
    info = ffprobe(path)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"]["duration"])
    if not v:
        return ["no video stream"]
    if (int(v["width"]), int(v["height"])) != (plan["width"], plan["height"]):
        probs.append(f"size {v['width']}x{v['height']} != {plan['width']}x{plan['height']}")
    if abs(dur - plan["duration"]) > 0.6:
        probs.append(f"duration {dur:.2f} s != plan {plan['duration']:.2f} s")
    if dur > 299:
        probs.append("longer than 5 minutes")
    if not a:
        probs.append("no audio stream")
    else:
        res = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128", "-f", "null", "-"], capture=True, check=False)
        m = re.findall(r"I:\s+(-?[\d.]+) LUFS", res.stderr or "")
        if m:
            lufs = float(m[-1])
            if not -17.5 <= lufs <= -11:
                probs.append(f"loudness {lufs} LUFS (want about -14)")
    res = run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-vf", "blackdetect=d=1.5:pix_th=0.06", "-an", "-f", "null", "-"], capture=True, check=False)
    if "black_start" in (res.stderr or ""):
        probs.append("a black stretch longer than 1.5 s")
    log(f"qc: {'OK' if not probs else probs}")
    return probs
