"""Titles, descriptions and captions per platform from the script + channel settings."""


def build(cfg, script, plan):
    ch = cfg["channel"]
    tags = []
    for h in list(script.get("hashtags") or []) + list(ch.get("hashtags") or []):
        if h.lower() not in [t.lower() for t in tags]:
            tags.append(h)
    tags = tags[:8]
    short = plan["duration"] <= 180 and plan["height"] > plan["width"]
    title = " ".join(str(script.get("title", "")).split())[:95]
    caption = script.get("caption") or title
    question = script.get("question") or ""
    help_line = ch["help_line"]
    yt_title = (title + (" #shorts" if short else ""))[:100]
    yt_desc = f"{caption}\n\n{question}\n\n{help_line}\n\n{' '.join(tags)}"
    social = f"{caption}\n\n{question}\n.\n{help_line}\n.\n{' '.join(tags)}"
    return {
        "title": title,
        "youtube": {"title": yt_title, "description": yt_desc[:4900], "tags": [t.lstrip("#") for t in tags]},
        "instagram": {"caption": social[:2150]},
        "facebook": {"title": title, "description": social[:5000]},
        "short": short,
    }
