import datetime as dt
import json
import random

import pytest

from studio import common, compiler, director, llm, render, safety, schedule, writer


@pytest.fixture(scope="module")
def cfg():
    return common.load_config()


@pytest.fixture(scope="module")
def scripts(cfg):
    return [writer.normalize(s) for s in json.loads((common.niche_dir(cfg) / "offline_scripts.json").read_text())["scripts"]]


def fake_words(script, wps=2.5):
    t, lines, allw = 0.35, [], []
    for i, ln in enumerate(script["lines"]):
        ws = []
        for w in ln["text"].split():
            ws.append({"w": w, "s": round(t, 3), "e": round(t + 0.3, 3)})
            t += 1 / wps
        lines.append({"i": i, "speaker": ln["speaker"], "text": ln["text"], "start": ws[0]["s"], "end": ws[-1]["e"], "words": ws})
        allw += ws
        t += 0.3
    return {"engine": "fake", "duration": round(t + 0.2, 3), "lines": lines, "words": allw}


def test_offline_scripts_are_safe_and_shaped(scripts):
    for s in scripts:
        assert safety.check_script(s) == [], s["title"]
        assert all(ln["speaker"] in {"narrator"} | {c["id"] for c in s["cast"]} for ln in s["lines"])


def test_safety_blocks_methods_meds_and_diagnosis():
    bad = {"title": "x", "lines": [{"speaker": "narrator", "text": "Take 50 mg of sertraline and stop taking your meds."}]}
    assert safety.check_script(bad)
    assert safety.check_script({"title": "x", "lines": [{"speaker": "narrator", "text": "You definitely have depression."}]})
    assert safety.check_script({"title": "This will cure your anxiety", "lines": [{"speaker": "narrator", "text": "hi"}]})
    assert not safety.check_script({"title": "Box breathing", "lines": [{"speaker": "narrator", "text": "Breathe in for four, hold for four."}]})


@pytest.mark.parametrize("style", ["toon", "2d", "anime", "3d"])
def test_auto_plan_compiles_clean(cfg, scripts, style):
    for s in scripts:
        words = fake_words(s)
        shots = director.auto_plan(s, seed=3)
        plan = compiler.compile_plan(cfg, s, words, shots, style, "t-" + style)
        assert compiler.check(plan) == []
        assert plan["fps"] == (cfg["fps_3d"] if style == "3d" else cfg["fps"])
        for b in plan["beats"]:
            ids = [a["id"] for a in b["cast"]]
            assert len(ids) == len(set(ids))


def test_compiler_survives_garbage_shots(cfg, scripts):
    s = scripts[2]
    words = fake_words(s)
    junk = [{"line": 0, "place": "moon", "cast": [{"id": "nobody"}, "x"], "shot": "ultra", "overlay": {"kind": "list", "items": ["one"]}, "fx": ["lasers", "rain", "snow", "petals"]}, None, "bad"]
    plan = compiler.compile_plan(cfg, s, words, junk, "2d", "junk")
    assert compiler.check(plan) == []
    b0 = plan["beats"][0]
    assert b0["place"] in compiler.PLACES and len(b0["fx"]) <= 2
    assert b0["overlay"]["kind"] == "keypoint" and b0["shot"] == "wide"
    # the speaker of a character line is on screen and talking
    for b in plan["beats"]:
        line = next(ln for ln in words["lines"] if ln["text"] == b["text"])
        if line["speaker"] != "narrator":
            assert any(a["id"] == line["speaker"] and a["talking"] and a["speech"] for a in b["cast"])


def test_frame_and_ranges(cfg, scripts):
    s = scripts[0]
    plan = compiler.compile_plan(cfg, s, fake_words(s), director.auto_plan(s, 1), "3d", "r")
    rr = render.ranges(cfg, plan)
    frames = [tuple(map(int, r.split("-"))) for r in rr]
    assert frames[0][0] == 0 and frames[-1][1] == render.frames(plan) - 1
    assert all(b[0] == a[1] + 1 for a, b in zip(frames, frames[1:]))
    assert compiler.frame_for(cfg, 60) == (1080, 1920) and compiler.frame_for(cfg, 240) == (1920, 1080)


def test_schedule_due_and_no_double(cfg):
    z = schedule.tz(cfg)
    t = cfg["schedule"]["times"][0]
    hh, mm = map(int, t.split(":"))
    slot = dt.datetime(2026, 12, 7, hh, mm, tzinfo=z)
    hist = {"videos": []}
    assert schedule.due_slot(cfg, hist, slot + dt.timedelta(minutes=20)) == slot
    hist["videos"].append({"id": "a", "slot": schedule.slot_key(slot)})
    assert schedule.due_slot(cfg, hist, slot + dt.timedelta(minutes=20)) is None
    assert schedule.due_slot(cfg, {"videos": []}, slot - dt.timedelta(minutes=1)) != slot


def test_extract_json():
    assert llm.extract_json('<think>x</think>```json\n{"a": {"b": "}"}}\n```') == {"a": {"b": "}"}}
    with pytest.raises(ValueError):
        llm.extract_json('{"a": 1')


def test_rank_rotates_top_only():
    ready = ["groq/llama-3.3-70b", "google/gemini-3.5-flash", "x/gpt-oss-120b", "x/embed-small"]
    r = llm.rank(ready, ["gemini-3.5-flash", "gpt-oss-120b"], seed=1, top=2)
    assert set(r[:2]) == {"google/gemini-3.5-flash", "x/gpt-oss-120b"} and "x/embed-small" not in r


def test_merge_state():
    import importlib.util

    spec = importlib.util.spec_from_file_location("ms", common.ROOT / "tools" / "merge_state.py")
    ms = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ms)
    a = {"videos": [{"id": "1", "status": "posting", "posted": {"youtube": {"id": "y"}}}]}
    b = {"videos": [{"id": "1", "status": "queued", "posted": {"instagram": {"id": "i"}}}, {"id": "2", "status": "queued"}]}
    m = ms.merge_history(a, b)
    assert [v["id"] for v in m["videos"]] == ["1", "2"]
    assert m["videos"][0]["status"] == "posting" and set(m["videos"][0]["posted"]) == {"youtube", "instagram"}
    a = {"videos": [{"id": "1", "status": "queued"}, {"id": "2", "status": "held"}]}  # e.g. a Make run saved meanwhile
    b = {"videos": [{"id": "1", "status": "scheduled", "slot": "s"}, {"id": "2", "status": "queued"}]}  # Post's result
    assert [v["status"] for v in ms.merge_history(a, b)["videos"]] == ["scheduled", "queued"]


def test_metadata_and_writer_shape(cfg, scripts):
    from studio import metadata

    s = scripts[0]
    plan = compiler.compile_plan(cfg, s, fake_words(s), director.auto_plan(s, 1), "2d", "m")
    m = metadata.build(cfg, s, plan)
    assert m["short"] and "#shorts" in m["youtube"]["title"] and cfg["channel"]["help_line"] in m["instagram"]["caption"]
    assert writer.shape_problems(s, 50, 80) == [] or all("words" in p for p in writer.shape_problems(s, 50, 80))
    assert random.Random(1).random() == random.Random(1).random()


# ---------------------------------------------------------------- Hindi, recurring cast, hand-directed shots


def test_hindi_words_keep_vowel_signs():
    from studio import voice

    # Devanagari vowel signs are not \w: a \w-based split would cut "हूँ" into pieces
    assert common.words_of("मैं अभी भी काफ़ी नहीं हूँ।") == ["मैं", "अभी", "भी", "काफ़ी", "नहीं", "हूँ"]
    assert voice._norm("हूँ।") == voice._norm("हूँ") != ""
    words = ["बानवे", "नंबर।", "और", "घर"]
    marks = [("बानवे", 0.1, 0.5), ("नंबर", 0.55, 0.9), ("और", 1.2, 1.4), ("घर", 1.45, 1.7)]
    got = voice.align(words, marks, 2.0, 2.0)
    assert [round(w["s"], 2) for w in got] == [2.1, 2.55, 3.2, 3.45]


def test_trim_silence_moves_word_marks():
    import numpy as np

    from studio import voice

    sr = voice.SR
    x = np.zeros(int(3.0 * sr), np.float32)
    x[int(0.5 * sr) : int(1.5 * sr)] = 0.3  # speech 0.5-1.5 s, then 1.5 s of dead air
    y, marks = voice.trim_silence(x, [("a", 0.5, 1.0), ("b", 1.0, 1.5)])
    assert abs(len(y) / sr - (1.0 + 0.08 + 0.25)) < 0.01
    assert abs(marks[0][1] - 0.08) < 0.01 and abs(marks[1][2] - 1.08) < 0.01


def test_hindi_safety_patterns():
    for bad in ["आज रात मैं नस काट लूँगा", "उसने ज़हर खा लिया", "दवा बंद कर दो, सब ठीक हो जाएगा", "तुम्हें depression है", "बस positive सोचो"]:
        assert safety.check_script({"title": "x", "lines": [{"speaker": "narrator", "text": bad}]}), bad
    for ok in ["रात को हर problem बड़ी दिखती है।", "चार second साँस अंदर, छह second बाहर।", "Papa ने वो डर से कहा था।"]:
        assert not safety.check_script({"title": "x", "lines": [{"speaker": "narrator", "text": ok}]}), ok


def test_recurring_cast_keeps_look_and_voice(cfg):
    from studio import voice

    fixed = common.channel_cast(cfg)
    assert fixed, "channels/<niche>/cast.json should define the recurring cast"
    cid, c = next(iter(fixed.items()))
    script = writer.fix_cast(cfg, {"title": "t", "cast": [{"id": cid, "name": "Wrong", "gender": "x"}], "lines": [{"speaker": cid, "text": "हाँ"}]})
    assert script["cast"][0]["name"] == c["name"] and script["cast"][0]["gender"] == c["gender"]
    look = compiler.looks(script, 1, fixed)[0]["look"]
    assert all(look[k] == v for k, v in c["look"].items() if k in compiler.LOOK_KEYS)
    v = voice.voices_for(cfg, script)[cid]
    assert v["edge"] == c["voice"]["edge"] and v.get("pitch") == c["voice"].get("pitch")


def test_voices_are_natural_and_distinct(cfg):
    """no pitch tricks (they made every voice sound fake), no two recurring characters share a speaker, and every
    voice is Indian: a Parler speaker from the Indian sets, hi-IN edge fallbacks (owner: "no US accent")"""
    from studio import voice

    cast = common.channel_cast(cfg)
    voices = [voice.voice_key(c["voice"]) for c in cast.values()]
    assert len(set(voices)) == len(voices)
    pools = [cfg["voice"]["narrator"], *cfg["voice"]["female"], *cfg["voice"]["male"], *(c["voice"] for c in cast.values())]
    assert all(p.get("pitch", "+0Hz") in ("+0Hz", "0Hz") for p in pools)
    assert voice.voice_key(cfg["voice"]["narrator"]) not in voices
    assert all(p["edge"].startswith("hi-IN-") for p in pools)
    assert not {voice.voice_key(p) for p in pools} & {"Thoma", "Mary", "Priya", "Raghav"}


def test_guest_never_borrows_a_recurring_voice(cfg):
    """a one-off character must not sound like a recurring one in the same video (cast voices carry extra keys like rate)"""
    from studio import voice

    script = {"cast": [{"id": "riya", "name": "Riya", "gender": "female"}, {"id": "mummy", "name": "Mummy", "gender": "female"},
                       {"id": "kabir", "name": "Kabir", "gender": "male"},
                       {"id": "g1", "name": "Guest", "gender": "female"}, {"id": "g2", "name": "Guest", "gender": "male"}]}
    picked = voice.voices_for(cfg, script)
    got = {k: voice.voice_key(v) for k, v in picked.items()}  # two hi-IN edge voices exist, so only Parler can be unique
    assert len(set(got.values())) == len(got), got


def test_script_can_bring_its_own_narrator(cfg):
    """a script's narrator_voice wins over the channel narrator, and no guest is given that voice"""
    from studio import voice

    first_male = voice.voice_key(cfg["voice"]["male"][0])
    own = {"parler": f"{first_male}, a man, speaks with a deep voice.", "edge": "hi-IN-MadhurNeural"}
    script = {"narrator_voice": own, "cast": [{"id": f"g{i}", "name": "Guest", "gender": "male"} for i in range(1)]}
    picked = voice.voices_for(cfg, script)
    assert picked["narrator"] is own
    assert all(voice.voice_key(picked[f"g{i}"]) != first_male for i in range(1))
    assert voice.voices_for(cfg, {"cast": []})["narrator"] == cfg["voice"]["narrator"]


def test_toon_looks_reach_the_plan(cfg):
    fixed = common.channel_cast(cfg)
    script = {"cast": [{"id": "papa", "name": "Papa", "gender": "male"}, {"id": "x1", "name": "Guest", "gender": "female"}], "lines": []}
    papa, guest = compiler.looks(script, 1, fixed)
    assert papa["look"]["head"] == fixed["papa"]["look"]["head"] and papa["look"].get("mustache") is True
    assert guest["look"]["head"] in ("round", "square", "oval", "wide", "tall") and guest["look"]["outfit"]


def test_voice_polish_keeps_length_and_timing():
    import numpy as np
    from studio import voice

    x = np.zeros(voice.SR, np.float32)
    x[voice.SR // 2 : voice.SR // 2 + 2400] = 0.5  # a click at 0.5 s
    y = voice.polish(x)
    assert len(y) == len(x)
    assert abs(int(np.argmax(np.abs(y))) - voice.SR // 2) < voice.SR * 0.03


def _speaker(v):
    return v["parler"].split(",")[0].split()[0]


def test_parler_voices_are_complete_and_distinct(cfg):
    """every voice has a Parler description; its first word names one of the model's fixed speakers, and no two roles
    share one (same speaker = same voice). The four native Hindi speakers belong to the recurring family."""
    cast = common.channel_cast(cfg)
    v = cfg["voice"]
    pools = [v["narrator"], *v["female"], *v["male"], *(c["voice"] for c in cast.values())]
    assert all(p.get("parler") and "Indian accent" in p["parler"] for p in pools)
    names = [_speaker(p) for p in pools]
    assert len(set(names)) == len(names), names
    assert {_speaker(cast[c]["voice"]) for c in ("aarav", "meera", "papa", "mummy")} == {"Rohit", "Divya", "Aman", "Rani"}


def test_voice_engine_order(cfg):
    from studio import voice

    assert voice.engines(cfg) == ["gemini", "edge", "kokoro"]
    assert voice.engines({"voice": {}}) == ["edge", "kokoro"]
    assert voice.engines(cfg, "edge") == ["edge"] and voice.engines(cfg, "fake") == []


def test_parler_phrases_split_at_sentence_ends_and_ellipses():
    from studio import voice

    assert voice.phrases("पापा... ये बात आज बता रहे हो?") == [("पापा...", voice.ELLIPSIS_PAUSE), ("ये बात आज बता रहे हो?", 0.0)]
    assert [p for p, _ in voice.phrases("बानवे? अच्छा है... पर बाकी के आठ कहाँ गए?")] == ["बानवे?", "अच्छा है...", "पर बाकी के आठ कहाँ गए?"]
    assert voice.phrases("उस दिन उसने सीखा, कि बानवे भी काफ़ी नहीं होते।") == [("उस दिन उसने सीखा, कि बानवे भी काफ़ी नहीं होते।", 0.0)]


def test_parler_stray_sound_after_a_long_gap_is_cut():
    import numpy as np

    from studio import voice

    sr = voice.SR
    x = np.zeros(int(3.0 * sr), np.float32)
    x[int(0.3 * sr) : int(0.6 * sr)] = 0.3  # the word
    x[int(2.0 * sr) : int(2.25 * sr)] = 0.3  # a stray sound 1.4 s later
    y = voice.cut_stray_sound(x)
    assert 0.6 <= len(y) / sr <= 0.8
    x2 = x.copy()
    x2[int(2.0 * sr) :] = 0
    x2[int(0.8 * sr) : int(1.2 * sr)] = 0.3  # a normal 0.2 s breath between words stays
    assert len(voice.cut_stray_sound(x2)) == len(x2)


def test_parler_line_times_every_word_and_adds_the_ellipsis_pause(monkeypatch):
    import numpy as np

    from studio import voice

    def fake_phrase(text, desc, seed=7, tries=3):
        n = int(len(voice._norm(text)) / 11 * voice.SR)
        return np.concatenate([np.zeros(2400, np.float32), np.full(n, 0.3, np.float32), np.zeros(2400, np.float32)])

    monkeypatch.setattr(voice, "_parler_phrase", fake_phrase)
    text = "पापा... ये बात आज बता रहे हो?"
    audio, marks = voice._parler_line(text, {"parler": "Rohit speaks"})
    assert [m[0] for m in marks] == voice.tokens(text)
    assert all(a[2] <= b[1] + 1e-6 for a, b in zip(marks, marks[1:]))  # in order, no overlap
    assert marks[1][1] - marks[0][2] >= voice.ELLIPSIS_PAUSE  # the "..." pause is really there
    assert marks[-1][2] <= len(audio) / voice.SR


def test_voice_falls_back_to_edge_for_the_whole_video(cfg, monkeypatch, tmp_path):
    import numpy as np

    from studio import voice

    def broken(*a, **k):
        raise voice.VoiceError("no model")

    def edge_ok(lines, voices, rate):
        return [voice.fake_line(ln["text"]) for ln in lines]

    monkeypatch.setattr(voice, "_gemini_all", broken)
    monkeypatch.setattr(voice, "_edge_all", edge_ok)
    monkeypatch.setattr(voice, "polish", lambda x: x)
    script = {"cast": [], "lines": [{"speaker": "narrator", "text": "हाँ।"}, {"speaker": "narrator", "text": "ठीक है।"}]}
    data = voice.synth(cfg, script, tmp_path)
    assert data["engine"] == "edge" and len(data["lines"]) == 2
    assert np.isfinite(data["duration"])


def test_gemini_reads_men_and_leaves_women_on_edge(cfg, monkeypatch, tmp_path):
    """owner, 2026-12-09: Puck reads every male line (narrator and characters); female voices stay on edge Swara"""
    from studio import voice

    g = cfg["voice"]["gemini"]
    assert voice.gemini_voice(cfg["voice"]["narrator"], g) == "Puck"
    assert all(voice.gemini_voice(v, g) == "Puck" for v in cfg["voice"]["male"])
    assert all(voice.gemini_voice(v, g) is None for v in cfg["voice"]["female"])
    calls = []
    monkeypatch.setattr(voice, "gemini_key", lambda: "k")
    monkeypatch.setattr(voice, "_gemini_line", lambda text, v, m, k: calls.append(v) or voice.fake_line(text))
    monkeypatch.setattr(voice, "_edge_all", lambda lines, voices, rate: [voice.fake_line(ln["text"]) for ln in lines])
    monkeypatch.setattr(voice, "polish", lambda x: x)
    script = {"cast": [{"id": "maa", "name": "Maa", "gender": "female"}, {"id": "raju", "name": "Raju", "gender": "male"}],
              "lines": [{"speaker": "narrator", "text": "एक दिन।"}, {"speaker": "maa", "text": "आओ।"}, {"speaker": "raju", "text": "हाँ।"}]}
    data = voice.synth(cfg, script, tmp_path)
    assert data["engine"] == "gemini" and calls == ["Puck", "Puck"] and len(data["lines"]) == 3


def test_script_shots_pass_through_and_compile(cfg):
    launch = sorted((common.niche_dir(cfg) / "launch").glob("*.json"))
    assert launch
    for f in launch:
        s = writer.fix_cast(cfg, writer.normalize(json.loads(f.read_text(encoding="utf-8"))))
        assert safety.check_script(s) == [], f.name
        shots, info = director.plan(cfg, None, s, "2d", 1)
        assert info["director"] == "script" and len(shots) == len(s["lines"])
        assert shots[0]["place"] == s["shots"][0]["place"]
        plan = compiler.compile_plan(cfg, s, fake_words(s), shots, "2d", "l")
        assert compiler.check(plan) == [], f.name


def test_config_language_is_checked(cfg):
    import copy

    from studio import config_check

    bad = copy.deepcopy(cfg)
    bad["channel"]["language"] = "fr"
    with pytest.raises(config_check.ConfigError):
        config_check.validate(bad)


def test_hug_pair_stands_close_and_labels_follow_language(cfg, scripts):
    s = dict(scripts[0], cast=[{"id": "a", "name": "A", "gender": "female"}, {"id": "b", "name": "B", "gender": "female"}])
    s["lines"] = [{"speaker": "narrator", "text": "one two three four five six"}]
    shots = [{"line": 0, "place": "park", "cast": [{"id": "a", "x": 0.2, "pose": "hug"}, {"id": "b", "x": 0.9, "pose": "hug"}]}]
    plan = compiler.compile_plan(cfg, s, fake_words(s), shots, "2d", "h")
    a, b = sorted(plan["beats"][0]["cast"], key=lambda x: x["x"])
    assert b["x"] - a["x"] < 0.25 and (a["facing"], b["facing"]) == ("right", "left")
    assert plan["labels"] == compiler.LABELS[common.language(cfg)]
    # with a bystander between them, the pair moves to one side and nobody overlaps
    s3 = dict(s, cast=s["cast"] + [{"id": "c", "name": "C", "gender": "male"}])
    for cx in (0.5, 0.45, 0.55):
        shots = [{"line": 0, "place": "park", "cast": [{"id": "a", "x": 0.18, "pose": "hug"}, {"id": "c", "x": cx, "pose": "stand"}, {"id": "b", "x": 0.82, "pose": "hug"}]}]
        cast = compiler.compile_plan(cfg, s3, fake_words(s3), shots, "2d", "h3")["beats"][0]["cast"]
        pos = {x["id"]: x["x"] for x in cast}
        assert min(abs(pos["c"] - pos["a"]), abs(pos["c"] - pos["b"])) >= 0.25, (cx, pos)


# ---------------- kids page automation: schedule, captions, calendar, poster, analytics ----------------
def test_weekend_and_holiday_times():
    kids = common.load_config("kids_stories")
    assert schedule.times_for(kids, dt.date(2026, 12, 26)) == ["09:00", "19:00"]  # owner 2026-12-12: 2 a day, every day
    cfg = {"schedule": {"timezone": "Asia/Kolkata", "times": ["12:30", "16:30", "19:30", "21:00"],
                        "times_weekend": ["10:00", "13:30", "16:30", "19:30"], "holidays": ["2026-12-25"]}}
    assert schedule.times_for(cfg, dt.date(2026, 12, 23)) == ["12:30", "16:30", "19:30", "21:00"]  # Wednesday
    assert schedule.times_for(cfg, dt.date(2026, 12, 26)) == ["10:00", "13:30", "16:30", "19:30"]  # Saturday
    assert schedule.times_for(cfg, dt.date(2026, 12, 25)) == ["10:00", "13:30", "16:30", "19:30"]  # holiday on a Friday
    cfg["schedule"]["start"] = "2026-12-24"
    assert schedule.times_for(cfg, dt.date(2026, 12, 23)) == []


def test_kids_captions_follow_the_playbook():
    from studio import metadata
    cfg = common.load_config("kids_stories")
    script = {"title": "बीरबल की खिचड़ी 🍲", "tag": "अकबर-बीरबल", "caption": "दूर के दीये से गर्मी?", "question": "तुम क्या करते?",
              "hashtags": ["#akbarbirbal", "#birbal", "#funnystory"]}
    m = metadata.build(cfg, script, {"duration": 50, "width": 1080, "height": 1920})
    assert m["youtube"]["title"] == "बीरबल की खिचड़ी 🍲 | Akbar Birbal Ki Kahani | Hindi Moral Story #shorts"
    assert "कमेंट" not in m["youtube"]["description"] and "Subscribe" in m["youtube"]["description"]  # made for kids: comments off
    assert m["instagram"]["caption"].startswith("Ye kahani bachchon ko aaj raat sunaiye ✨ Door ke diye se garmi?")
    assert "Bachche se poochhiye: Tum kya karte?" in m["instagram"]["caption"]
    assert m["facebook"]["description"].startswith("Bachpan wali kahani")
    assert len(m["youtube"]["tags"]) == 5 and m["youtube"]["tags"][:2] == ["akbarbirbal", "birbal"]
    script["question"] = "बच्चे से पूछिए: तुम क्या करते?"  # the writer often adds the prefix itself: never twice
    assert metadata.build(cfg, script, {"duration": 50, "width": 1080, "height": 1920})["instagram"]["caption"].count("poochhiye") == 1
    ig = m["instagram"]["caption"]
    assert "Kisi parent ko bhejiye" in ig  # sends per reach
    assert "Akbar Birbal Ki Kahani | Hindi Moral Story for Kids" in ig  # Roman search phrases: Instagram search reads captions
    assert ig.rstrip().endswith("#akbarbirbal #birbal #hindikahani") and ig.count("#") == 3


def test_kids_descriptions_hinglish_with_whole_story():
    from studio import metadata
    cfg = common.load_config("kids_stories")
    script = {"title": "पत्थर के नीचे क्या था? 🪨", "caption": "राजा ने रास्ते में पत्थर रखा।", "question": "तुम क्या करते?",
              "hashtags": ["#kahani"], "cast": [{"id": "raja", "name": "Raja"}, {"id": "kisan", "name": "Kisan"}],
              "lines": [{"speaker": "narrator", "text": "राजा ने सड़क के बीच भारी पत्थर रखा।"},
                        {"speaker": "kisan", "text": "चलो, हटा देता हूँ!"},
                        {"speaker": "narrator", "text": "लड़की ने कहा, अब मैं नहीं डरूँगी।"}]}
    m = metadata.build(cfg, script, {"duration": 50, "width": 1080, "height": 1920})
    story = "📖 Poori kahani:\nRaja ne sadak ke bich bhari patthar rakha.\nKisan: Chalo, hata deta hoon!\nLadki ne kaha, ab main nahi darungi."
    for text in (m["youtube"]["description"], m["instagram"]["caption"], m["facebook"]["description"]):
        assert story in text and not any("\u0900" <= ch <= "\u097f" for ch in text)  # no Devanagari left
    assert m["youtube"]["title"].startswith("पत्थर के नीचे क्या था? 🪨")  # titles unchanged
    script["lines"] = [{"speaker": "narrator", "text": "एक बहुत लंबी कहानी की एक लाइन जो बार बार आती है।"}] * 60
    ig = metadata.build(cfg, script, {"duration": 50, "width": 1080, "height": 1920})["instagram"]["caption"]
    assert len(ig) <= 2150 and "\n...\n" in ig and ig.rstrip().endswith("#kahani #hindikahani #moralstories")


def test_hinglish_words():
    from studio.hinglish import convert
    assert convert("कहानी, लड़की, करना, सड़क, पत्थर, बात, ज्ञान, ख़ुद, लिए") == "Kahani, ladki, karna, sadak, patthar, baat, gyaan, khud, liye"
    assert convert("क्यों? मैंने कहा। कमेंट में बताओ!", ["Birbal"]) == "Kyun? Maine kaha. Comment mein batao!"
    assert convert("बीरबल hello 😄 ३") == "Birbal hello 😄 3"


def test_mental_health_captions_unchanged():
    from studio import metadata
    cfg = common.load_config()
    m = metadata.build(cfg, {"title": "T", "caption": "C", "question": "Q"}, {"duration": 50, "width": 1080, "height": 1920})
    assert m["youtube"]["title"] == "T #shorts" and m["instagram"]["caption"].startswith("C\n\nQ\n.")


def test_calendar_drives_the_next_idea(tmp_path, monkeypatch):
    from studio import agenda
    cal = tmp_path / "cal.md"
    cal.write_text("| Date | Day | Time | Page | Video | Series | Status |\n|---|---|---|---|---|---|---|\n"
                   "| 2030-01-01 | Tue | 12:30 | Kids | #01 पुराना | सच्चे हीरो | ready |\n"
                   "| 2030-01-01 | Tue | 19:30 | Kids | NEW प्यासा कौआ (fable) | दादी की कहानियाँ | make by Dec 31 |\n"
                   "| 2030-01-02 | Wed | 12:30 | Kids | SEQUEL slot | sequel | make by Jan 01 |\n", encoding="utf-8")
    monkeypatch.setattr(common, "ROOT", tmp_path)
    cfg = {"calendar": "cal.md", "schedule": {"timezone": "Asia/Kolkata"}}
    today = dt.date(2029, 12, 30)
    r = agenda.next_planned(cfg, {"videos": []}, today)
    assert r["key"] == "2030-01-01 19:30" and agenda.title_of(r["video"]) == "प्यासा कौआ (fable)"
    r = agenda.next_planned(cfg, {"videos": [{"calendar": "2030-01-01 19:30"}]}, today)
    assert r["sequel"] and r["key"] == "2030-01-02 12:30"
    assert agenda.next_planned(cfg, {"videos": [{"calendar": "2030-01-01 19:30"}, {"calendar": "2030-01-02 12:30"}]}, today) is None


def test_post_sends_a_video_in_its_own_slot():
    from studio import publish
    q = [{"id": "a"}, {"id": "maths", "calendar": "2026-12-22 10:00"}, {"id": "b", "calendar": "2026-12-21 19:30"}]
    assert publish.pick(q, "2026-12-22 10:00")["id"] == "maths"
    assert publish.pick(q, "2026-12-21 12:30")["id"] == "a"
    assert publish.pick([q[1]], "2026-12-21 19:30") is None  # a date-tied video waits for its day
    assert publish.pick([q[1]], "manual 2026-12-01 09:00")["id"] == "maths"


def test_schedule_ahead_then_instagram_at_the_slot(monkeypatch, tmp_path):
    from studio import platforms, publish
    monkeypatch.setattr(common, "DATA", tmp_path)  # not the bot's live YouTube pause (data/yt_state.json)
    cfg = {"schedule": {"timezone": "Asia/Kolkata", "times": ["12:30", "19:30"], "ahead_days": 1.5},
           "platforms": {"youtube": {}, "instagram": {}, "facebook": {}}}
    z = schedule.tz(cfg)
    now = dt.datetime(2026, 12, 21, 12, 10, tzinfo=z)  # Monday, 20 min before the 12:30 slot (inside LEAD)
    hist = {"videos": [{"id": "a", "status": "queued", "tag": "t", "title": "a"},
                       {"id": "b", "status": "queued", "tag": "t", "title": "b"},
                       {"id": "c", "status": "queued", "tag": "t", "title": "c", "calendar": "2026-12-25 10:00"}]}
    got = schedule.ahead_slots(cfg, hist, now)
    assert [(schedule.slot_key(s), v["id"]) for s, v in got] == [("2026-12-21 19:30", "a"), ("2026-12-22 12:30", "b")]
    calls = []
    for n in ("youtube", "instagram", "facebook"):
        monkeypatch.setitem(platforms.READY, n, lambda: True)
        monkeypatch.setitem(platforms.UPLOAD, n, lambda video, meta, cfg, publish_at=None, n=n: calls.append((n, publish_at)) or {"id": n, "url": n})
    monkeypatch.setattr(publish, "download", lambda tag, d: (None, {"seconds": 50, "metadata": {}}))
    monkeypatch.setattr(common, "save_history", lambda h: None)
    publish.schedule_ahead(cfg, hist, now)
    a, b, c = hist["videos"]
    assert a["status"] == b["status"] == "scheduled" and c["status"] == "queued"
    assert sorted(n for n, at in calls) == ["facebook", "facebook", "youtube", "youtube"]  # no Instagram yet
    assert {at for n, at in calls} == {dt.datetime(2026, 12, 21, 19, 30, tzinfo=z), dt.datetime(2026, 12, 22, 12, 30, tzinfo=z)}
    assert a["posted"]["youtube"]["at"].startswith("2026-12-21T14:00") and publish.yt_uploads_today(hist, dt.datetime.now(dt.UTC)) == 2  # counted by upload time
    assert not schedule.ahead_slots(cfg, hist, now)  # nothing new to schedule
    assert schedule.arrived(cfg, hist, now) == []
    later = dt.datetime(2026, 12, 21, 19, 31, tzinfo=z)
    assert schedule.arrived(cfg, hist, later) == [a]
    calls.clear()
    a["status"] = "posting"
    publish.post_video(cfg, hist, a)
    assert calls == [("instagram", None)] and a["status"] == "published"
    hist["videos"].append({"id": "d", "status": "queued", "tag": "t", "title": "d"})
    assert schedule.need_make({"channel": {"niche": "kids_stories"}, "schedule": {"make_ahead": 3}}, hist, has_llm=True) is False  # 1 scheduled + 2 queued


def test_series_gets_a_one_off_slot_and_stays_out_of_compilations(monkeypatch, cfg):
    import copy

    from studio import compilation, config_check
    c = {"schedule": {"timezone": "Asia/Kolkata", "times": ["12:30", "19:30"], "ahead_days": 1.5, "extra_slots": ["2026-12-21 20:00"]}}
    assert schedule.times_for(c, dt.date(2026, 12, 21)) == ["12:30", "19:30", "20:00"]
    assert schedule.times_for(c, dt.date(2026, 12, 22)) == ["12:30", "19:30"]  # that date only
    now = dt.datetime(2026, 12, 21, 12, 10, tzinfo=schedule.tz(c))
    hist = {"videos": [{"id": "a", "status": "queued"}, {"id": "s", "status": "queued", "calendar": "2026-12-21 20:00", "series": "S1"}]}
    got = schedule.ahead_slots(c, hist, now)
    assert [(schedule.slot_key(s), v["id"]) for s, v in got] == [("2026-12-21 19:30", "a"), ("2026-12-21 20:00", "s")]
    yt = {"youtube": {"id": "y"}}
    hist = {"videos": [{"id": "a", "status": "published", "posted": yt}, {"id": "s", "status": "published", "posted": yt, "series": "S1"}]}
    assert [v["id"] for v in compilation.candidates(hist)] == ["a"]  # a cliffhanger part never lands in a mix
    bad = copy.deepcopy(cfg)
    bad["schedule"]["extra_slots"] = ["2026-12-21"]  # no time
    with pytest.raises(config_check.ConfigError):
        config_check.validate(bad)
    config_check.validate(common.load_config("kids_stories"))


def test_comment_vote_queues_the_winner_in_its_kept_slot(monkeypatch):
    from studio import platforms, vote
    c = {"schedule": {"timezone": "Asia/Kolkata", "times": ["12:30", "19:30"], "ahead_days": 2, "make_days": 2,
                      "extra_slots": ["2026-12-15 20:00"]}}
    z = schedule.tz(c)
    ask = {"id": "p4", "status": "published", "slot": "2026-12-13 20:00", "posted": {"instagram": {"id": "ig4"}, "facebook": {"id": "fb4"}}}
    saza = {"id": "5a", "status": "held", "title": "saza", "calendar": "2026-12-15 20:00", "vote": {"on": "p4", "words": ["सज़ा", "saza"], "hours": 24}}
    maafi = {"id": "5b", "status": "held", "title": "maafi", "calendar": "2026-12-15 20:00", "vote": {"on": "p4", "words": ["माफ़ी", "maafi", "maaf"], "hours": 24, "tie": True}}
    hist = {"videos": [ask, saza, maafi, {"id": "r", "status": "queued", "title": "r"}]}
    before = dt.datetime(2026, 12, 14, 18, 0, tzinfo=z)
    assert "2026-12-15 20:00" not in [schedule.slot_key(s) for s, v in schedule.ahead_slots(c, hist, before)]  # kept for the winner
    assert "2026-12-15 20:00" not in [schedule.slot_key(s) for s in schedule.empty_slots(c, hist, before)]  # Make leaves it alone
    assert schedule.votes_due(c, hist, before) == []
    closes = dt.datetime(2026, 12, 14, 20, 0, tzinfo=z)  # 24 h after Part 4's slot (14:30 UTC)
    assert [(a["id"], [x["id"] for x in xs]) for a, xs, _ in schedule.votes_due(c, hist, closes)] == [("p4", ["5a", "5b"])]
    monkeypatch.setenv("META_PAGE_TOKEN", "SECRET123")
    monkeypatch.setenv("FB_PAGE_ID", "PAGE")
    monkeypatch.setattr(vote, "_own_ig", lambda token: "kahaani.pitara")
    monkeypatch.setattr(vote, "_ig_count", lambda media, token: 6)
    ig = [{"id": "1", "username": "a", "timestamp": "2026-12-14T03:30:00+0000", "text": "सजा दो!"},
          {"id": "2", "username": "b", "timestamp": "2026-12-14T04:00:00+0000", "text": "Maafi 🙏"},
          {"id": "3", "username": "a", "timestamp": "2026-12-14T05:00:00+0000", "text": "nahi, maaf kar do"},  # a changed their mind
          {"id": "4", "username": "a", "timestamp": "2026-12-14T06:00:00+0000", "text": "wah!"},  # no choice: a still votes maaf
          {"id": "5", "username": "kahaani.pitara", "timestamp": "2026-12-14T06:00:00+0000", "text": "सज़ा?"},  # the page itself
          {"id": "6", "username": "f", "timestamp": "2026-12-14T15:00:00+0000", "text": "सज़ा"}]  # after the vote closed
    fb = [{"id": "7", "from": {"id": "c"}, "created_time": "2026-12-14T07:00:00+0000", "message": "सज़ा"},
          {"id": "8", "from": {"id": "d"}, "created_time": "2026-12-14T07:00:00+0000", "message": "सज़ा या माफ़ी?"},  # both: none
          {"id": "9", "created_time": "2026-12-14T08:00:00+0000", "message": "SAZA"},  # writer hidden: counts once
          {"id": "10", "from": {"id": "g"}, "created_time": "2026-12-14T09:00:00+0000", "message": "saza dena chahiye"},
          {"id": "11", "from": {"id": "PAGE"}, "created_time": "2026-12-14T09:00:00+0000", "message": "माफ़ी"}]
    monkeypatch.setattr(vote, "_pages", lambda url, params: ig if "/ig4/" in url else fb)
    monkeypatch.setattr(common, "save_history", lambda h: None)
    assert vote.close_due(c, hist, closes) == [saza]
    assert saza["vote"]["result"]["counts"] == {"5a": 3, "5b": 2} and saza["vote"]["result"]["read"] == {"instagram": 4, "facebook": 4}  # not the page's own or late ones
    assert (saza["status"], maafi["status"]) == ("queued", "dropped")
    assert ("2026-12-15 20:00", "5a") in [(schedule.slot_key(s), v["id"]) for s, v in schedule.ahead_slots(c, hist, closes)]
    # comments that cannot be read: nothing is guessed (each part says "most of you said ..."), the choices stay held
    for x in (saza, maafi):
        x["status"] = "held"
        x["vote"].pop("result")

    def fail(url, params):
        raise platforms.PlatformError("comments failed (400): (#10) needs permission ...&access_token=SECRET123")
    monkeypatch.setattr(vote, "_pages", fail)
    assert vote.close_due(c, hist, closes) == [] and saza["status"] == maafi["status"] == "held"
    assert vote.close_due(c, hist, dt.datetime(2026, 12, 15, 19, 0, tzinfo=z)) == [] and saza["status"] == maafi["status"] == "held"
    monkeypatch.setattr(vote, "_pages", lambda url, params: ig if "/ig4/" in url else fb)
    monkeypatch.setattr(vote, "_ig_count", lambda media, token: 40)  # Instagram hides most comments from the app
    assert vote.close_due(c, hist, closes) == [] and saza["status"] == "held"  # Facebook alone would be a guess
    monkeypatch.setattr(vote, "_ig_count", lambda media, token: 0)
    monkeypatch.setattr(vote, "_pages", lambda url, params: [])  # nobody voted: the tie choice
    assert vote.close_due(c, hist, closes) == [maafi] and (saza["status"], maafi["status"]) == ("dropped", "queued")
    assert "SECRET123" not in json.dumps(hist)
    assert vote.choice("सज़ा", [saza, maafi]) is saza and vote.choice("सजा‍ नहीं, माफ़ी", [saza, maafi]) is None


def test_make_fills_empty_slots_from_the_inbox(monkeypatch, tmp_path):
    monkeypatch.setattr(common, "CHANNELS", tmp_path)
    (tmp_path / "kids" / "inbox").mkdir(parents=True)
    cfg = {"channel": {"niche": "kids"}, "schedule": {"timezone": "Asia/Kolkata", "times": ["12:30", "16:30"], "make_ahead": 1, "make_days": 1}}
    now = dt.datetime(2026, 12, 21, 9, 0, tzinfo=schedule.tz(cfg))
    hist = {"videos": [{"id": "a", "status": "queued", "calendar": "2026-12-21 12:30"}, {"id": "b", "status": "queued", "calendar": "2026-12-25 10:00"}]}
    assert [schedule.slot_key(s) for s in schedule.empty_slots(cfg, hist, now)] == ["2026-12-21 16:30"]  # b waits for its day
    assert not schedule.need_make(cfg, hist, now, has_llm=True)  # enough ready, and no inbox script for the gaps
    (tmp_path / "kids" / "inbox" / "01-x.json").write_text("{}")
    assert schedule.need_make(cfg, hist, now)  # gap + a script waiting
    hist["videos"].append({"id": "c", "status": "queued", "script_file": "01-x.json"})
    assert schedule.inbox_scripts(cfg, hist) == [] and not schedule.need_make(cfg, hist, now)
    (tmp_path / "kids" / "inbox" / "01-x.json").unlink()
    assert not schedule.need_make(cfg, {"videos": []}, now)  # nothing to make from: no inbox, no models
    assert schedule.need_make(cfg, {"videos": []}, now, has_llm=True)


def test_dated_inbox_script_is_made_even_when_the_queue_is_full(monkeypatch, tmp_path):
    monkeypatch.setattr(common, "CHANNELS", tmp_path)
    inbox = tmp_path / "kids" / "inbox"
    inbox.mkdir(parents=True)
    cfg = {"channel": {"niche": "kids"}, "schedule": {"timezone": "Asia/Kolkata", "times": ["12:30", "16:30"], "make_ahead": 1,
                                                       "make_days": 2, "ahead_days": 2, "make_max": 3}}
    now = dt.datetime(2026, 12, 12, 13, 0, tzinfo=schedule.tz(cfg))
    hist = {"videos": [{"id": str(i), "status": "queued"} for i in range(5)]}  # full queue, and every slot has a video
    (inbox / "20270104-1930-later.json").write_text(json.dumps({"calendar": "2027-01-04 19:30"}))
    assert not schedule.need_make(cfg, hist, now)  # a far-off script waits for the queue to drain
    (inbox / "20261215-1630-test.json").write_text(json.dumps({"calendar": "2026-12-15 16:30"}))
    assert [p.name for p in schedule.due_inbox(cfg, hist, now)] == ["20261215-1630-test.json"]
    assert schedule.need_make(cfg, hist, now)  # due within make_days + ahead_days: made now
    assert schedule.inbox_scripts(cfg, hist)[0].name == "20261215-1630-test.json"  # and it is the one Make takes
    hist["videos"].append({"id": "t", "status": "queued", "script_file": "20261215-1630-test.json"})
    assert not schedule.need_make(cfg, hist, now)


def test_schedule_failure_falls_back_to_posting_at_the_slot(monkeypatch):
    from studio import platforms, publish
    cfg = {"schedule": {"timezone": "Asia/Kolkata", "times": ["19:30"]}, "platforms": {"youtube": {"enabled": False}, "instagram": {"enabled": False}, "facebook": {}}}
    monkeypatch.setitem(platforms.READY, "facebook", lambda: True)
    def boom(video, meta, cfg, publish_at=None):
        if publish_at:
            raise platforms.PlatformError("no scheduling for reels")
        return {"id": "f", "url": "f"}
    monkeypatch.setitem(platforms.UPLOAD, "facebook", boom)
    monkeypatch.setattr(publish, "download", lambda tag, d: (None, {"seconds": 50, "metadata": {}}))
    monkeypatch.setattr(common, "save_history", lambda h: None)
    v = {"id": "a", "status": "scheduled", "slot": "2026-12-21 19:30", "tag": "t", "title": "a"}
    hist = {"videos": [v]}
    at = schedule.slot_time(cfg, v["slot"])
    publish.post_video(cfg, hist, v, publish_at=at)
    r = v["posted"]["facebook"]
    assert r["schedule_failed"] and r["tries"] == 0 and not r.get("id")
    publish.post_video(cfg, hist, v, publish_at=at)  # not tried again ahead
    assert v["posted"]["facebook"]["tries"] == 0
    v["status"] = "posting"
    publish.post_video(cfg, hist, v)
    assert v["posted"]["facebook"]["id"] == "f" and v["status"] == "published"


def test_post_keeps_the_queue_without_secrets(monkeypatch, tmp_path):
    from studio import platforms, publish
    for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN", "META_PAGE_TOKEN", "IG_USER_ID", "FB_PAGE_ID"):
        monkeypatch.delenv(k, raising=False)
    saved = []
    monkeypatch.setattr(common, "load_history", lambda: {"videos": [{"id": "x", "status": "queued", "tag": "t", "title": "x"}]})
    monkeypatch.setattr(common, "save_history", lambda h: saved.append(h))
    publish.main(["--now"])
    assert not saved  # nothing taken off the queue


def test_learnings_rank_story_types():
    from studio import analytics
    now = dt.datetime(2026, 12, 20, tzinfo=dt.UTC)
    def rec(t, label, views, days):
        r = {"title": t, "label": label, "hook": "h", "posted_at": (now - dt.timedelta(days=days)).isoformat(),
             "platforms": {"youtube": {"views": views, "avg_pct": 95.0}, "instagram": {"views": 100, "shares": 2}}}
        r["score"], r["views"] = analytics.score(r, now)
        return r
    perf = {"updated": now.isoformat(), "totals": {"all": 1, "youtube": 1, "instagram": 0, "facebook": 0},
            "videos": {"1": rec("बीरबल", "अकबर-बीरबल", 9000, 3), "2": rec("कलाम", "सच्ची कहानी", 900, 3), "3": rec("नया", "सच्ची कहानी", 50000, 1)}}
    text = analytics.learnings(perf, now)
    assert "Too early" in text  # only 2 videos are 48 h old
    perf["videos"]["4"] = rec("तेनाली", "तेनाली राम", 3000, 4)
    text = analytics.learnings(perf, now)
    assert text.index("अकबर-बीरबल") < text.index("सच्ची कहानी") and "नया" not in text


class _Resp:
    def __init__(self, data, code=200, url=""):
        self._d, self.status_code, self.text, self.url = data, code, json.dumps(data), url

    def json(self):
        return self._d


def _fake_meta(monkeypatch, tmp_path, rupload_codes):
    """fake Graph API: rupload answers with the given status codes in turn; records containers and publishes"""
    from studio import platforms
    monkeypatch.setenv("META_PAGE_TOKEN", "tok")
    monkeypatch.setenv("IG_USER_ID", "ig1")
    monkeypatch.setattr(platforms, "IG_RETRY_WAIT", 0)
    monkeypatch.setattr(platforms.time, "sleep", lambda s: None)
    calls = {"containers": [], "rupload": 0, "published": []}
    codes = list(rupload_codes)

    def post(url, data=None, headers=None, timeout=None, **kw):
        if "rupload" in url:
            calls["rupload"] += 1
            code = codes.pop(0)
            if code >= 400:
                return _Resp({"debug_info": {"retriable": False, "type": "ProcessingFailedError", "message": "Request processing failed"}}, code)
            return _Resp({"success": True})
        if url.endswith("/media"):
            calls["containers"].append(dict(data))
            return _Resp({"id": f"c{len(calls['containers'])}"})
        if url.endswith("/media_publish"):
            calls["published"].append(data["creation_id"])
            return _Resp({"id": "m1"})
        raise AssertionError(url)

    def get(url, params=None, timeout=None):
        if params and params.get("fields") == "status_code,status":
            return _Resp({"status_code": "FINISHED"})
        return _Resp({"permalink": "https://instagram.com/reel/x"})

    monkeypatch.setattr(platforms.requests, "post", post)
    monkeypatch.setattr(platforms.requests, "get", get)
    monkeypatch.setattr(platforms.requests, "head", lambda url, **kw: _Resp({}, 200, url + "?signed"))
    video = tmp_path / "final.mp4"
    video.write_bytes(b"0" * 100)
    meta = {"metadata": {"instagram": {"caption": "c"}}, "public_url": "https://github.com/o/r/releases/download/t/final.mp4"}
    cfg = {"platforms": {"instagram": {"share_to_feed": True}}}
    return platforms, video, meta, cfg, calls


def test_instagram_resends_after_processing_failed(monkeypatch, tmp_path):
    platforms, video, meta, cfg, calls = _fake_meta(monkeypatch, tmp_path, [400, 200])
    res = platforms.instagram(video, meta, cfg)
    assert res["id"] == "m1" and calls["rupload"] == 2 and len(calls["containers"]) == 1 and calls["published"] == ["c1"]


def test_instagram_falls_back_to_public_url(monkeypatch, tmp_path):
    platforms, video, meta, cfg, calls = _fake_meta(monkeypatch, tmp_path, [400, 400, 400])
    res = platforms.instagram(video, meta, cfg)
    assert res["id"] == "m1" and calls["rupload"] == 3
    assert calls["containers"][1]["video_url"] == meta["public_url"] + "?signed" and "upload_type" not in calls["containers"][1]
    assert calls["published"] == ["c2"]


def test_instagram_ai_label_sent_when_on(monkeypatch, tmp_path):
    platforms, video, meta, cfg, calls = _fake_meta(monkeypatch, tmp_path, [200])
    platforms.instagram(video, meta, cfg)
    assert "is_ai_generated" not in calls["containers"][0]  # off unless the channel turns it on
    platforms2, video, meta, cfg2, calls2 = _fake_meta(monkeypatch, tmp_path, [400, 400, 400])
    cfg2["platforms"]["instagram"]["ai_label"] = True
    platforms2.instagram(video, meta, cfg2)
    assert [c.get("is_ai_generated") for c in calls2["containers"]] == ["true", "true"]  # resumable + public-URL fallback


def test_instagram_ai_label_refused_still_posts(monkeypatch, tmp_path):
    platforms, video, meta, cfg, calls = _fake_meta(monkeypatch, tmp_path, [200])
    cfg["platforms"]["instagram"]["ai_label"] = True
    real_post = platforms.requests.post

    def post(url, data=None, **kw):
        if url.endswith("/media") and data and "is_ai_generated" in data:
            calls["containers"].append(dict(data))
            return _Resp({"error": {"code": 100, "message": "Invalid parameter is_ai_generated"}}, 400)
        return real_post(url, data=data, **kw)
    monkeypatch.setattr(platforms.requests, "post", post)
    res = platforms.instagram(video, meta, cfg)
    assert res["id"] == "m1" and len(calls["containers"]) == 2 and "is_ai_generated" not in calls["containers"][1]


def test_instagram_without_public_url_reports_error(monkeypatch, tmp_path):
    platforms, video, meta, cfg, calls = _fake_meta(monkeypatch, tmp_path, [400, 400, 400])
    meta.pop("public_url")
    with pytest.raises(platforms.PlatformError):
        platforms.instagram(video, meta, cfg)
    assert not calls["published"]


def test_learnings_report_watch_and_length_test():
    from studio import analytics
    now = dt.datetime(2026, 12, 20, tzinfo=dt.UTC)

    def rec(i, secs, views, watch):
        r = {"title": f"v{i}", "label": "x", "hook": "h", "seconds": secs, "posted_at": (now - dt.timedelta(days=3)).isoformat(),
             "platforms": {"instagram": {"views": views, "reach": views, "shares": 20, "avg_seconds": watch}}}
        r["score"], r["views"] = analytics.score(r, now)
        return r
    vids = {str(i): rec(i, 30, 3000, 24) for i in range(3)} | {str(i): rec(i, 58, 1000, 29) for i in range(3, 6)}
    perf = {"updated": now.isoformat(), "totals": {"all": 1, "youtube": 0, "instagram": 1, "facebook": 0}, "videos": vids}
    text = analytics.learnings(perf, now)
    assert "accounts reached" in text and "% of the reel watched" in text
    assert "short (35 s or less)" in text and "Instagram watch 80%" in text and "Instagram watch 50%" in text


def test_compilation_picks_unused_shorts_and_a_sunday_slot():
    from studio import compilation
    cfg = {"schedule": {"timezone": "Asia/Kolkata"}, "channel": {"hashtags": ["#kahani"]}, "captions": {},
           "compilation": {"weekday": 6, "time": "11:30", "min_parts": 3, "max_parts": 4,
                           "series": {"अकबर-बीरबल": {"title": "अकबर बीरबल की {n} कहानियाँ", "keyword": "Akbar Birbal Ki Kahani"}},
                           "mix": {"title": "{n} नई कहानियाँ", "keyword": "Hindi Kahaniyan"}}}
    def short(i, label, yt=True, status="published"):
        return {"id": f"v{i}", "label": label, "status": status, "title": f"t{i}", "posted": {"youtube": {"id": "y"} if yt else {}}}
    hist = {"videos": [short(1, "अकबर-बीरबल"), short(2, "सच्ची कहानी"), short(3, "अकबर-बीरबल"), short(4, "अकबर-बीरबल", yt=False),
                       short(5, "अकबर-बीरबल", status="queued"), short(6, "अकबर-बीरबल")]}
    group, parts = compilation.choose(cfg, hist)
    assert group["keyword"] == "Akbar Birbal Ki Kahani" and [v["id"] for v in parts] == ["v1", "v3", "v6"]
    hist["videos"].append({"id": "c1", "kind": "compilation", "parts": ["v1", "v3", "v6"]})
    assert compilation.choose(cfg, hist) == (None, [])  # only v2 left unused
    hist["videos"] += [short(7, "मज़ेदार कहानी"), short(8, "सच्ची कहानी")]
    group, parts = compilation.choose(cfg, hist)
    assert group["title"] == "{n} नई कहानियाँ" and [v["id"] for v in parts] == ["v2", "v7", "v8"]  # a mix
    z = schedule.tz(cfg)
    key, at = compilation.next_slot(cfg, dt.datetime(2026, 12, 12, 8, 30, tzinfo=z))  # Saturday morning
    assert key == "2026-12-13 11:30"
    key, _ = compilation.next_slot(cfg, dt.datetime(2026, 12, 13, 10, 0, tzinfo=z))  # Sunday, too close
    assert key == "2026-12-20 11:30"
    m = compilation.metadata(cfg, group, parts, [(0, "t2"), (56.2, "t7"), (3725, "t8")], 3780)
    assert m["short"] is False and "0:00 t2\n0:56 t7\n1:02:05 t8" in m["youtube"]["description"]
    assert m["youtube"]["title"].startswith("3 नई कहानियाँ | Hindi Kahaniyan")


def test_check_script_catches_unknown_names():
    import importlib.util
    spec = importlib.util.spec_from_file_location("check_script", common.ROOT / "tools" / "check_script.py")
    cs = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(cs)
    cfg = common.load_config("kids_stories")
    good = common.ROOT / "channels" / "kids_stories" / "launch" / "04-birbal-ki-khichdi.json"
    probs, notes, secs = cs.check(cfg, good)
    assert probs == [] and 40 < secs < 62
    shots = json.loads(good.read_text())["shots"]
    shots[0]["place"], shots[1]["cast"][0]["pose"] = "moon_base", "fly"
    assert cs.vocab(shots) == ["shot 0: unknown place 'moon_base'", f"shot 1: {shots[1]['cast'][0]['id']} unknown pose 'fly'"]
    assert cs.known("work", cs.compiler.POSES) and cs.known("darbar", cs.compiler.PLACES)


def test_youtube_cap_resets_at_midnight_pacific():
    from studio import publish
    up = lambda t: {"posted": {"youtube": {"id": "x", "uploaded": t}}}
    hist = {"videos": [up("2026-12-09T14:50:05+00:00")] + [up("2026-12-09T18:32:22+00:00")] * 5}  # 6 on Dec 9 PT
    before = dt.datetime(2026, 12, 10, 7, 59, tzinfo=dt.UTC)  # 13:29 IST, still Dec 9 in California
    after = dt.datetime(2026, 12, 10, 8, 1, tzinfo=dt.UTC)  # 13:31 IST, quota day Dec 10
    assert publish.yt_uploads_today(hist, before) == 6
    assert publish.yt_uploads_today(hist, after) == 0


def test_schedule_ahead_spends_youtube_cap_on_nearest_slot_first(monkeypatch, tmp_path):
    from studio import platforms, publish
    monkeypatch.setattr(common, "DATA", tmp_path)  # not the bot's live YouTube pause (data/yt_state.json)
    cfg = {"schedule": {"timezone": "Asia/Kolkata", "times": ["12:30", "16:30", "19:30", "21:00"], "ahead_days": 2},
           "platforms": {"youtube": {"max_uploads_per_day": 1}, "facebook": {}}}
    z = schedule.tz(cfg)
    now = dt.datetime(2026, 12, 21, 13, 35, tzinfo=z)
    later = {"id": "late", "status": "scheduled", "slot": "2026-12-22 21:00", "tag": "t", "title": "late"}
    soon = {"id": "soon", "status": "scheduled", "slot": "2026-12-21 16:30", "tag": "t", "title": "soon"}
    hist = {"videos": [later, soon]}  # history order puts the later slot first
    calls = []
    for n in ("youtube", "facebook"):
        monkeypatch.setitem(platforms.READY, n, lambda: True)
        monkeypatch.setitem(platforms.UPLOAD, n, lambda video, meta, cfg, publish_at=None, n=n: calls.append(n) or {"id": n, "url": n})
    monkeypatch.setitem(platforms.READY, "instagram", lambda: False)
    monkeypatch.setattr(publish, "download", lambda tag, d: (None, {"seconds": 50, "metadata": {}}))
    monkeypatch.setattr(common, "save_history", lambda h: None)
    monkeypatch.setattr(schedule, "ahead_slots", lambda cfg, hist, now: [])
    publish.schedule_ahead(cfg, hist, now)
    assert soon["posted"]["youtube"].get("id") and not later["posted"].get("youtube", {}).get("id")


def test_reschedule_moves_scheduled_videos_into_the_new_times():
    import importlib.util
    import pathlib
    spec = importlib.util.spec_from_file_location("reschedule", pathlib.Path(__file__).resolve().parents[1] / "tools" / "reschedule.py")
    r = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(r)
    cfg = {"schedule": {"timezone": "Asia/Kolkata", "times": ["09:00", "19:00"], "extra_slots": ["2026-12-15 19:00"]}}
    now = dt.datetime(2026, 12, 12, 13, 45, tzinfo=schedule.tz(cfg))
    hist = {"videos": [
        {"id": "a", "status": "scheduled", "slot": "2026-12-12 16:30"},
        {"id": "p3", "status": "scheduled", "slot": "2026-12-12 20:00", "series": "S1"},
        {"id": "b", "status": "scheduled", "slot": "2026-12-12 19:30"},
        {"id": "c", "status": "scheduled", "slot": "2026-12-13 10:00"},
        {"id": "gone", "status": "scheduled", "slot": "2026-12-12 13:30"},  # its time has passed: left alone
        {"id": "eve", "status": "queued", "calendar": "2026-12-24 19:30", "topic": "Christmas special"},
        {"id": "row", "status": "queued", "calendar": "2026-12-14 12:30"},
        {"id": "v1", "status": "held", "calendar": "2026-12-15 20:00", "vote": {"on": "p4"}},
        {"id": "v2", "status": "held", "calendar": "2026-12-15 20:00", "vote": {"on": "p4"}},
    ]}
    moves, cals = r.plan(cfg, hist, {"2026-12-15 09:00"}, now, "09:00", "2026-12-15")
    assert [(v["id"], k) for v, k in moves] == [("p3", "2026-12-12 19:00"), ("a", "2026-12-13 09:00"), ("b", "2026-12-13 19:00"),
                                                ("c", "2026-12-14 09:00")]
    assert cals == {"eve": "2026-12-24 19:00", "v1": "2026-12-15 19:00", "v2": "2026-12-15 19:00", "row": None}
    moves, _ = r.plan(cfg, {"videos": hist["videos"] + [{"id": "d", "status": "scheduled", "slot": "2026-12-13 13:30"},
                                                       {"id": "e", "status": "scheduled", "slot": "2026-12-13 16:30"}]},
                      set(), now, "09:00", "2026-12-15")
    assert dict((v["id"], k) for v, k in moves)["e"] == "2026-12-16 19:00"  # test mornings and the vote's evening stay free
