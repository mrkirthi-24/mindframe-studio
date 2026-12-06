"""RENDER: drives engine/scripts/render.mjs. Stills for the judge, frame-range chunks for the render farm (one GitHub job
per chunk, see make-video.yml), then ffmpeg joins the chunks and muxes the mastered sound."""

import json
import math
import os

from .common import ENGINE, log, run

SCRIPT = ENGINE / "scripts" / "render.mjs"


def _node(args, timeout):
    env = dict(os.environ)
    return run(["node", SCRIPT, *args], timeout=timeout, cwd=ENGINE, env=env)


def frames(plan):
    return max(1, round(plan["duration"] * plan["fps"]))


def ranges(cfg, plan):
    """frame ranges for the farm: chunk length by style, capped at render.max_chunks"""
    r = cfg.get("render") or {}
    sec = float(r.get("chunk_seconds_3d" if plan["style"] == "3d" else "chunk_seconds_2d", 30))
    total = frames(plan)
    n = min(int(r.get("max_chunks", 16)), max(1, math.ceil(total / (sec * plan["fps"]))))
    size = math.ceil(total / n)
    return [f"{a}-{min(total, a + size) - 1}" for a in range(0, total, size)]


def stills(plan_path, out_dir, frame_list, scale=0.5, timeout=1800):
    _node(["--plan", plan_path, "--stills", out_dir, "--frames", ",".join(str(f) for f in frame_list), "--scale", str(scale)], timeout)
    return sorted(out_dir.glob("f*.jpg"))


def chunk(cfg, plan_path, rng, out, timeout=None):
    conc = (cfg.get("render") or {}).get("concurrency", 2)
    _node(["--plan", plan_path, "--video", out, "--range", rng, "--concurrency", str(conc)], timeout or 6 * 3600)
    return out


def join(chunk_paths, audio, out, fps):
    """concat video chunks (same codec settings -> stream copy) and mux the soundtrack"""
    lst = out.with_name("chunks.txt")
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in chunk_paths))
    silent = out.with_name("silent.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent])
    run(
        [
            "ffmpeg", "-v", "error", "-y", "-i", silent, "-i", audio,
            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
            "-movflags", "+faststart", "-shortest", out,
        ]
    )
    silent.unlink(missing_ok=True)
    lst.unlink(missing_ok=True)
    log(f"render: joined {len(chunk_paths)} chunks -> {out.name}")
    return out


def sheet(images, out, cols=6):
    """contact sheet of stills (for the judge artifact and for you)"""
    from PIL import Image

    ims = [Image.open(p) for p in images]
    if not ims:
        return None
    w, h = ims[0].size
    tw = 270
    th = int(h * tw / w)
    rows = math.ceil(len(ims) / cols)
    canvas = Image.new("RGB", (tw * min(cols, len(ims)), th * rows), "#14102a")
    for i, im in enumerate(ims):
        canvas.paste(im.resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
    canvas.save(out, quality=85)
    return out


def write_plan(plan, path):
    path.write_text(json.dumps(plan, ensure_ascii=False))
    return path
