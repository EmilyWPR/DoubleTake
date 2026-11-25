from movieaddon.ratings import (TAG_MISSED, TAG_UNDERSTOOD,
                                status_from_tags, tags_with_status)


def test_unrated_line_has_no_status():
    assert status_from_tags(["spanish", "sintel"]) == ""


def test_status_is_read_from_tags_ignoring_case():
    assert status_from_tags(["MovieAddon::Missed"]) == "missed"
    assert status_from_tags([TAG_UNDERSTOOD]) == "got"


def test_changing_status_replaces_the_old_tag():
    tags = tags_with_status(["sintel", TAG_MISSED], "got")
    assert tags == ["sintel", TAG_UNDERSTOOD]


def test_users_own_tags_are_kept():
    tags = tags_with_status(["my-tag", "favorite"], "missed")
    assert tags == ["my-tag", "favorite", TAG_MISSED]