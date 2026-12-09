import os

from aqt import mw
from aqt.qt import QFileDialog

ADDON = mw.addonManager.addonFromModule(__name__)
MEDIA_FILTER = "Media (*.mp4 *.mkv *.webm *.avi *.mov *.mp3 *.m4a *.wav *.ogg *.flac)"
AUDIO_EXTENSIONS = {".mp3", ".m4a", ".wav", ".ogg", ".flac"}

# Movies the user chose not to locate this session, so we don't keep asking
_declined: set[str] = set()

def is_audio_only(path: str) -> bool:
    return os.path.splitext(path)[1].lower() in AUDIO_EXTENSIONS

def resolve_movie(name: str) -> str | None:
    """Full path for a movie filename, asking the user once if it's unknown."""
    if not name or name in _declined:
        return None

    config = mw.addonManager.getConfig(ADDON) or {}
    paths = config.setdefault("media_paths", {})
    path = paths.get(name)
    if path and os.path.isfile(path):
        return path

    path, _ = QFileDialog.getOpenFileName(
        mw, f"Where is {name}? (Cancel to skip the video)", "", MEDIA_FILTER)
    if not path:
        _declined.add(name)
        return None
    paths[name] = path
    mw.addonManager.writeConfig(ADDON, config)
    return path