import html
import os

from anki.collection import AddNoteRequest, Collection, OpChanges
from aqt import mw
from aqt.operations import CollectionOp
from aqt.utils import showWarning, tooltip

from .import_dialog import ImportDialog
from .media import (FfmpegNotFound, audio_clip_args, clip_name, cut_audio, find_ffmpeg)
from .notetype import ensure_note_type
from .subtitles import (attach_translations, load_srt, merge_into_sentences,
                        prepare, split_into_scenes)
from .detect import scene_deck_name

def update_progress(done: int, total: int, cutting: bool) -> None:
    # The background thread can't touch the UI, so it asks the main thread to
    label = "Cutting audio" if cutting else "Adding lines"
    mw.taskman.run_on_main(
        lambda: mw.progress.update(label=f"{label} {done}/{total}",
                                   value=done, max=total))

def build_notes(col: Collection, media_path: str, target_path: str, native_path: str,
                lang: str, native_lang: str, deck_name: str, ffmpeg: str, start_suspended: bool, cut_clips: bool) -> OpChanges:
    """Runs in a background thread. Must not touch any UI."""
    sentences = merge_into_sentences(prepare(load_srt(target_path, lang)), lang=lang)

    translations = [""] * len(sentences)
    if native_path:
        translations = attach_translations(sentences, prepare(load_srt(native_path, native_lang)))

    model = ensure_note_type(col)
    media_dir = col.media.dir()  #Anki's media folder for this profile
    scenes = split_into_scenes(sentences)
    requests = []
    index = 0  # position in `sentences`, so we can find each translation
    for scene_number, scene in enumerate(scenes, start=1):
        deck_id = col.decks.id(scene_deck_name(deck_name, scene_number, len(scenes)))
        for sentence in scene:
            note = col.new_note(model)
            note["Sentence"] = html.escape(sentence.text)
            note["Translation"] = html.escape(translations[index])
            note["Start"] = f"{sentence.start:.3f}"
            note["End"] = f"{sentence.end:.3f}"
            note["Scene"] = str(scene_number)
            note["MediaFile"] = html.escape(os.path.basename(media_path))

            if cut_clips:
                #cut the clip unless it already exists from an earlier import
                name = clip_name(media_path, sentence.start, sentence.end)
                output = os.path.join(media_dir, name)
                if not os.path.exists(output):
                    cut_audio(audio_clip_args(ffmpeg, media_path,
                                            sentence.start, sentence.end, output))
                note["Audio"] = f"[sound:{name}]"

            requests.append(AddNoteRequest(note=note, deck_id=deck_id))
            index += 1
            if index % 10 == 0 or index == len(sentences):
                update_progress(index, len(sentences), cut_clips)

    changes = col.add_notes(requests)
    if start_suspended:
        # After add_notes, each note knows its new id, so we can find its cards
        card_ids = [cid for r in requests if r.note.id
                    for cid in col.card_ids_of_note(r.note.id)]
        col.sched.suspend_cards(card_ids)
    return changes


def start_import() -> None:
    try:
        ffmpeg = find_ffmpeg()
    except FfmpegNotFound as e:
        showWarning(str(e))
        return

    dialog = ImportDialog(mw)
    if not dialog.exec():   # exec() waits until the window closes; False means Cancel
        return
    s = dialog.settings()
    addon = __name__.split(".")[0]
    config = mw.addonManager.getConfig(addon) or {}
    config.setdefault("media_paths", {})[os.path.basename(s.media_path)] = s.media_path
    mw.addonManager.writeConfig(addon, config)
    start_suspended = config.get("start_suspended", True)
    native_lang = config.get("native_language", "en")

    # Cut every clip now only if lines won't wait in a suspended library
    cut_clips = not (start_suspended and config.get("clips_for_saved_only", True))

    CollectionOp(
        parent=mw,
        op=lambda col: build_notes(col, s.media_path, s.target_path, s.native_path,
                                   s.lang, native_lang, s.deck_name, ffmpeg, start_suspended, cut_clips),
    ).success(lambda _: tooltip("Import finished")).run_in_background()