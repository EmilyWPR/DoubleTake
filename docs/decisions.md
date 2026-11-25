# Design decisions

## 2026-11: Video playback uses Qt Multimedia, not an HTML <video> element

**Tested:** Played Sintel.2010.720p.mkv (H.264, 5.1 audio) with QMediaPlayer and
QVideoWidget from Anki 26.09.3's debug console. Picture and sound both worked.

**Decision:** The Scene Player shows video in a QVideoWidget next to the web view.

**Why:** It plays the user's original file directly. An HTML <video> element would
need every movie converted to WebM, because Qt's built-in browser usually can't
play H.264, and would also need a local web server to deliver the file.

**Trade-off:** Subtitles appear below the video instead of on top of it, and
playback is controlled from Python instead of JavaScript.

**Gotcha:** QMediaPlayer loads asynchronously. Seeking before mediaStatusChanged
reports the media as loaded is silently ignored.