import html
import json
import re

from aqt import mw
from aqt.qt import QDialog, QVBoxLayout
from aqt.sound import av_player
from aqt.utils import showInfo
from aqt.webview import AnkiWebView
from anki.consts import QUEUE_TYPE_SUSPENDED
from aqt.operations.note import update_note
from aqt.operations.scheduling import suspend_cards, unsuspend_cards

from .ratings import status_from_tags, tags_with_status
from .notetype import NOTETYPE_NAME

ADDON = mw.addonManager.addonFromModule(__name__)
SOUND_RE = re.compile(r"\[sound:(.+?)\]")

BODY = """
<div id="app">
  <header>
    <h1 id="title"></h1>
    <div class="header-right">
      <span id="progress"></span>
      <button id="toggle">Hide translation</button>
    </div>
  </header>
  <main>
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
        })
    return lines


class ScenePlayer(QDialog):
    def __init__(self, deck_name: str, lines: list[dict]) -> None:
        super().__init__(mw)
        self.setWindowTitle(f"Scene Player – {deck_name}")
        self.resize(1000, 650)
        self.lines = lines

        self.web = AnkiWebView(parent=self, title="movieaddon_scene_player")
        self.web.set_bridge_command(self.on_bridge_cmd, self)  # receives pycmd() messages

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.web)

        base = f"/_addons/{ADDON}/web"
        self.web.stdHtml(BODY, css=[f"{base}/player.css"], js=[f"{base}/player.js"],
                         context=self)
        # json.dumps turns the Python list into valid JavaScript
        self.web.eval(f"loadScene({json.dumps({'title': deck_name, 'lines': lines})});")

    def on_bridge_cmd(self, cmd: str) -> None:
        # Messages look like "play:3", "rate:3:got", or "save:3:1"
        parts = cmd.split(":")
        kind, index = parts[0], int(parts[1])
        line = self.lines[index]

        if kind == "play" and line["audio"]:
            av_player.play_file(line["audio"])
        elif kind == "rate":
            self.set_status(line, parts[2])
        elif kind == "save":
            self.set_saved(line, parts[2] == "1")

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

    def closeEvent(self, event) -> None:
        av_player.stop_and_clear_queue()  # don't keep playing after the window closes
        super().closeEvent(event)


_player: ScenePlayer | None = None


def open_scene_player() -> None:
    global _player
    deck = mw.col.decks.current()
    lines = load_lines(deck["name"])
    if not lines:
        showInfo("This deck has no movie cards. Click a movie or scene deck first, "
                 "then open the Scene Player.")
        return
    _player = ScenePlayer(deck["name"], lines)
    _player.show()