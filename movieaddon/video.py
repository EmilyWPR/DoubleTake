from aqt.qt import QUrl, QWidget
from aqt.utils import qconnect, showWarning
from PyQt6.QtMultimedia import QAudioOutput, QMediaPlayer
from PyQt6.QtMultimediaWidgets import QVideoWidget

from .media import clip_range_ms

READY = (QMediaPlayer.MediaStatus.LoadedMedia, QMediaPlayer.MediaStatus.BufferedMedia)


class ClipVideo(QVideoWidget):
    """Shows a movie and plays one line of it at a time."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.player = QMediaPlayer(self)
        self.audio = QAudioOutput(self)
        self.player.setAudioOutput(self.audio)
        self.player.setVideoOutput(self)

        self.loaded = False
        self.pending: tuple[int, int] | None = None  # a request made before loading finished
        self.stop_at: int | None = None              # where the current line ends, in ms

        qconnect(self.player.mediaStatusChanged, self.on_status)
        qconnect(self.player.positionChanged, self.on_position)
        qconnect(self.player.errorOccurred, self.on_error)

    def load(self, path: str) -> None:
        self.loaded = False
        self.player.setSource(QUrl.fromLocalFile(path))

    def play_line(self, start: float, end: float) -> None:
        start_ms, end_ms = clip_range_ms(start, end)
        if not self.loaded:
            self.pending = (start_ms, end_ms)  # remember it for when loading finishes
            return
        self.stop_at = end_ms
        self.player.setPosition(start_ms)
        self.player.play()

    def stop(self) -> None:
        self.player.stop()

    # ---------- Slots ----------

    def on_status(self, status: QMediaPlayer.MediaStatus) -> None:
        if status in READY and not self.loaded:
            self.loaded = True
            if self.pending:
                start_ms, end_ms = self.pending
                self.pending = None
                self.play_line(start_ms / 1000, end_ms / 1000)

    def on_position(self, position: int) -> None:
        # Qt reports the position many times per second; pause once we pass the line's end
        if self.stop_at is not None and position >= self.stop_at:
            self.player.pause()
            self.stop_at = None

    def on_error(self, error, message: str) -> None:
        showWarning(f"The video couldn't be played:\n{message}")