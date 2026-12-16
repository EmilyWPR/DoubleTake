import html
import os
from dataclasses import dataclass

from aqt import mw
from aqt.qt import (QComboBox, QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
                    QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget)
from aqt.utils import qconnect

from .detect import deck_name_from_media, find_subtitles
from .notetype import NOTETYPE_NAME
from .subtitles import load_srt, prepare

ADDON = __name__.split(".")[0]  # this add-on's folder name, needed for config
LANGUAGES = [("Spanish", "es"), ("Chinese, simplified", "zh"), ("Chinese, traditional", "zh-TW"), ("Japanese", "ja"),
             ("English", "en"), ("French", "fr"), ("German", "de"),
             ("Korean", "ko"), ("Portuguese", "pt")]
MEDIA_FILTER = "Media (*.mp4 *.mkv *.webm *.avi *.mov *.mp3 *.m4a *.wav *.ogg *.flac)"
SUB_FILTER = "Subtitles (*.srt)"
OK = QDialogButtonBox.StandardButton.Ok
CANCEL = QDialogButtonBox.StandardButton.Cancel


@dataclass
class ImportSettings:
    media_path: str
    target_path: str
    native_path: str
    lang: str
    deck_name: str


class ImportDialog(QDialog):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Import a movie")
        self.setMinimumWidth(600)
        self.config = mw.addonManager.getConfig(ADDON) or {}

        # --- Widgets ---
        self.media_edit = QLineEdit()
        self.target_edit = QLineEdit()
        self.native_edit = QLineEdit()
        self.native_edit.setPlaceholderText("Optional")
        self.deck_edit = QLineEdit()
        # Subtitle paths autofill() put in, so a language change can swap them.
        # Files the user chose with Browse are never in here.
        self.auto_target: str | None = None
        self.auto_native: str | None = None
        self.auto_deck: str | None = None  # same idea for the deck name

        self.lang_combo = QComboBox()
        self.lang_combo.setEditable(True)  # lets users type any language code
        for label, code in LANGUAGES:
            self.lang_combo.addItem(f"{label} ({code})", code)
        index = self.lang_combo.findData(self.config.get("last_language", "es"))
        if index >= 0:
            self.lang_combo.setCurrentIndex(index)

        self.status = QLabel()
        self.status.setWordWrap(True)

        self.buttons = QDialogButtonBox(OK | CANCEL)
        self.buttons.button(OK).setText("Import")
        qconnect(self.buttons.accepted, self.accept)
        qconnect(self.buttons.rejected, self.reject)

        # --- Layout: a form with labels on the left, fields on the right ---
        form = QFormLayout()
        form.addRow("Movie or audio file:", self.with_browse(self.media_edit, self.browse_media))
        form.addRow("Language of the movie:", self.lang_combo)
        form.addRow("Subtitles in that language:",
                    self.with_browse(self.target_edit, lambda: self.browse_srt(self.target_edit)))
        form.addRow("Subtitles in your language:",
                    self.with_browse(self.native_edit, lambda: self.browse_srt(self.native_edit)))
        form.addRow("Deck name:", self.deck_edit)

        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.status)
        layout.addWidget(self.buttons)

        # --- Signals: re-check the form whenever anything changes ---
        for edit in (self.media_edit, self.target_edit, self.native_edit, self.deck_edit):
            qconnect(edit.textChanged, self.validate)
        qconnect(self.lang_combo.currentTextChanged, self.on_language_changed)
        self.validate()

    # ---------- Helpers ----------

    def with_browse(self, edit: QLineEdit, on_click) -> QWidget:
        """A text box with a Browse… button to its right."""
        row = QWidget()
        h = QHBoxLayout(row)
        h.setContentsMargins(0, 0, 0, 0)
        button = QPushButton("Browse…")
        qconnect(button.clicked, on_click)
        h.addWidget(edit)
        h.addWidget(button)
        return row

    def current_lang(self) -> str:
        text = self.lang_combo.currentText()
        # If the text still matches a list item, use its code; otherwise the user typed one
        if text == self.lang_combo.itemText(self.lang_combo.currentIndex()):
            return self.lang_combo.currentData()
        return text.strip().lower()

    # ---------- Slots ----------

    def browse_media(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Choose the movie or audio file", "", MEDIA_FILTER)
        if path:
            # Drop what was filled in for the previous movie (unless the user
            # changed it), so autofill() can fill in this movie's instead
            self.clear_autofilled_subtitles()
            if self.auto_deck and self.deck_edit.text() == self.auto_deck:
                self.deck_edit.clear()
                self.auto_deck = None
            self.media_edit.setText(path)
            self.autofill()

    def browse_srt(self, edit: QLineEdit) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Choose subtitles", "", SUB_FILTER)
        if path:
            edit.setText(path)
            # The user chose this file, so a language change must not clear it
            # (even if it's the same file autofill had picked)
            if edit is self.target_edit:
                self.auto_target = None
            else:
                self.auto_native = None

    def on_language_changed(self) -> None:
        # Drop subtitles filled in for the old language so autofill() can pick the new language's
        self.clear_autofilled_subtitles()
        self.autofill()
        self.validate()

    def clear_autofilled_subtitles(self) -> None:
        """Empty subtitle fields that still hold what autofill() put there.

        Fields the user changed by hand, or filled with Browse, are left alone.
        """
        if self.auto_target and self.target_edit.text() == self.auto_target:
            self.target_edit.clear()
            self.auto_target = None
        if self.auto_native and self.native_edit.text() == self.auto_native:
            self.native_edit.clear()
            self.auto_native = None

    def autofill(self) -> None:
        """Fill empty fields using files that sit next to the movie."""
        media = self.media_edit.text().strip()
        if not os.path.isfile(media):
            return
        if not self.target_edit.text():
            found = find_subtitles(media, self.current_lang())
            if found:
                self.target_edit.setText(found)
                self.auto_target = found
        native_lang = self.config.get("native_language", "en")
        if not self.native_edit.text() and native_lang != self.current_lang():
            found = find_subtitles(media, native_lang)
            if found:
                self.native_edit.setText(found)
                self.auto_native = found
        if not self.deck_edit.text():
            self.auto_deck = deck_name_from_media(media)
            self.deck_edit.setText(self.auto_deck)

    def validate(self) -> None:
        """Only enable Import when the form makes sense, and say what's missing."""
        problems = []
        if not os.path.isfile(self.media_edit.text().strip()):
            problems.append("Choose a movie or audio file.")
        if not os.path.isfile(self.target_edit.text().strip()):
            problems.append("Choose subtitles in the movie's language.")
        native = self.native_edit.text().strip()
        if native and not os.path.isfile(native):
            problems.append("The translation subtitle file can't be found.")
        if not self.deck_edit.text().strip():
            problems.append("Enter a deck name.")

        target = self.target_edit.text().strip()
        if native and native == target:
            problems.append("The two subtitle fields point to the same file.")

        self.buttons.button(OK).setEnabled(not problems)

        deck_name = self.deck_edit.text().strip()
        existing = None if problems else self.already_imported()
        if problems:
            message = problems[0]
        elif existing:
            message = (f'This movie is already in "{existing}". '
                       "Importing it again creates duplicate cards.")
        elif mw.col.decks.by_name(deck_name):
            message = ("This deck already exists. New cards will be added to it, "
                       "so importing the same movie again creates duplicates.")
        else:
            message = "Ready to import."
        self.status.setText(message)

    def accept(self) -> None:
        """Runs when Import is clicked: check the subtitles, remember the language, then close."""
        # Only the target file must have dialogue; the translation file is optional
        try:
            cues = prepare(load_srt(self.target_edit.text().strip(), self.current_lang()))
        except Exception as e:
            self.status.setText(f"Couldn't read that subtitle file: {e}")
            return
        if not cues:
            self.status.setText("No dialogue found in that subtitle file. "
                                "Check that it's an .srt file with spoken lines.")
            return

        self.config["last_language"] = self.current_lang()
        mw.addonManager.writeConfig(ADDON, self.config)
        super().accept()

    def settings(self) -> ImportSettings:
        return ImportSettings(
            media_path=self.media_edit.text().strip(),
            target_path=self.target_edit.text().strip(),
            native_path=self.native_edit.text().strip(),
            lang=self.current_lang(),
            deck_name=self.deck_edit.text().strip(),
        )

    def already_imported(self) -> str | None:
        """Name of a deck that already has cards from this movie, or None."""
        name = os.path.basename(self.media_edit.text().strip())
        if not name:
            return None
        # MediaFile is stored HTML-escaped (& -> &amp;), so search for it that way.
        # Then escape what Anki's search treats specially: _ and * are wildcards.
        stored = html.escape(name)
        for char in ("\\", "*", "_", '"'):
            stored = stored.replace(char, "\\" + char)
        nids = mw.col.find_notes(f'"note:{NOTETYPE_NAME}" "MediaFile:{stored}"')
        if not nids:
            return None
        card = mw.col.get_note(nids[0]).cards()[0]
        return mw.col.decks.name(card.current_deck_id())