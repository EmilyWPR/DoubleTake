from doubletake.subtitles import (
    Cue, decode_subtitles, load_srt, parse_srt, clean_text, prepare, merge_into_sentences, attach_translations,
    merge_small_scenes, split_into_scenes
)

SPANISH = """\ufeff1
00:00:01,000 --> 00:00:03,200
¿Dónde dejaste las llaves
del coche?

2
00:00:03,500 --> 00:00:05,000
No sé, creo que las tenía

3
00:00:05,100 --> 00:00:07,000
en la mano hace un rato.

4
00:00:09,500 --> 00:00:11,000
<i>[música]</i>
"""

ENGLISH = """1
00:00:01,100 --> 00:00:03,300
Where did you leave the car keys?

2
00:00:03,600 --> 00:00:06,900
I don't know, I think I had them in my hand a while ago.
"""


def test_parse_srt_reads_times_and_joins_lines():
    cues = parse_srt(SPANISH.lstrip("\ufeff"))
    assert len(cues) == 4
    assert cues[0].start == 1.0
    assert cues[0].end == 3.2
    assert cues[0].text == "¿Dónde dejaste las llaves del coche?"


def test_parse_srt_handles_windows_line_endings():
    cues = parse_srt(ENGLISH.replace("\n", "\r\n"))
    assert len(cues) == 2


def test_merge_joins_lines_until_punctuation():
    cues = parse_srt(SPANISH)[:3]
    sentences = merge_into_sentences(cues)
    assert [s.text for s in sentences] == [
        "¿Dónde dejaste las llaves del coche?",
        "No sé, creo que las tenía en la mano hace un rato.",
    ]
    assert sentences[1].start == 3.5 and sentences[1].end == 7.0


def test_merge_chinese_has_no_spaces():
    cues = [Cue(0, 1, "我不知道，"), Cue(1.2, 2, "我忘了。")]
    assert merge_into_sentences(cues, lang="zh")[0].text == "我不知道，我忘了。"


def test_translations_match_by_timestamp():
    sentences = merge_into_sentences(parse_srt(SPANISH)[:3])
    translations = attach_translations(sentences, parse_srt(ENGLISH))
    assert translations == [
        "Where did you leave the car keys?",
        "I don't know, I think I had them in my hand a while ago.",
    ]


# ----- Your exercise: these fail until you write clean_text -----

def test_clean_removes_html_tags():
    assert clean_text("<i>Hola</i>") == "Hola"


def test_clean_removes_position_codes():
    assert clean_text("{\\an8}Hola") == "Hola"


def test_clean_removes_sound_descriptions():
    assert clean_text("[música]") == ""
    assert clean_text("(risas) ¿En serio?") == "¿En serio?"


def test_clean_removes_leading_dialogue_dash():
    assert clean_text("- ¿Vienes?") == "¿Vienes?"


def test_clean_collapses_extra_spaces():
    assert clean_text("  Hola    amigo ") == "Hola amigo"


def test_prepare_drops_lines_that_become_empty():
    cues = prepare(parse_srt(SPANISH))
    assert len(cues) == 3

def test_clean_removes_full_width_brackets():
    assert clean_text("（笑）我不知道。") == "我不知道。"
    assert clean_text("【音乐】") == ""


def test_clean_handles_dash_after_spaces():
    assert clean_text("  - ¿Vienes?") == "¿Vienes?"

def make(start, end):
    return Cue(start, end, "x.")


def test_scenes_empty():
    assert split_into_scenes([]) == []


def test_scenes_close_sentences_stay_together():
    scenes = split_into_scenes([make(0, 2), make(2.5, 4)])
    assert len(scenes) == 1


def test_scenes_long_silence_starts_new_scene():
    scenes = split_into_scenes([make(0, 2), make(10, 12)], min_lines=1)
    assert [len(s) for s in scenes] == [1, 1]


def test_scenes_respect_max_lines():
    sentences = [make(i, i + 0.5) for i in range(20)]
    assert [len(s) for s in split_into_scenes(sentences)] == [15, 5]


def test_tiny_scenes_merge_into_the_one_before():
    scenes = [[make(0, 1)] * 5, [make(0, 1)], [make(0, 1)] * 5]
    assert [len(s) for s in merge_small_scenes(scenes)] == [6, 5]


def test_merging_never_exceeds_max_lines():
    scenes = [[make(0, 1)] * 14, [make(0, 1)] * 2]
    assert [len(s) for s in merge_small_scenes(scenes)] == [14, 2]


def test_normal_scenes_are_left_alone():
    scenes = [[make(0, 1)] * 5, [make(0, 1)] * 6]
    assert [len(s) for s in merge_small_scenes(scenes)] == [5, 6]

def test_load_srt_reads_utf8_with_bom(tmp_path):
    path = tmp_path / "utf8.srt"
    path.write_bytes(SPANISH.encode("utf-8"))  # SPANISH starts with a BOM
    assert load_srt(str(path))[0].text == "¿Dónde dejaste las llaves del coche?"


def test_load_srt_falls_back_to_windows_encoding(tmp_path):
    path = tmp_path / "cp1252.srt"
    path.write_bytes("1\n00:00:01,000 --> 00:00:02,000\n¿Qué pasó?\n".encode("cp1252"))
    assert load_srt(str(path))[0].text == "¿Qué pasó?"


def test_decode_prefers_utf8():
    assert decode_subtitles("¿Dónde?".encode("utf-8"), "es") == "¿Dónde?"


def test_decode_spanish_windows_file():
    assert decode_subtitles("¿Dónde?".encode("cp1252"), "es") == "¿Dónde?"


def test_decode_simplified_chinese_file():
    assert decode_subtitles("我不知道".encode("gb18030"), "zh") == "我不知道"


def test_decode_traditional_chinese_file():
    assert decode_subtitles("我不知道".encode("big5"), "zh-TW") == "我不知道"
