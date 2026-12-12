"""Titles, descriptions and captions per platform from the script + channel settings.

A channel may add a `captions:` block (channels/kids_stories/channel.yaml does) to shape them like its playbook:
a lead line for parents, a prefix on the comment question, a Roman-script search keyword in the YouTube title, its own
YouTube end line (made-for-kids channels have comments off) and a tag cap. Instagram/Facebook can also get a "send this
to ..." line (sends per reach is Instagram's strongest signal for reaching non-followers), a line of Roman-script search
phrases (Instagram search reads captions; hashtags no longer add reach) and their own, smaller tag cap
(social_max_tags). Without the block nothing changes.

`hinglish: true` writes every description and caption in Hinglish (Roman letters, studio/hinglish.py); titles stay as
the script wrote them. `transcript: true` adds the whole story as said in the video under `transcript_label`; on
Instagram (2,200-character cap) the story is cut at a line break if it would not fit."""

from . import hinglish

IG_MAX = 2150
ROMAN_KEYS = ("search_line", "youtube_suffix", "keyword_default")  # already Roman, used in titles/search


def _tags(cfg, script, cap, from_script=None):
    tags = []
    own = list(script.get("hashtags") or [])
    if from_script is not None:
        own = own[:from_script]
    for h in own + list(cfg["channel"].get("hashtags") or []):
        if h.lower() not in [t.lower() for t in tags]:
            tags.append(h)
    return tags[:cap]


def _keyword(cc, script):
    kws = cc.get("keywords") or {}
    for t in script.get("hashtags") or []:
        if t.lstrip("#").lower() in kws:
            return kws[t.lstrip("#").lower()]
    for label, kw in (cc.get("tag_keywords") or {}).items():
        if label in str(script.get("tag", "")):
            return kw
    return cc.get("keyword_default", "")


def build(cfg, script, plan):
    ch = cfg["channel"]
    cc = cfg.get("captions") or {}
    tags = _tags(cfg, script, int(cc.get("max_tags", 8)), cc.get("script_tags"))
    short = plan["duration"] <= 180 and plan["height"] > plan["width"]
    title = " ".join(str(script.get("title", "")).split())[:95]
    caption = script.get("caption") or title
    question = script.get("question") or ""
    help_line = ch.get("help_line") or ""
    story = ""
    if cc.get("hinglish"):
        names = [c.get("name", "") for c in script.get("cast") or []] + list(cc.get("names") or [])
        caption, question, help_line = (hinglish.convert(t, names) for t in (caption, question, help_line))
        cc = {k: hinglish.convert(v, names) if isinstance(v, str) and k not in ROMAN_KEYS else v for k, v in cc.items()}
        if cc.get("transcript"):
            story = hinglish.transcript(script, names)
    elif cc.get("transcript"):
        story = "\n".join(ln.get("text", "") for ln in script.get("lines") or [] if ln.get("text"))
    if story:
        story = f"{cc.get('transcript_label', '')}\n{story}".strip()
    if not cc:
        yt_title = (title + (" #shorts" if short else ""))[:100]
        yt_desc = f"{caption}\n\n{question}\n\n{help_line}\n\n{' '.join(tags)}"
        social = f"{caption}\n\n{question}\n.\n{help_line}\n.\n{' '.join(tags)}"
        fb = social
    else:
        kw = _keyword(cc, script)
        parts = [title, kw, cc.get("youtube_suffix", "")]
        yt_title = " | ".join(p for p in parts if p)
        if short and len(yt_title) + 8 <= 100:
            yt_title += " #shorts"
        yt_title = yt_title[:100]
        prefix = cc.get("question_prefix", "")
        said = prefix.split(":")[0].strip().lower()
        q = (question if said and question.lower().startswith(said) else f"{prefix}{question}") if question else ""
        yt_end = cc.get("youtube_end", q)
        yt_desc = "\n\n".join(p for p in [caption, story, yt_end, help_line, cc.get("youtube_about", ""), " ".join(tags)] if p)

        social_tags = tags[: int(cc.get("social_max_tags", len(tags)))]
        search = cc.get("search_line", "").format(keyword=kw or cc.get("keyword_default", "")).strip(" |")

        def social_for(lead, cap):
            body = f"{lead} {caption}".strip() if lead else caption
            parts = lambda st: [body, q, cc.get("send_line", ""), st, help_line, search, " ".join(social_tags)]  # noqa: E731
            text = "\n\n".join(p for p in parts(story) if p)
            rows = story.split("\n")
            while len(text) > cap and len(rows) > 2:  # drop the story's last lines, never the question or tags
                rows = rows[:-1]
                text = "\n\n".join(p for p in parts("\n".join(rows) + "\n...") if p)
            return text

        social = social_for(cc.get("lead", ""), IG_MAX)
        fb = social_for(cc.get("facebook_lead", cc.get("lead", "")), 5000)
    return {
        "title": title,
        "youtube": {"title": yt_title, "description": yt_desc[:4900], "tags": [t.lstrip("#") for t in tags]},
        "instagram": {"caption": social[:2150]},
        "facebook": {"title": title, "description": fb[:5000]},
        "short": short,
    }
