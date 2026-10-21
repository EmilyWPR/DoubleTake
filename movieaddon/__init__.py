from aqt import mw
from aqt.qt import QAction
from aqt.utils import qconnect


def setup_menu() -> None:
    from .importer import start_import  # imported here so tests don't load UI code

    action = QAction("Movie add-on: Import subtitles…", mw)
    qconnect(action.triggered, start_import)
    mw.form.menuTools.addAction(action)


if mw is not None:
    setup_menu()