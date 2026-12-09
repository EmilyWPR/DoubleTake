import html

from anki.cards import Card
from aqt import gui_hooks, mw
from aqt.qt import QDialog, Qt, QVBoxLayout
from aqt.reviewer import Reviewer
from aqt.sound import av_player
from aqt.utils import restoreGeom, saveGeom, tooltip

from . import scene_player
from .movies import resolve_movie
from .notetype import NOTETYPE_NAME
from .video import ClipVideo

ADDON = mw.addonManager.addonFromModule(__name__)

BUTTONS = """
<style>
  #doubletake-buttons { margin-top: 20px; display: flex; gap: 8px; justify-content: center; }
  #doubletake-buttons button { font-size: 14px; padding: 6px 14px; border-radius: 8px;
                               cursor: pointer; }
</style>
<div id="doubletake-buttons">
  <button onclick="pycmd('doubletake:watch')">Watch the moment</button>
  <button onclick="pycmd('doubletake:scene')">Open in Scene Player</button>
</div>
"""


def is_movie_card(card: Card) -> bool:
    return card.note_type()["name"] == NOTETYPE_NAME


# ---------- The floating video window ----------

class MomentWindow(QDialog):
    def __init__(self) -> None:
        super().__init__(mw)
        self.setWindowTitle("Double Take – Moment")
        self.setWindowFlag(Qt.WindowType.WindowStaysOnTopHint)
        # Don't steal keyboard focus, or Anki's review shortcuts (like Space) would stop working
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        self.video = ClipVideo(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.video)

        self.movie_path: str | None = None
        self.resize(480, 270)
        restoreGeom(self, "doubletake_moment")  # reopen where the user last left it

    def play(self, path: str, start: float, end: float) -> None:
        if path != self.movie_path:   # only reload when the movie changes
            self.movie_path = path
            self.video.load(path)
        self.show()
        self.video.play_line(start, end)

    def closeEvent(self, event) -> None:
        saveGeom(self, "doubletake_moment")
        self.video.stop()
        super().closeEvent(event)


_window: MomentWindow | None = None


def play_moment(card: Card) -> None:
    global _window
    note = card.note()
    path = resolve_movie(html.unescape(note["MediaFile"]))
    if not path:
        tooltip("No movie file for this card.")
        return
    scene_player.close_player()
    if _window is None:
        _window = MomentWindow()
    av_player.stop_and_clear_queue()  # don't play the audio clip and the movie at once
    _window.play(path, float(note["Start"] or 0), float(note["End"] or 0))


def close_moment() -> None:
    if _window:
        _window.close()


def open_scene_for(card: Card) -> None:
    # current_deck_id() gives the card's home deck, even when studying a filtered deck
    deck_name = mw.col.decks.name(card.current_deck_id())
    scene_player.open_scene_player(deck_name, start_note_id=card.nid)
    # open_scene_player closes the video window itself


# ---------- Hooks ----------

def add_buttons(text: str, card: Card, kind: str) -> str:
    """Filter: add our buttons to movie cards during review."""
    if kind.startswith("review") and is_movie_card(card):
        return text + BUTTONS
    return text   # filters must always return something


def on_js_message(handled: tuple[bool, object], message: str, context: object):
    """Filter: handle pycmd() messages from the review screen."""
    if not message.startswith("doubletake:") or not isinstance(context, Reviewer):
        return handled   # not ours: pass it along unchanged
    if context.card is None:
        return (True, None)

    action = message.split(":", 1)[1]
    if action == "watch":
        play_moment(context.card)
    elif action == "scene":
        open_scene_for(context.card)
    return (True, None)   # True means "handled, don't pass it on"


def on_show_question(card: Card) -> None:
    """Hook: whichever viewer is open follows the review."""
    if not is_movie_card(card):
        return

    # 1. Scene Player open: it's the active viewer
    if scene_player.is_open():
        if scene_player._player.has_note(card.nid):
            av_player.stop_and_clear_queue()
            scene_player._player.go_to_note(card.nid)
        return   # never open the video window on top of the Scene Player

    # 2. Video window open, or autoplay turned on: play this card's moment
    window_open = _window is not None and _window.isVisible()
    config = mw.addonManager.getConfig(ADDON) or {}
    if window_open or config.get("review_video_autoplay"):
        play_moment(card)


def setup_review_hooks() -> None:
    gui_hooks.card_will_show.append(add_buttons)
    gui_hooks.webview_did_receive_js_message.append(on_js_message)
    gui_hooks.reviewer_did_show_question.append(on_show_question)
    gui_hooks.reviewer_will_end.append(close_moment)