import html
import os

from anki.collection import Collection
from anki.notes import Note
from aqt import mw
from aqt.operations import CollectionOp
from aqt.utils import showWarning, tooltip

from .media import FfmpegNotFound, audio_clip_args, clip_name, cut_audio, find_ffmpeg
from .movies import resolve_movie
from .notetype import NOTETYPE_NAME


def cut_clip_for_note(col: Collection, note: Note, movie_path: str, ffmpeg: str) -> bool:
    """Cut this note's clip and fill its Audio field. Returns True if the note changed."""
    if note["Audio"]:
        return False
    start, end = float(note["Start"] or 0), float(note["End"] or 0)
    name = clip_name(movie_path, start, end)
    output = os.path.join(col.media.dir(), name)
    if not os.path.exists(output):
        cut_audio(audio_clip_args(ffmpeg, movie_path, start, end, output))
    note["Audio"] = f"[sound:{name}]"
    return True


def create_missing_clips() -> None:
    """Menu command: give every saved (unsuspended) line its audio clip."""
    try:
        ffmpeg = find_ffmpeg()
    except FfmpegNotFound as e:
        showWarning(str(e))
        return

    # "Audio:" with nothing after it means "the Audio field is empty"
    nids = mw.col.find_notes(f'"note:{NOTETYPE_NAME}" "Audio:" -is:suspended')
    if not nids:
        tooltip("Every saved line already has a clip.")
        return
    notes = [mw.col.get_note(nid) for nid in nids]

    # Find each movie on the main thread, since this may ask the user where it is
    movies = {name: resolve_movie(name)
              for name in {html.unescape(n["MediaFile"]) for n in notes}}

    def op(col: Collection):
        changed = [n for n in notes
                   if movies.get(html.unescape(n["MediaFile"]))
                   and cut_clip_for_note(col, n, movies[html.unescape(n["MediaFile"])], ffmpeg)]
        return col.update_notes(changed)

    CollectionOp(parent=mw, op=op).success(
        lambda _: tooltip("Missing clips created")).run_in_background()