import hashlib
import os
import shutil
import subprocess
import sys

PAD = 0.25  # seconds of extra audio on each side so words aren't cut off


class FfmpegNotFound(Exception):
    pass


def find_ffmpeg() -> str:
    path = shutil.which("ffmpeg")  # searches PATH, like typing "ffmpeg" in a terminal
    if not path:
        raise FfmpegNotFound("ffmpeg was not found. Install it, then restart Anki.")
    return path


def clip_name(media_path: str, start: float, end: float) -> str:
    """A safe, unique, repeatable filename for one clip."""
    base = os.path.splitext(os.path.basename(media_path))[0]
    safe = "".join(c if c.isascii() and c.isalnum() else "_" for c in base)[:30]
    digest = hashlib.sha1(f"{base}|{start:.3f}|{end:.3f}".encode()).hexdigest()[:10]
    return f"doubletake_{safe}_{digest}.mp3"


def audio_clip_args(ffmpeg: str, source: str, start: float, end: float,
                    output: str, pad: float = PAD) -> list[str]:
    """Build the ffmpeg command. Kept separate so we can test it without ffmpeg."""
    clip_start = max(0.0, start - pad)       # can't start before 0:00
    duration = (end + pad) - clip_start
    return [
        ffmpeg, "-y", "-loglevel", "error",
        "-ss", f"{clip_start:.3f}",          # before -i = fast seek
        "-i", source,
        "-t", f"{duration:.3f}",             # how long the clip is
        "-map", "0:a:0",                     # first audio track only
        "-vn",                               # no video
        "-ac", "2",                          # mix 5.1 surround down to stereo
        "-c:a", "libmp3lame", "-q:a", "4",   # mp3, good quality, small file
        output,
    ]


def cut_audio(args: list[str]) -> None:
    # On Windows, stop a black console window from flashing for every clip
    flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
    subprocess.run(args, check=True, capture_output=True, creationflags=flags)

def clip_range_ms(start: float, end: float, pad: float = PAD) -> tuple[int, int]:
    """Start and end of a padded clip, in milliseconds (what QMediaPlayer uses)."""
    start_ms = max(0, round((start - pad) * 1000))
    end_ms = round((end + pad) * 1000)
    return start_ms, end_ms