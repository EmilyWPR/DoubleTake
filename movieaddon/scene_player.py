import html
import json
import re

from anki.consts import QUEUE_TYPE_SUSPENDED
from aqt import mw
from aqt.operations.note import update_note
from aqt.operations.scheduling import suspend_cards, unsuspend_cards
from aqt.qt import QDialog, QVBoxLayout
from aqt.sound import av_player
from aqt.utils import showInfo, showWarning
from aqt.webview import AnkiWebView
from aqt.operations import QueryOp

from .clips import cut_clip_for_note
from .media import find_ffmpeg
from .movies import is_audio_only, resolve_movie

from .notetype import NOTETYPE_NAME
from .ratings import status_from_tags, tags_with_status
from .video import ClipVideo
from .movies import resolve_movie

ADDON = mw.addonManager.addonFromModule(__name__)
SOUND_RE = re.compile(r"\[sound:(.+?)\]")

def save_setting(key: str, value) -> None:
    config = mw.addonManager.getConfig(ADDON) or {}
    config[key] = value
    mw.addonManager.writeConfig(ADDON, config)

BODY = """
<div id="app" class="layout-corner">
  <header>
    <h1 id="title"></h1>
    <div class="header-right">
      <span id="progress"></span>
      <button id="layout">Wide video</button>
      <button id="video-toggle">Hide video</button>
      <button id="toggle">Hide translation</button>
    </div>
  </header>
  <main>
    <div id="video-slot"></div>
    <div id="gutter-x" class="gutter"></div>
    <div id="gutter-y" class="gutter"></div>
    <section id="now">
      <div id="line-number"></div>
      <div id="sentence"></div>
      <div id="translation"></div>
      <div class="controls">
        <button id="prev">◀ Previous</button>
        <button id="replay">Replay</button>
        <button id="next">Next ▶</button>
      </div>
      <div class="ratings">
        <button id="missed">Didn't get it <kbd>1</kbd></button>
        <button id="got">Got it <kbd>2</kbd></button>
        <button id="save"><span id="save-label">Save to deck</span> <kbd>S</kbd></button>
        <button id="continue">Continue <kbd>Enter</kbd></button>
      </div>
    </section>
    <ol id="lines"></ol>
  </main>
</div>
"""


def load_lines(deck_name: str) -> list[dict]:
    """All movie notes in a deck (and its sub-decks), in the order they're spoken."""
    query = f'"deck:{deck_name}" "note:{NOTETYPE_NAME}"'
    notes = [mw.col.get_note(nid) for nid in mw.col.find_notes(query)]
    notes.sort(key=lambda n: float(n["Start"] or 0))
    lines = []
    for note in notes:
        match = SOUND_RE.search(note["Audio"])
        card_ids = mw.col.card_ids_of_note(note.id)
        lines.append({
            "id": note.id,
            # Fields are stored HTML-escaped; undo that, since JS uses textContent
            "sentence": html.unescape(note["Sentence"]),
            "translation": html.unescape(note["Translation"]),
            "audio": match.group(1) if match else "",
            "card_ids": card_ids,
            "status": status_from_tags(note.tags),
            "saved": any(mw.col.get_card(cid).queue != QUEUE_TYPE_SUSPENDED
                         for cid in card_ids),
            "start": float(note["Start"] or 0),
            "end": float(note["End"] or 0),
        })
    return lines


class ScenePlayer(QDialog):
    def __init__(self, deck_name: str, lines: list[dict], movie_path: str | None, start_note_id: int | None = None) -> None:
        super().__init__(mw)
        self.setWindowTitle(f"Scene Player – {deck_name}")
        self.resize(1200, 800)
        self.lines = lines
        self.movie_path = movie_path

        self.web = AnkiWebView(parent=self, title="movieaddon_scene_player")
        self.web.set_bridge_command(self.on_bridge_cmd, self)

        # The video is a child of the web view, so it floats on top of the page
        self.video: ClipVideo | None = None
        if movie_path:
            self.video = ClipVideo(self.web)
            self.video.hide()          # shown once JavaScript reports where it goes
            self.video.load(movie_path)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.web)

        base = f"/_addons/{ADDON}/web"
        self.web.stdHtml(BODY, css=[f"{base}/player.css"], js=[f"{base}/player.js"],
                         context=self)
        
        config = mw.addonManager.getConfig(ADDON) or {}
        payload = {
            "title": deck_name,
            "lines": lines,
            "hasVideo": movie_path is not None and not is_audio_only(movie_path),
            "layout": config.get("player_layout", "corner"),
            "startId": start_note_id,
            "autoplay": start_note_id is not None,
            "showVideo": config.get("show_video", True),
            "sizes": {"x": config.get("split_x", 65),
                      "y": config.get("split_y", 55)},
        }
        self.web.eval(f"loadScene({json.dumps(payload)});")

    def on_bridge_cmd(self, cmd: str) -> None:
        parts = cmd.split(":")
        kind = parts[0]

        if kind == "video":       # "video:x:y:width:height"
            self.place_video(*(int(p) for p in parts[1:5]))
            return
        if kind == "layout":      # "layout:corner"
            save_setting("player_layout", parts[1])
            return
        if kind == "sizes":       # "sizes:65.0:55.0"
            save_setting("split_x", float(parts[1]))
            save_setting("split_y", float(parts[2]))
            return
        if kind == "showvideo":   # "showvideo:1"
            save_setting("show_video", parts[1] == "1")
            return

        index = int(parts[1])
        line = self.lines[index]

        if kind == "play":
            if self.video:
                self.video.play_line(line["start"], line["end"])
            elif line["audio"]:
                av_player.play_file(line["audio"])
        elif kind == "rate":
            self.set_status(line, parts[2])
        elif kind == "save":
            self.set_saved(line, parts[2] == "1")

    def place_video(self, x: int, y: int, width: int, height: int) -> None:
        if not self.video:
            return
        if width <= 0 or height <= 0:
            self.video.hide()
            return
        # Anki lets users zoom web pages; CSS pixels must be scaled to match
        zoom = self.web.zoomFactor()
        self.video.setGeometry(round(x * zoom), round(y * zoom),
                               round(width * zoom), round(height * zoom))
        self.video.show()
        self.video.raise_()   # make sure it's on top of the web page

    def set_status(self, line: dict, status: str) -> None:
        note = mw.col.get_note(line["id"])
        note.tags = tags_with_status(note.tags, status)
        line["status"] = status
        update_note(parent=self, note=note).run_in_background()
        # Not understanding a line automatically makes it a flashcard
        if status == "missed" and not line["saved"]:
            self.set_saved(line, True)

    def set_saved(self, line: dict, saved: bool) -> None:
        line["saved"] = saved
        op = unsuspend_cards if saved else suspend_cards
        op(parent=self, card_ids=line["card_ids"]).run_in_background()
        if saved and not line["audio"] and self.movie_path:
            self.add_clip(line)   # it's a flashcard now, so it needs its clip

    def add_clip(self, line: dict) -> None:
        movie_path = self.movie_path

        def cut(col):             # background thread: run ffmpeg
            note = col.get_note(line["id"])
            cut_clip_for_note(col, note, movie_path, find_ffmpeg())
            return note

        def done(note) -> None:   # main thread: save the note
            match = SOUND_RE.search(note["Audio"])
            line["audio"] = match.group(1) if match else ""
            update_note(parent=self, note=note).run_in_background()

        QueryOp(parent=self, op=cut, success=done).failure(
            lambda e: showWarning(f"Couldn't create the audio clip:\n{e}")
        ).run_in_background()

    def closeEvent(self, event) -> None:
        av_player.stop_and_clear_queue()  # don't keep playing after the window closes
        if self.video:
            self.video.stop()
        super().closeEvent(event)

    def has_note(self, note_id: int) -> bool:
        return any(line["id"] == note_id for line in self.lines)

    def go_to_note(self, note_id: int) -> None:
        self.web.eval(f"goToNote({note_id});")


_player: ScenePlayer | None = None

def is_open() -> bool:
    return _player is not None and _player.isVisible()


def close_player() -> None:
    if is_open():
        _player.close()

def find_movie(deck_name: str) -> str | None:
    """Full path of the movie for this deck, or None to use audio clips only."""
    nids = mw.col.find_notes(f'"deck:{deck_name}" "note:{NOTETYPE_NAME}"')
    if not nids:
        return None
    return resolve_movie(html.unescape(mw.col.get_note(nids[0])["MediaFile"]))

def open_scene_player(deck_name: str | None = None,
                      start_note_id: int | None = None) -> None:
    global _player
    from .review import close_moment   # imported here to avoid a circular import
    close_moment()                     # only one viewer at a time
    if deck_name is None:
        deck_name = mw.col.decks.current()["name"]
    lines = load_lines(deck_name)
    if not lines:
        showInfo("This deck has no movie cards. Click a movie or scene deck first, "
                 "then open the Scene Player.")
        return
    if _player:
        _player.close()   # only one Scene Player at a time
    _player = ScenePlayer(deck_name, lines, find_movie(deck_name), start_note_id)
    _player.show()