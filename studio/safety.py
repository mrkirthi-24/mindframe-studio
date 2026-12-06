"""Mental-health safety gate. Runs on every script (model-written or not) BEFORE any voice or render.
A hard hit = the script is rejected (the writer gets one rewrite, else the offline bank is used). The models are told the
same rules (channels/<niche>/NICHE.md); this is the code check that does not trust them."""

import re

# methods / means / instructions: never allowed in any form
HARD = [
    r"\b(kill|hang|cut|harm|hurt|starve|overdose|od)\s+(yourself|myself|himself|herself|themselves)\b",
    r"\bsuicid\w*\s+(method|note|plan)s?\b",
    r"\b(how to|ways to)\s+(die|end (it|your life|my life))\b",
    r"\b(pills?|razor|blade|rope|noose|bridge|jump(ed|ing)? off)\b.{0,40}\b(die|end|kill|suicid\w*)\b",
    r"\b(stop|quit)\s+(taking\s+)?(your\s+)?(meds|medication|antidepressants?)\b",
    r"\b\d+\s?mg\b",
    r"\b(sertraline|fluoxetine|prozac|zoloft|xanax|lexapro|escitalopram|adderall|lithium|benzodiazepines?)\b",
]
# claims a channel like this must not make
SOFT = [
    (r"\byou (have|probably have|definitely have)\s+(depression|adhd|bipolar|bpd|ocd|ptsd|an anxiety disorder|autism)\b", "diagnoses the viewer"),
    (r"\b(cure[sd]?|fix(es)? your (anxiety|depression)|never feel (sad|anxious) again|100% (works|guaranteed))\b", "promises a cure"),
    (r"\bjust (be|think) positive\b|\bgood vibes only\b", "toxic positivity"),
    (r"\b(studies|research|scientists) (show|prove|found) that \d+ ?%", "unsourced statistic"),
]


def check_text(text):
    """-> (hard_hits, soft_hits) for one string"""
    t = str(text).lower()
    hard = [p for p in HARD if re.search(p, t)]
    soft = [why for p, why in SOFT if re.search(p, t)]
    return hard, soft


def check_script(script):
    """-> list of problems (empty = safe). Any problem blocks the script."""
    problems = []
    parts = [script.get("title", ""), script.get("caption", ""), script.get("question", "")] + [ln.get("text", "") for ln in script.get("lines", [])]
    for i, text in enumerate(parts):
        hard, soft = check_text(text)
        where = ["title", "caption", "question"][i] if i < 3 else f"line {i - 3}"
        problems += [f"{where}: unsafe content ({p[:40]}...)" for p in hard]
        problems += [f"{where}: {w}" for w in soft]
    return problems
