import html
import json
import re

from aqt import mw
from aqt.qt import QDialog, QVBoxLayout
from aqt.sound import av_player
from aqt.utils import showInfo
from aqt.webview import AnkiWebView

from .notetype import NOTETYPE_NAME

ADDON = mw.addonManager.addonFromModule(__name__)
SOUND_RE = re.compile(r"\[sound:(.+?)\]")

BODY = """
<div id="app">
  <header>
    <h1 id="title"></h1>
    <button id="toggle">Hide translation</button>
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
        lines.append({
            "id": note.id,
            # Fields are stored HTML-escaped; undo that, since JS uses textContent
            "sentence": html.unescape(note["Sentence"]),
            "translation": html.unescape(note["Translation"]),
            "audio": match.group(1) if match else "",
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
        if cmd.startswith("play:"):
            index = int(cmd.split(":", 1)[1])
            clip = self.lines[index]["audio"]
            if clip:
                av_player.play_file(clip)  # change this to match what worked in Step 1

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