TAG_UNDERSTOOD = "movieaddon::understood"
TAG_MISSED = "movieaddon::missed"

_STATUS_TO_TAG = {"got": TAG_UNDERSTOOD, "missed": TAG_MISSED}
_OUR_TAGS = {tag.lower() for tag in _STATUS_TO_TAG.values()}


def status_from_tags(tags: list[str]) -> str:
    """"got", "missed", or "" if the line hasn't been rated."""
    lowered = {t.lower() for t in tags}   # Anki tags ignore upper/lowercase
    if TAG_MISSED in lowered:
        return "missed"
    if TAG_UNDERSTOOD in lowered:
        return "got"
    return ""


def tags_with_status(tags: list[str], status: str) -> list[str]:
    """Return the note's tags with our status tag set to `status`.

    Removes our old status tag first, so a line is never both "got" and "missed".
    The user's own tags are kept untouched.
    """
    result = [t for t in tags if t.lower() not in _OUR_TAGS]
    if status in _STATUS_TO_TAG:
        result.append(_STATUS_TO_TAG[status])
    return result