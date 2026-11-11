from movieaddon.detect import deck_name_from_media, find_subtitles


def test_finds_matching_subtitles(tmp_path):
    movie = tmp_path / "Sintel.mkv"
    movie.write_text("")
    (tmp_path / "Sintel.es.srt").write_text("")
    (tmp_path / "Sintel.en.srt").write_text("")
    assert find_subtitles(str(movie), "es") == str(tmp_path / "Sintel.es.srt")


def test_ignores_case_and_separator_style(tmp_path):
    movie = tmp_path / "My_Movie.mp4"
    movie.write_text("")
    (tmp_path / "my_movie_ZH.srt").write_text("")
    assert find_subtitles(str(movie), "zh") == str(tmp_path / "my_movie_ZH.srt")


def test_returns_none_when_nothing_matches(tmp_path):
    movie = tmp_path / "Sintel.mkv"
    movie.write_text("")
    assert find_subtitles(str(movie), "ja") is None


def test_deck_name_from_file_name():
    assert deck_name_from_media("C:/movies/El.Laberinto_del_Fauno.mkv") == \
        "Movies::El Laberinto del Fauno"