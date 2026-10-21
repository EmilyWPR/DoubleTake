from anki.collection import Collection
from anki.models import NotetypeDict

NOTETYPE_NAME = "Movie Sentence (movieaddon)"
FIELDS = ["Sentence", "Translation", "Reading", "Audio",
          "Start", "End", "Scene", "MediaFile"]

FRONT = """<div class="sentence">{{Sentence}}</div>
{{Audio}}"""

BACK = """{{FrontSide}}
<hr id="answer">
<div class="translation">{{Translation}}</div>
<div class="reading">{{Reading}}</div>"""

CSS = """.card { font-family: system-ui, sans-serif; font-size: 24px; text-align: center; }
.translation { color: #444; font-size: 20px; }
.reading { color: #666; font-size: 18px; }
.nightMode .translation { color: #ccc; }
.nightMode .reading { color: #aaa; }"""


def ensure_note_type(col: Collection) -> NotetypeDict:
    """Return our note type, creating it the first time."""
    mm = col.models
    existing = mm.by_name(NOTETYPE_NAME)
    if existing:
        return existing

    model = mm.new(NOTETYPE_NAME)
    for name in FIELDS:
        mm.add_field(model, mm.new_field(name))

    template = mm.new_template("Listen")
    template["qfmt"] = FRONT   # front of the card
    template["afmt"] = BACK    # back of the card
    mm.add_template(model, template)

    model["css"] = CSS
    mm.add(model)
    return mm.by_name(NOTETYPE_NAME)