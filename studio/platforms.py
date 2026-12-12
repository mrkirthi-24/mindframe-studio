"""Uploaders: YouTube Data API v3, Instagram Graph API (Reels, resumable upload) and Facebook Page videos / Reels.
Each returns a dict {id, url}. Each raises PlatformError with a human message (token expired, quota ...)."""

import datetime
import json
import os
import time

import requests

from .common import env, log

GRAPH_VER = "v26.0"
GRAPH = f"https://graph.facebook.com/{GRAPH_VER}"


class PlatformError(RuntimeError):
    pass


class QuotaError(PlatformError):
    pass


# ---------------- YouTube ----------------
def youtube_ready():
    return all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))


def youtube(video, meta, cfg, publish_at=None):
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    yc = cfg["platforms"]["youtube"]
    creds = Credentials(
        None,
        refresh_token=env("YT_REFRESH_TOKEN", True),
        client_id=env("YT_CLIENT_ID", True),
        client_secret=env("YT_CLIENT_SECRET", True),
        token_uri="https://oauth2.googleapis.com/token",
        scopes=["https://www.googleapis.com/auth/youtube.upload"],
    )
    yt = build("youtube", "v3", credentials=creds, cache_discovery=False)
    m = meta["metadata"]["youtube"]
    body = {
        "snippet": {"title": m["title"], "description": m["description"], "tags": m["tags"], "categoryId": str(yc.get("category_id", "27"))},
        "status": {
            "privacyStatus": yc.get("privacy", "public"),
            "selfDeclaredMadeForKids": bool(yc.get("made_for_kids", False)),
            "containsSyntheticMedia": bool(yc.get("synthetic_media", False)),
        },
    }
    if publish_at:  # private now, public at publish_at (an API project before Google's audit stays private)
        body["status"]["privacyStatus"] = "private"
        body["status"]["publishAt"] = publish_at.astimezone(datetime.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    if yc.get("language"):  # e.g. "hi": tells YouTube the title and voice are Hindi, for Hindi search and viewers
        body["snippet"]["defaultLanguage"] = body["snippet"]["defaultAudioLanguage"] = yc["language"]
    try:
        req = yt.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(str(video), chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/mp4"))
        res = None
        while res is None:
            _, res = req.next_chunk()
    except HttpError as e:
        msg = str(e)
        if "uploadLimitExceeded" in msg or "quotaExceeded" in msg:
            raise QuotaError(f"YouTube: {'daily upload limit' if 'uploadLimit' in msg else 'API quota'} reached; try again in 24 h") from None
        if "invalid_grant" in msg:
            raise PlatformError("YouTube: refresh token expired/revoked — run tools/youtube_auth.py again (SETUP.md)") from None
        raise PlatformError(f"YouTube upload failed: {msg[:300]}") from None
    vid = res["id"]
    thumb = video.with_name("thumb.jpg")
    if thumb.exists() and not meta["metadata"].get("short"):
        try:
            yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(str(thumb))).execute()
        except HttpError as e:  # needs a verified channel; not fatal
            log(f"YouTube thumbnail not set: {str(e)[:150]}", "WARN")
    return {"id": vid, "url": f"https://youtu.be/{vid}"}


# ---------------- Meta (Instagram + Facebook) ----------------
def meta_token():
    return env("META_PAGE_TOKEN", True)


def _check(r, what):
    try:
        data = r.json()
    except ValueError:
        data = {"error": {"message": r.text[:300]}}
    if r.status_code >= 400 or "error" in data:
        err = data.get("error", {})
        msg = err.get("message", str(data))[:400]
        hint = ""
        if err.get("code") == 190 or "expired" in msg.lower():
            hint = " — the Page token expired: run tools/meta_tokens.py and update META_PAGE_TOKEN (SETUP.md)"
        if err.get("code") in (4, 9, 17, 32, 613) or "limit" in msg.lower():
            raise QuotaError(f"{what}: rate limit ({msg})")
        raise PlatformError(f"{what} failed ({r.status_code}): {msg}{hint}")
    return data


def instagram_ready():
    return bool(os.environ.get("META_PAGE_TOKEN") and os.environ.get("IG_USER_ID"))


IG_UPLOAD_TRIES = 3  # rupload sometimes answers 400 ProcessingFailedError and then accepts the same bytes on a resend
IG_RETRY_WAIT = 20


def _ig_container(ig, token, caption, share, ai=False, **extra):
    """ai: Meta's "AI info" self-disclosure (is_ai_generated, Instagram API changelog 2026-06-22). If Meta refuses the
    container with the label, it is made again without it so the post still goes out, and the run log says so."""
    data = {"media_type": "REELS", "caption": caption, "share_to_feed": share, "access_token": token, **extra}
    if ai:
        try:
            return _check(requests.post(f"{GRAPH}/{ig}/media", data={**data, "is_ai_generated": "true"}, timeout=60), "Instagram container")["id"]
        except QuotaError:
            raise
        except PlatformError as e:
            log(f"Instagram refused the AI label, posting without it: {e}", "WARN")
    return _check(requests.post(f"{GRAPH}/{ig}/media", data=data, timeout=60), "Instagram container")["id"]


def _ig_rupload(video, cid, token):
    """send the file to a resumable container; True once Meta accepts it"""
    size = video.stat().st_size
    err = None
    for i in range(IG_UPLOAD_TRIES):
        if i:
            time.sleep(IG_RETRY_WAIT)
        with open(video, "rb") as f:
            r = requests.post(
                f"https://rupload.facebook.com/ig-api-upload/{GRAPH_VER}/{cid}",
                headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size)},
                data=f,
                timeout=900,
            )
        try:
            _check(r, "Instagram upload")
            return True
        except QuotaError:
            raise
        except PlatformError as e:
            err = e
            log(f"{e} (try {i + 1}/{IG_UPLOAD_TRIES})", "WARN")
    log(f"Instagram upload gave up: {err}", "WARN")
    return False


def _ig_wait(cid, token):
    for _ in range(90):  # up to ~15 min of processing
        st = _check(requests.get(f"{GRAPH}/{cid}", params={"fields": "status_code,status", "access_token": token}, timeout=60), "Instagram status")
        code = st.get("status_code")
        if code == "FINISHED":
            return
        if code in ("ERROR", "EXPIRED"):
            raise PlatformError(f"Instagram processing failed: {st.get('status')}")
        time.sleep(10)
    raise PlatformError("Instagram processing took longer than 15 min")


def instagram(video, meta, cfg):
    """resumable upload of the file; if Meta keeps refusing the bytes, a new container that lets Instagram fetch the
    video itself from its public GitHub Release URL (meta["public_url"], set by publish.py)"""
    token, ig = meta_token(), env("IG_USER_ID", True)
    caption = meta["metadata"]["instagram"]["caption"]
    share = "true" if cfg["platforms"]["instagram"].get("share_to_feed", True) else "false"
    ai = bool(cfg["platforms"]["instagram"].get("ai_label", False))
    cid = _ig_container(ig, token, caption, share, ai, upload_type="resumable")
    if not _ig_rupload(video, cid, token):
        url = meta.get("public_url")
        if not url:
            raise PlatformError("Instagram upload failed and the video has no public URL to fall back on")
        try:  # GitHub answers with a redirect to a signed blob URL (valid ~1 h): hand Instagram the final address
            url = requests.head(url, allow_redirects=True, timeout=60).url
        except requests.RequestException:
            pass
        log("Instagram: letting Instagram fetch the video from its public release URL")
        cid = _ig_container(ig, token, caption, share, ai, video_url=url)
    _ig_wait(cid, token)
    pub = _check(requests.post(f"{GRAPH}/{ig}/media_publish", data={"creation_id": cid, "access_token": token}, timeout=120), "Instagram publish")
    link, info = "", {}
    try:
        fields = "permalink,is_ai_generated" if ai else "permalink"
        info = requests.get(f"{GRAPH}/{pub['id']}", params={"fields": fields, "access_token": token}, timeout=60).json()
        link = info.get("permalink", "")
    except (requests.RequestException, ValueError):
        pass
    if ai and info.get("is_ai_generated") is not True:
        log(f"Instagram: AI label asked for but the post reads back is_ai_generated={info.get('is_ai_generated')!r}", "WARN")
    return {"id": pub["id"], "url": link}


def facebook_ready():
    return bool(os.environ.get("META_PAGE_TOKEN") and os.environ.get("FB_PAGE_ID"))


def facebook(video, meta, cfg, publish_at=None):
    token, page = meta_token(), env("FB_PAGE_ID", True)
    m = meta["metadata"]["facebook"]
    reel = meta["seconds"] <= float(cfg["platforms"]["facebook"].get("reels_max_seconds", 90)) and meta["metadata"].get("short")
    if reel:
        start = _check(requests.post(f"{GRAPH}/{page}/video_reels", data={"upload_phase": "start", "access_token": token}, timeout=60), "Facebook reel start")
        vid = start["video_id"]
        with open(video, "rb") as f:
            r = requests.post(
                f"https://rupload.facebook.com/video-upload/{GRAPH_VER}/{vid}",
                headers={"Authorization": f"OAuth {token}", "offset": "0", "file_size": str(video.stat().st_size)},
                data=f,
                timeout=900,
            )
        _check(r, "Facebook reel upload")
        data = {"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED", "description": m["description"], "access_token": token}
        if publish_at:
            data.update(video_state="SCHEDULED", scheduled_publish_time=str(int(publish_at.timestamp())))
        _check(requests.post(f"{GRAPH}/{page}/video_reels", data=data, timeout=120), "Facebook reel publish")
        return {"id": vid, "url": f"https://www.facebook.com/reel/{vid}"}
    with open(video, "rb") as f:
        r = requests.post(
            f"https://graph-video.facebook.com/{GRAPH_VER}/{page}/videos",
            data={"title": m["title"], "description": m["description"], "access_token": token,
                  **({"published": "false", "scheduled_publish_time": str(int(publish_at.timestamp()))} if publish_at else {})},
            files={"source": (video.name, f, "video/mp4")},
            timeout=1800,
        )
    res = _check(r, "Facebook video upload")
    return {"id": res["id"], "url": f"https://www.facebook.com/{page}/videos/{res['id']}"}


READY = {"youtube": youtube_ready, "instagram": instagram_ready, "facebook": facebook_ready}
UPLOAD = {"youtube": youtube, "instagram": instagram, "facebook": facebook}
SCHEDULES = ("youtube", "facebook")  # can hold an upload until a set time (Instagram's API cannot)


def summary():
    return json.dumps({k: f() for k, f in READY.items()})
