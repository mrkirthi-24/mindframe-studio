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


@pytest.mark.parametrize("style", ["2d", "anime", "3d"])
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
