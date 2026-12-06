"""Free-model client. FreeLLMAPI (github.com/tashfeenahmed/freellmapi) runs INSIDE each GitHub job (tools/start_freellmapi.sh)
and exposes one OpenAI-style endpoint that fails over between your free provider keys (Gemini AI Studio, Groq,
OpenRouter :free, NVIDIA ...). Nothing here can reach a paid API.

Roles: writer (ideas + script), critic (scores the script), director (shot plan), judge (looks at stills; vision).
Each video ranks the ready models per role by config.yaml freellm.roles.<role>.prefer and rotates the top few by the
video's seed, so videos get variety and the critic is never the writer's model.

Safety layers: per-video request cap, monthly token cap counted in data/freellm_usage.json (the container is new every
run, so the ledger lives in the repo). No model at all = the offline script bank + the automatic director.

Check the keys without making a video:  python -m studio.llm --check
"""

import base64
import datetime as dt
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

from . import common
from .common import log

RETRY = (408, 429, 500, 502, 503, 504)
ROLES = ("writer", "critic", "director", "judge")
FALLBACK = ["auto:smart", "auto"]


class LLMUnavailable(RuntimeError):
    pass


def settings(cfg):
    f = dict(cfg.get("freellm") or {})
    f["base_url"] = os.environ.get("FREELLM_BASE_URL", "").rstrip("/")
    f["key"] = os.environ.get("FREELLM_API_KEY", "")
    return f


def configured(cfg):
    f = settings(cfg)
    return bool(f["base_url"] and f["key"])


def ledger_path():
    return common.DATA / "freellm_usage.json"


def month_usage():
    return common.read_json(ledger_path(), {}).get(dt.datetime.now(dt.UTC).strftime("%Y-%m"), {})


def _record(routed, usage):
    data = common.read_json(ledger_path(), {})
    m = data.setdefault(dt.datetime.now(dt.UTC).strftime("%Y-%m"), {"calls": 0, "prompt_tokens": 0, "completion_tokens": 0, "by_model": {}})
    m["calls"] += 1
    m["prompt_tokens"] += int(usage.get("prompt_tokens") or 0)
    m["completion_tokens"] += int(usage.get("completion_tokens") or 0)
    m["by_model"][routed] = m["by_model"].get(routed, 0) + 1
    for old in sorted(data)[:-6]:
        data.pop(old)
    common.write_json(ledger_path(), data)


def _http(f, path, body=None, timeout=60):
    req = urllib.request.Request(
        f["base_url"] + path,
        data=json.dumps(body).encode() if body is not None else None,
        method="POST" if body is not None else "GET",
        headers={"Content-Type": "application/json", "Authorization": "Bearer " + f["key"]},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read()), r.headers.get("X-Routed-Via")


def rank(ready, prefer, seed, top=3):
    lowered = [(m, m.lower()) for m in ready]
    ranked, seen = [], set()
    for p in prefer:
        for m, ml in lowered:
            if p.lower() in ml and m not in seen:
                ranked.append(m)
                seen.add(m)
    rest = [m for m in ready if m not in seen and not any(x in m.lower() for x in ("embed", "whisper", "tts", "guard", "rerank"))]
    head = ranked[:top]
    if head:
        k = seed % len(head)
        head = head[k:] + head[:k]
    return head + ranked[top:] + rest


class Session:
    """one video's model plan: rotated candidates per role, request budget, log of who answered what"""

    def __init__(self, cfg, seed):
        self.cfg = cfg
        self.f = settings(cfg)
        self.seed = int(seed)
        self.used = {}
        self.gone = set()
        if not configured(cfg):
            raise LLMUnavailable("FREELLM_BASE_URL / FREELLM_API_KEY not set (FreeLLMAPI not started: no FREELLMAPI_KEYS secret?)")
        cap = int(self.f.get("monthly_token_cap", 40_000_000))
        m = month_usage()
        if int(m.get("prompt_tokens", 0)) + int(m.get("completion_tokens", 0)) >= cap:
            raise LLMUnavailable("monthly token cap reached (freellm.monthly_token_cap)")
        self.left = int(self.f.get("max_calls_per_video", 40))
        try:
            data, _ = _http(self.f, "/models?available=true")
            ready = [m.get("id") for m in data.get("data", []) if m.get("id")]
        except (urllib.error.URLError, TimeoutError, ValueError) as e:
            raise LLMUnavailable(f"FreeLLMAPI not reachable: {e}") from None
        if not ready:
            raise LLMUnavailable("FreeLLMAPI has no ready model (every key rejected or used up)")
        roles = self.f.get("roles") or {}
        self.candidates = {}
        for i, role in enumerate(ROLES):
            rc = roles.get(role) or {}
            prefer = rc.get("prefer") or (["gemini"] if role == "judge" else [])
            order = rank(ready, prefer, self.seed + i * 7, int(rc.get("rotate_top", 3)))
            if role == "judge":  # never send images to a model not known to see
                order = [m for m in order if "gemini" in m.lower() or any(p.lower() in m.lower() for p in prefer)]
            self.candidates[role] = order + ([] if role == "judge" else FALLBACK)
        w = self.candidates["writer"][:1]
        c = self.candidates["critic"]
        if w and c and c[0] == w[0]:
            self.candidates["critic"] = c[1:2] + c[:1] + c[2:]
        log("models: " + "; ".join(f"{r}={self.candidates[r][:3]}" for r in ROLES))

    def chat(self, role, messages, json_mode=True, max_tokens=None):
        rc = (self.f.get("roles") or {}).get(role) or {}
        errors = []
        for model in [m for m in self.candidates.get(role, []) if m not in self.gone]:
            jm = json_mode
            for attempt in range(2):
                if self.left <= 0:
                    raise LLMUnavailable("per-video request cap reached (freellm.max_calls_per_video)")
                self.left -= 1
                body = {
                    "model": model,
                    "messages": messages,
                    "temperature": float(rc.get("temperature", 0.7)),
                    "max_tokens": int(max_tokens or rc.get("max_tokens") or self.f.get("max_tokens", 8000)),
                }
                if jm:
                    body["response_format"] = {"type": "json_object"}
                try:
                    data, routed = _http(self.f, "/chat/completions", body, timeout=int(self.f.get("timeout_seconds", 240)))
                    text = data["choices"][0]["message"].get("content") or ""
                    usage = data.get("usage") or {}
                    routed = routed or model
                    _record(routed, usage)
                    if not text.strip():
                        raise ValueError("empty reply")
                    self.used.setdefault(role, []).append(routed)
                    log(f"{role}: {model} -> {routed} (in {usage.get('prompt_tokens', '?')}, out {usage.get('completion_tokens', '?')})")
                    return text
                except urllib.error.HTTPError as e:
                    detail = e.read()[:300].decode("utf-8", "replace")
                    if e.code == 400 and jm and "response_format" in detail:
                        jm = False
                        continue
                    errors.append(f"{model}: HTTP {e.code} {detail[:120]}")
                    if e.code in (401, 403):
                        raise LLMUnavailable(f"FreeLLMAPI refused the key (HTTP {e.code})") from None
                    if e.code == 404:
                        self.gone.add(model)
                    if e.code not in RETRY or "quota" in detail.lower():
                        break
                except (urllib.error.URLError, TimeoutError, KeyError, IndexError, ValueError) as e:
                    errors.append(f"{model}: {e!r}"[:200])
                time.sleep(4 * (attempt + 1))
            log(f"{role}: {model} failed ({errors[-1] if errors else '?'}), next model", "WARN")
        raise LLMUnavailable(f"every {role} model failed: " + " | ".join(errors[-4:]))

    def json(self, role, system, user, images=None, max_tokens=None):
        """ask for ONE JSON object; an invalid reply is asked again once with the parse error"""
        content = (
            user
            if not images
            else [{"type": "text", "text": user}]
            + [{"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode()}} for p in images]
        )
        messages = [{"role": "system", "content": system}, {"role": "user", "content": content}]
        last = None
        for _ in range(2):
            text = self.chat(role, messages, max_tokens=max_tokens)
            try:
                return extract_json(text)
            except (ValueError, json.JSONDecodeError) as e:
                last = e
                log(f"{role}: reply was not valid JSON ({str(e)[:100]}), asking again", "WARN")
                messages = messages + [
                    {"role": "assistant", "content": text[:4000]},
                    {"role": "user", "content": f"That was not one valid JSON object ({e}). Reply with ONLY the JSON object."},
                ]
        raise LLMUnavailable(f"{role}: no valid JSON after 2 tries: {last}")


def extract_json(text):
    """first complete top-level JSON object in a reply, after dropping <think> blocks and ``` fences"""
    text = re.sub(r"<think>.*?</think>", "", text or "", flags=re.DOTALL)
    text = re.sub(r"```(?:json)?", "", text)
    start = text.find("{")
    if start < 0:
        raise ValueError("reply has no JSON object")
    depth, in_str, esc = 0, False, False
    for i in range(start, len(text)):
        c = text[i]
        if in_str:
            if esc:
                esc = False
            elif c == "\\":
                esc = True
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return json.loads(text[start : i + 1])
    raise ValueError("JSON object in the reply is cut off (raise freellm.max_tokens?)")


def session_or_none(cfg, seed):
    try:
        return Session(cfg, seed)
    except LLMUnavailable as e:
        log(f"free models unavailable ({e}): offline script bank + automatic director", "WARN")
        return None


if __name__ == "__main__":
    if "--check" in sys.argv:
        cfg = common.load_config()
        try:
            s = Session(cfg, seed=int(time.time()) % 1000)
            for role in ("writer", "director"):
                ok = s.json(role, "Reply with JSON only.", 'Reply with exactly this JSON: {"ok": true}').get("ok")
                log(f"{role}: {'OK' if ok is True else 'answered, but not the expected JSON'}")
            log(f"judge (vision) candidates: {s.candidates.get('judge', [])[:4] or 'none — add a Google AI Studio key'}")
        except LLMUnavailable as e:
            sys.exit(f"FreeLLMAPI check failed: {e}")
