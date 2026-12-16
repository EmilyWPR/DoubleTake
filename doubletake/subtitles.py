import re
from dataclasses import dataclass

@dataclass
class Cue:
    start: float #seconds from start of the video
    end: float
    text: str

# Matches "00:12:04,000 --> 00:12:06,500" (some files use "." instead of ",")
TIME_RE = re.compile(
    r"(\d+):(\d{2}):(\d{2})[,.](\d{3})\s*-->\s*(\d+):(\d{2}):(\d{2})[,.](\d{3})"
)

@dataclass(frozen=True)
class LanguageRules:
    joiner: str = " "             # what goes between two merged lines
    endings: str = ".?!…。？！؟।"  # punctuation that ends a sentence


def to_seconds(h: str, m: str, s: str, ms: str) -> float:
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms) / 1000

#Parse
def parse_srt(text: str) -> list[Cue]:
    """Turn contents of an .srt file into a list of Cues"""
    text = text.replace("\r\n", "\n").strip() #Windows line endings
    blocks = re.split(r"\n\s*\n", text) #blank lines separate blocks
    cues = []
    for block in blocks:
        lines = block.split("\n")
        for i, line in enumerate(lines):
            match = TIME_RE.search(line)
            if match:
                parts = match.groups()
                start = to_seconds(*parts[0:4])
                end = to_seconds(*parts[4:8])
                #Everything after timestamp line is subtitle text
                body = " ".join(l.strip() for l in lines[i + 1:] if l.strip())
                if body:
                    cues.append(Cue(start, end, body))
                break
    return cues

# Older encodings that subtitle files often use, by language code, tried in
# order after UTF-8 fails. Anything not listed falls back to Windows-1252.
LEGACY_ENCODINGS = {
    "zh": ["gb18030", "big5"],     # simplified Chinese first
    "zh-tw": ["big5", "gb18030"],  # traditional Chinese first
    "zh-hk": ["big5", "gb18030"],
    "ja": ["cp932"],               # Japanese (Shift JIS)
    "ko": ["cp949"],               # Korean
    "ru": ["cp1251"],              # Cyrillic
    "uk": ["cp1251"],
}


def decode_subtitles(data: bytes, lang: str = "") -> str:
    """Decode a subtitle file's bytes, guessing older encodings by language."""
    try:
        return data.decode("utf-8-sig")  # also handles a leading BOM
    except UnicodeDecodeError:
        pass
    lang = lang.lower()
    candidates = LEGACY_ENCODINGS.get(lang, LEGACY_ENCODINGS.get(lang.split("-")[0], []))
    for encoding in candidates:
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    return data.decode("cp1252", errors="replace")


def load_srt(path: str, lang: str = "") -> list[Cue]:
    with open(path, "rb") as f:
        return parse_srt(decode_subtitles(f.read(), lang))

#Clean
def clean_text(text: str) -> str:
    """Remove formatting and non-dialogue from one subtitle line"""
    text = re.sub(r"<[^>]+>", "", text)              # <i>, </i>, <font color=...>
    text = re.sub(r"\{[^}]*\}", "", text)            # {\an8} position codes
    text = re.sub(r"[\[【][^\]】]*[\]】]", "", text)  # [música], 【音乐】
    text = re.sub(r"[(（][^)）]*[)）]", "", text)     # (risas), （笑）
    text = " ".join(text.split())                    # collapse extra spaces
    text = re.sub(r"^[-–—]\s*", "", text)            # leading dialogue dash
    return text

def prepare(cues: list[Cue]) -> list[Cue]:
    """Clean every cue and drop the ones that end up empty (like "[música]")."""
    result = []
    for cue in cues:
        text = clean_text(cue.text)
        if text:
            result.append(Cue(cue.start, cue.end, text))
    return result

#Merge into sentences

DEFAULT_RULES = LanguageRules()

# Keyed by ISO 639-1 code (the same codes Whisper and most tools use).
# Only languages that differ from the default need an entry.
LANGUAGE_RULES = {
    "zh": LanguageRules(joiner=""),
    "ja": LanguageRules(joiner=""),
    "th": LanguageRules(joiner=""),
    "el": LanguageRules(endings=".!;…"),  # ";" is the Greek question mark
}


def rules_for(lang: str) -> LanguageRules:
    """"zh-TW" and "zh" both use the "zh" rules."""
    return LANGUAGE_RULES.get(lang.split("-")[0].lower(), DEFAULT_RULES)


def ends_sentence(text: str, rules: LanguageRules) -> bool:
    stripped = text.rstrip(" \"'»”」』")
    return bool(stripped) and stripped[-1] in rules.endings

def merge_into_sentences(cues: list[Cue], lang: str = "en",
                         max_seconds: float = 10.0,
                         max_gap: float = 1.5) -> list[Cue]:
    rules = rules_for(lang)
    sentences = []
    current = None
    for cue in cues:
        if current is not None and cue.start - current.end > max_gap:
            sentences.append(current)
            current = None

        if current is None:
            current = Cue(cue.start, cue.end, cue.text)
        else:
            current = Cue(current.start, cue.end,
                          current.text + rules.joiner + cue.text)

        if ends_sentence(current.text, rules) or current.end - current.start >= max_seconds:
            sentences.append(current)
            current = None

    if current is not None:
        sentences.append(current)
    return sentences

#Match translations by timestamp
def overlap(a: Cue, b: Cue) -> float:
    """How many seconds two cues share on screen (0 if they don't touch)."""
    return max(0.0, min(a.end, b.end) - max(a.start, b.start))

def attach_translations(sentences: list[Cue], native: list[Cue]) -> list[str]:
    """For each sentence, return the native-language text shown at the same time."""
    buckets: list[list[str]] = [[] for _ in sentences]
    for n in native:
        # Give each native cue to the ONE sentence it overlaps most,
        # so the same translation never shows up on two cards
        best_index, best_overlap = None, 0.0
        for i, s in enumerate(sentences):
            o = overlap(s, n)
            if o > best_overlap:
                best_index, best_overlap = i, o
        if best_index is not None:
            buckets[best_index].append(n.text)
    return [" ".join(b) for b in buckets]

#splitting sentences into scenes
def merge_small_scenes(scenes: list[list[Cue]], min_lines: int = 4,
                       max_lines: int = 15) -> list[list[Cue]]:
    """Join scenes with fewer than min_lines onto the scene before them."""
    merged: list[list[Cue]] = []
    for scene in scenes:
        too_small = len(scene) < min_lines or (merged and len(merged[-1]) < min_lines)
        fits = merged and len(merged[-1]) + len(scene) <= max_lines
        if too_small and fits:
            merged[-1] = merged[-1] + scene
        else:
            merged.append(scene)
    return merged

def split_into_scenes(sentences: list[Cue], scene_gap: float = 4.0,
                      max_lines: int = 15, min_lines: int = 4) -> list[list[Cue]]:
    """Group sentences into scenes, then merge tiny scenes into the one before."""
    scenes: list[list[Cue]] = []   # finished scenes
    current: list[Cue] = []        # the pile we're building

    for sentence in sentences:
        if current:  # the first sentence has nothing before it to compare to
            silence = sentence.start - current[-1].end
            if silence > scene_gap or len(current) >= max_lines:
                scenes.append(current)   # set the full pile aside
                current = []             # start a fresh pile
        current.append(sentence)

    if current:  # don't forget the last pile!
        scenes.append(current)
    return merge_small_scenes(scenes, min_lines, max_lines)