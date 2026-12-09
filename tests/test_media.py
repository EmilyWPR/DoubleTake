from doubletake.media import audio_clip_args, clip_name, clip_range_ms


def test_clip_is_padded_on_both_sides():
    args = audio_clip_args("ffmpeg", "movie.mkv", 10.0, 12.0, "out.mp3", pad=0.25)
    assert args[args.index("-ss") + 1] == "9.750"
    assert args[args.index("-t") + 1] == "2.500"


def test_clip_never_starts_before_zero():
    args = audio_clip_args("ffmpeg", "movie.mkv", 0.1, 2.0, "out.mp3", pad=0.25)
    assert args[args.index("-ss") + 1] == "0.000"
    assert args[args.index("-t") + 1] == "2.250"


def test_clip_name_is_repeatable_and_unique():
    a = clip_name("C:/movies/Sintel.mkv", 10.0, 12.0)
    assert a == clip_name("C:/movies/Sintel.mkv", 10.0, 12.0)
    assert a != clip_name("C:/movies/Other.mkv", 10.0, 12.0)
    assert a.endswith(".mp3") and " " not in a

def test_clip_range_is_padded_and_in_milliseconds():
    assert clip_range_ms(10.0, 12.0, pad=0.25) == (9750, 12250)


def test_clip_range_never_starts_before_zero():
    assert clip_range_ms(0.1, 2.0, pad=0.25) == (0, 2250)
