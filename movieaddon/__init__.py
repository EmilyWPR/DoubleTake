from aqt import mw
from aqt.qt import QAction
from aqt.utils import showInfo, qconnect


def say_hello() -> None:
    count = mw.col.card_count()
    showInfo(f"Movie add-on is alive! This profile has {count} cards.")

def setup_menu() -> None:
    action = QAction("Movie add-on: Hello", mw)
    qconnect(action.triggered, say_hello)
    mw.form.menuTools.addAction(action)

if mw is not None: #only true when Anki is running
    setup_menu()