import html

from anki.collection import AddNoteRequest, Collection, OpChanges
from aqt import mw
from aqt.operations import CollectionOp
from aqt.qt import QFileDialog
from aqt.utils import getText, tooltip

from .notetype import ensure_note_type
from .subtitles import (attach_translations, load_srt, merge_into_sentences,
                        prepare, split_into_scenes)


def build_notes(col: Collection, target_path: str, native_path: str,
                lang: str, deck_name: str) -> OpChanges:
    """Runs in a background thread. Must not touch any UI."""
    sentences = merge_into_sentences(prepare(load_srt(target_path)), lang=lang)

    translations = [""] * len(sentences)
    if native_path:
        translations = attach_translations(sentences, prepare(load_srt(native_path)))

    model = ensure_note_type(col)
    requests = []
    index = 0  # position in `sentences`, so we can find each translation
    for scene_number, scene in enumerate(split_into_scenes(sentences), start=1):
        deck_id = col.decks.id(f"{deck_name}::Scene {scene_number:02d}")
        for sentence in scene:
            note = col.new_note(model)
            note["Sentence"] = html.escape(sentence.text)
            note["Translation"] = html.escape(translations[index])
            note["Start"] = f"{sentence.start:.3f}"
            note["End"] = f"{sentence.end:.3f}"
            note["Scene"] = str(scene_number)
            requests.append(AddNoteRequest(note=note, deck_id=deck_id))
            index += 1

    return col.add_notes(requests)


def start_import() -> None:
    """Runs on the main thread: asks the user for files and settings."""
    target_path, _ = QFileDialog.getOpenFileName(
        mw, "Subtitles in the language you're learning", "", "Subtitles (*.srt)")
    if not target_path:
        return

    native_path, _ = QFileDialog.getOpenFileName(
        mw, "Optional: subtitles in your language (Cancel to skip)", "", "Subtitles (*.srt)")

    lang, ok = getText("Language code of the movie (es, zh, ja...):", parent=mw, default="es")
    if not ok or not lang.strip():
        return

    deck_name, ok = getText("Deck name:", parent=mw, default="Movies::Test Movie")
    if not ok or not deck_name.strip():
        return

    CollectionOp(
        parent=mw,
        op=lambda col: build_notes(col, target_path, native_path,
                                   lang.strip(), deck_name.strip()),
    ).success(lambda _: tooltip("Import finished")).run_in_background()