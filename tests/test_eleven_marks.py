from studio.voice import _eleven_marks


def test_eleven_marks_groups_characters_into_words():
    text = "भूत आया!"
    al = {"characters": list(text),
          "character_start_times_seconds": [i * 0.1 for i in range(len(text))],
          "character_end_times_seconds": [i * 0.1 + 0.1 for i in range(len(text))]}
    marks = _eleven_marks(al, 5.0)
    assert [m[0] for m in marks] == ["भूत", "आया!"]
    assert marks[0][1] == 0.0 and marks[1][1] > marks[0][2] - 0.01


def test_eleven_marks_empty():
    assert _eleven_marks(None, 1.0) is None
    assert _eleven_marks({"characters": []}, 1.0) is None
