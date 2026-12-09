from aqt import mw
from aqt.qt import QAction
from aqt.utils import qconnect



def setup() -> None:
    from .clips import create_missing_clips
    from .importer import start_import  # imported here so tests don't load UI code
    from .scene_player import open_scene_player
    from .review import setup_review_hooks
    setup_review_hooks()

    # Let Anki's web views load our CSS and JS files
    mw.addonManager.setWebExports(__name__, r"web/.*\.(css|js)")

    for label, handler in [("Movie add-on: Import subtitles…", start_import),
                           ("Movie add-on: Scene Player", lambda: open_scene_player()),
                           ("Movie add-on: Create missing clips", create_missing_clips)]:
        action = QAction(label, mw)
        qconnect(action.triggered, handler)
        mw.form.menuTools.addAction(action)

    setup_review_hooks()  # add buttons and JS message handler to review screen


if mw is not None:
    setup()