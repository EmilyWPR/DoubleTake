import html
import os

from anki.collection import AddNoteRequest, Collection, OpChanges
from aqt import mw
from aqt.operations import CollectionOp
from aqt.qt import QFileDialog
from aqt.utils import getText, showWarning, tooltip

from .media import (FfmpegNotFound, audio_clip_args, clip_name, cut_audio, find_ffmpeg)
from .notetype import ensure_note_type
from .subtitles import (attach_translations, load_srt, merge_into_sentences,
                        prepare, split_into_scenes)

def update_progress(done: int, total: int) -> None:
    # The background thread can't touch the UI, so it asks the main thread to
    mw.taskman.run_on_main(
        lambda: mw.progress.update(label=f"Cutting audio {done}/{total}",
                                   value=done, max=total))

def build_notes(col: Collection, media_path: str, target_path: str, native_path: str,
                lang: str, deck_name: str, ffmpeg: str) -> OpChanges:
    """Runs in a background thread. Must not touch any UI."""
    sentences = merge_into_sentences(prepare(load_srt(target_path)), lang=lang)

    translations = [""] * len(sentences)
    if native_path:
        translations = attach_translations(sentences, prepare(load_srt(native_path)))

    model = ensure_note_type(col)
    media_dir = col.media.dir()  #Anki's media folder for this profile
    requests = []
    index = 0  # position in `sentences`, so we can find each translation
    for scene_number, scene in enumerate(split_into_scenes(sentences), start=1):
        deck_id = col.decks.id(f"{deck_name}::Scene {scene_number:02d}")
        for sentence in scene:
            #cut the clip unless it already exists from an earlier import
            name = clip_name(media_path, sentence.start, sentence.end)
            output = os.path.join(media_dir, name)
            if not os.path.exists(output):
                cut_audio(audio_clip_args(ffmpeg, media_path,
                                          sentence.start, sentence.end, output))

            note = col.new_note(model)
            note["Sentence"] = html.escape(sentence.text)
            note["Translation"] = html.escape(translations[index])
            note["Audio"] = f"[sound:{name}]"
            note["Start"] = f"{sentence.start:.3f}"
            note["End"] = f"{sentence.end:.3f}"
            note["Scene"] = str(scene_number)
            note["MediaFile"] = html.escape(os.path.basename(media_path))
            requests.append(AddNoteRequest(note=note, deck_id=deck_id))
            index += 1
            if index % 10 == 0 or index == len(sentences):
                update_progress(index, len(sentences))

    return col.add_notes(requests)


def start_import() -> None:
    try:
        ffmpeg = find_ffmpeg()
    except FfmpegNotFound as e:
        showWarning(str(e))
        return

    media_path, _ = QFileDialog.getOpenFileName(
        mw, "Choose the movie or audio file", "",
        "Media (*.mp4 *.mkv *.webm *.avi *.mov *.mp3 *.m4a *.wav *.ogg *.flac)")
    if not media_path:
        return
    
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
        op=lambda col: build_notes(col, media_path, target_path, native_path,
                                   lang.strip(), deck_name.strip(), ffmpeg),
    ).success(lambda _: tooltip("Import finished")).run_in_background()