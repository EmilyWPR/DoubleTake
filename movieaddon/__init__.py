from aqt import mw
from aqt.qt import QAction
from aqt.utils import showInfo, qconnect


def say_hello() -> None:
    count = mw.col.card_count()
    showInfo(f"Movie add-on is alive! This profile has {count} cards.")


action = QAction("Movie add-on: Hello", mw)
qconnect(action.triggered, say_hello)
mw.form.menuTools.addAction(action)