import os
import re


def find_subtitles(media_path: str, lang: str) -> str | None:
    """Look next to the movie for a matching subtitle file.

    For Sintel.mkv and lang "es", finds Sintel.es.srt, Sintel_es.srt, or Sintel-es.srt
    (ignoring upper/lowercase). Returns None if nothing matches.
    """
    folder, filename = os.path.split(media_path)
    base = os.path.splitext(filename)[0].lower()
    lang = lang.lower()
    wanted = {f"{base}{sep}{lang}.srt" for sep in (".", "_", "-")}
    for name in sorted(os.listdir(folder or ".")):
        if name.lower() in wanted:
            return os.path.join(folder, name)
    return None


def deck_name_from_media(media_path: str) -> str:
    """"El.Laberinto_del_Fauno.mkv" -> "Movies::El Laberinto del Fauno"."""
    base = os.path.splitext(os.path.basename(media_path))[0]
    title = re.sub(r"[._:]+", " ", base).strip()   # ":" would create extra sub-decks
    return f"Movies::{title}"

def scene_deck_name(deck_name: str, number: int, total: int) -> str:
    """"Movies::Sintel", 3, 120 -> "Movies::Sintel::Scene 003" (sorts correctly)."""
    width = max(2, len(str(total)))
    return f"{deck_name}::Scene {number:0{width}d}"