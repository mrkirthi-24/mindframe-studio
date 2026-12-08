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
    """no pitch tricks (they made every voice sound fake) and no two recurring characters share a voice"""
    cast = common.channel_cast(cfg)
    voices = [c["voice"]["edge"] for c in cast.values()]
    assert len(set(voices)) == len(voices)
    pools = [cfg["voice"]["narrator"], *cfg["voice"]["female"], *cfg["voice"]["male"], *(c["voice"] for c in cast.values())]
    assert all(p.get("pitch", "+0Hz") in ("+0Hz", "0Hz") for p in pools)
    assert cfg["voice"]["narrator"]["edge"] not in voices


def test_guest_never_borrows_a_recurring_voice(cfg):
    """a one-off character must not sound like a recurring one in the same video (cast voices carry extra keys like rate)"""
    from studio import voice

    script = {"cast": [{"id": "riya", "name": "Riya", "gender": "female"}, {"id": "mummy", "name": "Mummy", "gender": "female"},
                       {"id": "kabir", "name": "Kabir", "gender": "male"},
                       {"id": "g1", "name": "Guest", "gender": "female"}, {"id": "g2", "name": "Guest", "gender": "male"}]}
    picked = voice.voices_for(cfg, script)
    for eng in ("edge", "parler"):
        got = {k: v[eng] for k, v in picked.items()}
        assert len(set(got.values())) == len(got), got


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

    assert voice.engines(cfg) == ["parler", "edge", "kokoro"]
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

    monkeypatch.setattr(voice, "_parler_all", broken)
    monkeypatch.setattr(voice, "_edge_all", edge_ok)
    monkeypatch.setattr(voice, "polish", lambda x: x)
    script = {"cast": [], "lines": [{"speaker": "narrator", "text": "हाँ।"}, {"speaker": "narrator", "text": "ठीक है।"}]}
    data = voice.synth(cfg, script, tmp_path)
    assert data["engine"] == "edge" and len(data["lines"]) == 2
    assert np.isfinite(data["duration"])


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
