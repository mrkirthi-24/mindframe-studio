"""Titles, descriptions and captions per platform from the script + channel settings.

A channel may add a `captions:` block (channels/kids_stories/channel.yaml does) to shape them like its playbook:
a lead line for parents, a prefix on the comment question, a Roman-script search keyword in the YouTube title, its own
YouTube end line (made-for-kids channels have comments off) and a tag cap. Instagram/Facebook can also get a "send this
to ..." line (sends per reach is Instagram's strongest signal for reaching non-followers), a line of Roman-script search
phrases (Instagram search reads captions; hashtags no longer add reach) and their own, smaller tag cap
(social_max_tags). Without the block nothing changes."""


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
        q = f"{cc.get('question_prefix', '')}{question}" if question else ""
        yt_end = cc.get("youtube_end", q)
        yt_desc = "\n\n".join(p for p in [caption, yt_end, help_line, cc.get("youtube_about", ""), " ".join(tags)] if p)

        social_tags = tags[: int(cc.get("social_max_tags", len(tags)))]
        search = cc.get("search_line", "").format(keyword=kw or cc.get("keyword_default", "")).strip(" |")

        def social_for(lead):
            body = f"{lead} {caption}".strip() if lead else caption
            return "\n\n".join(p for p in [body, q, cc.get("send_line", ""), help_line, search, " ".join(social_tags)] if p)

        social = social_for(cc.get("lead", ""))
        fb = social_for(cc.get("facebook_lead", cc.get("lead", "")))
    return {
        "title": title,
        "youtube": {"title": yt_title, "description": yt_desc[:4900], "tags": [t.lstrip("#") for t in tags]},
        "instagram": {"caption": social[:2150]},
        "facebook": {"title": title, "description": fb[:5000]},
        "short": short,
    }
