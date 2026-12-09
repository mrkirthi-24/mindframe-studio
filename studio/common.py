"""Shared helpers: paths, config, logging (secrets redacted), atomic JSON state, shell calls, prompt filling."""

import datetime as dt
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unicodedata

import yaml

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = ROOT / "out"
MODELS = ROOT / "models"
PROMPTS = ROOT / "prompts"
CHANNELS = ROOT / "channels"
ENGINE = ROOT / "engine"
HISTORY = DATA / "history.json"

SECRET_ENV = (
    "FREELLM_API_KEY",
    "FREELLMAPI_KEYS",
    "META_PAGE_TOKEN",
    "IG_USER_ID",
    "FB_PAGE_ID",
    "YT_CLIENT_ID",
    "YT_CLIENT_SECRET",
    "YT_REFRESH_TOKEN",
    "GH_TOKEN",
    "GITHUB_TOKEN",
)


def redact(text):
    text = str(text)
    for name in SECRET_ENV:
        val = os.environ.get(name, "").strip()
        if len(val) >= 6:
            text = text.replace(val, "***")
    return text


def log(msg, level="INFO"):
    line = f"[{dt.datetime.now():%H:%M:%S}] {level:<5} {redact(msg)}"
    print(line, flush=True)
    if level in ("WARN", "ERROR") and os.environ.get("GITHUB_ACTIONS"):
        print(f"::{'warning' if level == 'WARN' else 'error'}::{redact(msg)[:900]}", flush=True)


def _merge(base, over):
    """deep merge: dicts merge key by key, anything else (lists too) is replaced"""
    out = dict(base)
    for k, v in (over or {}).items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load_config(channel=None):
    """config.yaml, plus channels/<channel>/channel.yaml on top when a channel is named (argument or CHANNEL env):
    one repo can run several pages (mental health, kids' stories) that share the engine, schedule and voices."""
    from . import config_check

    cfg = yaml.safe_load((ROOT / "config.yaml").read_text(encoding="utf-8"))
    channel = channel or os.environ.get("CHANNEL", "").strip()
    if channel:
        extra = CHANNELS / channel / "channel.yaml"
        if not extra.exists():
            raise SystemExit(f"unknown channel {channel!r}: {extra} is missing")
        cfg = _merge(cfg, yaml.safe_load(extra.read_text(encoding="utf-8")) or {})
        cfg["channel"]["niche"] = channel
    config_check.validate(cfg)
    return cfg


def env(name, required=False):
    val = os.environ.get(name, "").strip()
    if required and not val:
        sys.exit(f"Missing secret/env var: {name}. Add it in GitHub > Settings > Secrets and variables > Actions (see SETUP.md).")
    return val


def run(cmd, check=True, capture=False, timeout=None, **kw):
    short = " ".join(str(c) if len(str(c)) < 120 else str(c)[:60] + "..." for c in cmd)
    log(f"$ {short}")
    try:
        res = subprocess.run([str(c) for c in cmd], check=False, text=True, capture_output=capture, timeout=timeout, **kw)
    except subprocess.TimeoutExpired as e:
        raise RuntimeError(f"Command timed out after {timeout}s: {short}") from e
    if check and res.returncode != 0:
        if capture:
            print(redact((res.stdout or "")[-4000:]), redact((res.stderr or "")[-4000:]))
        raise RuntimeError(f"Command failed ({res.returncode}): {short}")
    return res


def ffprobe(path):
    res = run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", path], capture=True)
    return json.loads(res.stdout)


def duration_of(path):
    return float(ffprobe(path)["format"]["duration"])


def slugify(text, n=40):
    s = re.sub(r"[^a-z0-9]+", "-", unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower()).strip("-")
    return s[:n].strip("-") or "video"


def stable_seed(*parts, mod=1_000_000):
    h = hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()
    return int(h[:12], 16) % mod


def read_json(path, default):
    path = pathlib.Path(path)
    if not path.exists():
        return default
    text = path.read_text(encoding="utf-8").strip()
    return json.loads(text) if text else default


def write_json(path, obj):
    """temp file + rename: a crash never leaves a half-written state file"""
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def load_history():
    h = read_json(HISTORY, {"videos": []})
    h.setdefault("videos", [])
    return h


def save_history(h):
    write_json(HISTORY, h)


def niche_dir(cfg):
    return CHANNELS / cfg["channel"]["niche"]


def language(cfg):
    """the language every video is written and voiced in: en | hi"""
    return str(cfg["channel"].get("language", "en")).lower()


def channel_cast(cfg):
    """recurring characters (channels/<niche>/cast.json): id -> entry with a fixed look and voice"""
    data = read_json(niche_dir(cfg) / "cast.json", {"cast": []})
    return {c["id"]: c for c in data.get("cast", []) if isinstance(c, dict) and c.get("id")}


def prompt(name, cfg=None):
    """prompts/<name>, or channels/<niche>/prompts/<name> when that channel has its own version"""
    if cfg is not None:
        own = niche_dir(cfg) / "prompts" / name
        if own.exists():
            return own.read_text(encoding="utf-8")
    return (PROMPTS / name).read_text(encoding="utf-8")


def fill(template, **values):
    """replace {name} placeholders only (prompts contain JSON braces, so str.format cannot be used)"""
    for k, v in values.items():
        template = template.replace("{" + k + "}", str(v))
    left = re.findall(r"\{([a-z_]+)\}", template)
    if left:
        raise ValueError(f"prompt placeholders not filled: {sorted(set(left))}")
    return template


# splits on spaces and punctuation only, so Hindi (Devanagari vowel signs are not \w) keeps whole words
_SPLIT = re.compile(r"[\s.,!?;:\"“”‘’()\[\]{}<>/\\|*_~`@#$%^&+=…—–\-\u0964\u0965]+")


def words_of(text):
    return [w.strip("'") for w in _SPLIT.split(str(text).lower()) if w.strip("'")]


def similarity(a, b):
    """token Jaccard: cheap 'is this the same topic' check"""
    sa, sb = set(words_of(a)) - STOP, set(words_of(b)) - STOP
    if not sa or not sb:
        return 0.0
    return len(sa & sb) / len(sa | sb)


STOP = set("a an the and or but of to in on for with is are was were be your you i my me it this that how why what when do does can".split()) | set(
    "के का की में है हैं और को से पर भी तो यह ये वो वह ना नहीं एक हो था थी थे क्या क्यों कैसे तुम तुम्हें मैं मुझे हम".split()
)
