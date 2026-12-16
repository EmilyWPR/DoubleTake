# Double Take

Double Take is a free, open-source Anki add-on for learning a language from the dialogue in movies, shows, and audio. Import a video or audio file with its subtitles, watch it scene by scene, and mark each line as understood or missed. Only the lines you struggled with become flashcards, each with its own audio clip and a link back to that moment in the movie.

![The Scene Player](docs/scene-player.png)

## What it does

- **Turns a movie into scene decks.** Import a video or audio file with its subtitles, and Double Take splits the dialogue into sentences and groups them into scene sub-decks.
- **Comprehension first.** Every line starts in a suspended library. Lines you mark "Didn't get it" or save become flashcards; the rest stay out of your reviews.
- **Scene Player.** Watch a scene with the original line and its translation, jump to any line, replay it, and rate it, all inside Anki.
- **Movie moments in reviews.** During review, "Watch the moment" plays the card's line from the movie, and "Open in Scene Player" jumps to that line in its scene.
- **Works with audio files too:** podcasts, audiobooks, and course recordings.
- **Cards work on your phone.** Each saved card has a normal audio clip, so it plays on AnkiMobile and AnkiDroid.
- **Any language.** Chinese, Japanese, and Thai lines are joined without spaces, and sentence endings like 。？！ and ؟ are recognized.
- **Offline and private.** Your files never leave your computer.

## Requirements

- **Anki desktop.** Tested with Anki 26.09.3 (Python 3.13, Qt 6.11). Older versions may work but are untested.
- **ffmpeg**, installed and available from the command line. Double Take uses it to cut audio clips. See Installation below.
- **A video or audio file** you legally have on your computer. Video: .mp4, .mkv, .webm, .avi, .mov. Audio: .mp3, .m4a, .wav, .ogg, .flac.
- **Subtitles** in the language you're learning, as an .srt file. Subtitles in your own language are optional and give each card a translation. No subtitles? See "No subtitles? Use Subtitle Edit" below.

Double Take has been tested on Windows. macOS and Linux should work but haven't been tested yet.

## Installation

### 1. Install the add-on

**From AnkiWeb (recommended):**

1. In Anki, open **Tools → Add-ons → Get Add-ons…**
2. Enter the code: ***Coming soon. For now, install from a release file.***
3. Restart Anki.

**From a release file:**

1. Download the latest `.ankiaddon` file from the [GitHub Releases page](https://github.com/EmilyWPR/double-take/releases).
2. Double-click it, or in Anki open **Tools → Add-ons → Install from file…** and choose it.
3. Restart Anki.

### 2. Install ffmpeg

Open a terminal and run the command for your system:

| System | Command |
| --- | --- |
| Windows (PowerShell) | `winget install Gyan.FFmpeg` |
| macOS ([Homebrew](https://brew.sh)) | `brew install ffmpeg` |
| Ubuntu / Debian | `sudo apt install ffmpeg` |

Then open a **new** terminal and run `ffmpeg -version`. If it prints version information, it worked.

Restart Anki after installing ffmpeg. Programs only see newly installed tools after they restart; if Anki still can't find ffmpeg, restart your computer.

## Quick start

1. **Put your files in one folder,** with subtitles named after the movie plus a language code:
   - `MyMovie.mkv`
   - `MyMovie.es.srt` (the language you're learning)
   - `MyMovie.en.srt` (your language, optional)
2. In Anki, open **Tools → Double Take: Import movie…**
3. Choose the movie's language, then click **Browse…** and pick the movie. The subtitle fields and deck name fill in automatically. Click **Import**.
4. On the deck list, click the movie's deck (or one of its scenes), then open **Tools → Double Take: Scene Player**.
5. Watch each line and rate it: press **1** for *Didn't get it* or **2** for *Got it*.
6. Study as usual. The lines you didn't get are now flashcards with audio.

## Importing a movie

Open **Tools → Double Take: Import movie…** The **Import** button stays grayed out until the form is complete, and the message under the form tells you what's still missing.

| Field | What to choose |
| --- | --- |
| Movie or audio file | The video or audio file. It stays where it is; Double Take never copies it. |
| Language of the movie | Pick from the list or type any language code, such as `fr` or `ko`. |
| Subtitles in that language | An .srt file in the language you're learning. Required. |
| Subtitles in your language | An .srt file used for translations. Optional. |
| Deck name | Where the scenes go, such as `Movies::MyMovie`. Filled in from the file name. |

### Automatic subtitle detection

When you pick a movie, Double Take looks in the same folder for subtitles named after it, and ignores upper/lowercase. For `MyMovie.mkv` in Spanish, any of these work: `MyMovie.es.srt`, `MyMovie_es.srt`, `MyMovie-es.srt`. This is the same naming many video players use. Your own language's file is found the same way, using the `native_language` setting.

### How lines become cards

1. **Cleaning.** Formatting tags, position codes, sound descriptions like `[música]` or `（笑）`, and leading dialogue dashes are removed. Lines that end up empty are dropped.
2. **Sentences.** Subtitle lines are joined until a sentence ends with punctuation, after a pause of more than 1.5 seconds, or after about 10 seconds.
3. **Translations.** Each line in your language is matched to the sentence it overlaps most in time.
4. **Scenes.** A new scene starts after 4 or more seconds of silence, or after 15 sentences. A scene with fewer than 4 lines is merged into the scene before it, as long as the result stays at 15 lines or fewer. Scenes become sub-decks: `Movies::MyMovie::Scene 01`, `Scene 02`, and so on. A long movie with over 99 scenes gets three digits, so scenes stay in order.

### The library: cards start suspended

Imported cards start **suspended**, so they won't appear in your reviews. A line becomes a flashcard when you mark it *Didn't get it* or *Save to deck* in the Scene Player. Audio clips are only cut for those saved lines, which keeps imports fast and your collection small. To get every line as a card instead, turn off `start_suspended` (see Settings).

### Warnings

- **This movie is already in a deck.** Importing the same movie again creates duplicate cards.
- **This deck already exists.** New cards will be added to it.

Both are warnings only; you can still import.

## The Scene Player

Click a movie deck or one of its scenes, then open **Tools → Double Take: Scene Player**. You can also open it from a card during review (see the next section). The first time, Double Take asks where the movie file is and remembers it on this computer. Cancel to use the audio clips only.

The current line and its translation are shown under the video, and every line in the scene is listed on the right. Click any line to play it; playback pauses at the end of the sentence.

### Rating lines

| Button | Key | What happens |
| --- | --- | --- |
| Didn't get it | 1 | Marks the line as missed and makes it a flashcard. Stays on the line so you can replay it. |
| Got it | 2 | Marks the line as understood and plays the next line. It stays out of your reviews. |
| Save to deck | S | Makes the line a flashcard without rating it. Press again to remove it. |
| Continue | Enter | Moves to the next line without rating. |
| Replay | Space | Plays the current line again. |
| Previous / Next | Arrow keys | Moves between lines. |

Ratings are saved as tags (`doubletake::understood` and `doubletake::missed`), so you can find them in Browse. Every change can be undone with **Edit → Undo** in the main window. The header shows how many lines you've rated and says *Scene complete!* when you've rated them all.

### Layout

- **Video in corner / Wide video** switches between the video at the top left with the line list running full height, and a wide video across the top.
- **Drag the handles** between the panels to resize them.
- **Hide video** turns the player audio-only. The sound still comes from the movie, so timing stays exact.
- **Hide translation** hides your language everywhere, for listening practice.

Your layout, panel sizes, and video choice are remembered.

## Studying in reviews

Double Take cards play their audio clip like any Anki card. On the desktop, two buttons appear under each Double Take card during review:

- **Watch the moment** plays the card's line from the movie in a small video window. The window stays on top and reopens where you last left it. It doesn't take keyboard focus, so your review shortcuts keep working.
- **Open in Scene Player** opens the card's scene with that line selected and playing.

Only one of the two is open at a time; opening one closes the other. Whichever is open **follows your reviews**: when the next card appears, it plays that card's line. The Scene Player follows cards from the scene it has open.

To have the video window open on every card automatically, turn on `review_video_autoplay` (see Settings).

### On your phone

AnkiMobile and AnkiDroid can't run add-ons, so the buttons don't appear there. Your cards still sync and play their audio clips normally.

### Cards without audio

If you make lines into flashcards outside the Scene Player, for example by unsuspending them in Browse, they won't have audio clips yet. Run **Tools → Double Take: Create missing clips** to add them.

## No subtitles? Use Subtitle Edit

Double Take needs an .srt file for the language you're learning. [Subtitle Edit](https://github.com/SubtitleEdit/subtitleedit) is a free, open-source subtitle editor that can make one for you, plus fix and convert the ones you have.

### Generate subtitles from audio

1. Install Subtitle Edit and open your video or audio file.
2. Open **Video → Speech to text (Whisper)…** (older versions call it **Audio to text (Whisper)**).
3. Choose an engine, a model, and the language of the audio. Larger models are more accurate but slower. The first run downloads what it needs.
4. Turn on post-processing if offered. Double Take relies on punctuation to find where sentences end.
5. Generate, then check a few lines by ear. Speech recognition makes mistakes, especially with names and background music.
6. Save as **SubRip (.srt)**, named after your file, such as `MyPodcast.es.srt` next to `MyPodcast.mp3`.

Expect transcription to take a while, roughly as long as the audio itself on many computers.

### Other uses

- **Make a translation.** Whisper can translate speech straight into English subtitles. Machine translation isn't perfect, but it gives you a translation file when none exists.
- **Fix subtitles that are out of sync.** Subtitles made for a different release of a movie can be off by a few seconds. Use the **Synchronization** menu to shift all lines earlier or later.
- **Convert other formats.** Double Take reads .srt only. Open .ass or .vtt files and save them as SubRip (.srt).

### Tips for Chinese

- Check speech-to-text results for a mix of traditional and simplified characters.
- Choose **Chinese, simplified** or **Chinese, traditional** as the movie's language when importing, so lines are joined without spaces and older subtitle files are read correctly.

## Settings

Open **Tools → Add-ons**, select Double Take, and click **Config**. Most settings are also changed from the add-on's own buttons and remembered automatically.

| Setting | Default | What it does |
| --- | --- | --- |
| `native_language` | `"en"` | Language code of your translation subtitles, used to find files like `MyMovie.en.srt`. |
| `last_language` | `"es"` | The movie language selected last time. Set by the import window. |
| `start_suspended` | `true` | Imported lines stay out of reviews until you save them. Set to `false` to get every line as a card. |
| `clips_for_saved_only` | `true` | Cut audio clips only for saved lines. Applies when `start_suspended` is on. |
| `review_video_autoplay` | `false` | Open the video window and play the moment on every Double Take card. |
| `player_layout` | `"corner"` | Scene Player layout: `"corner"` or `"stacked"` (wide video). |
| `show_video` | `true` | Show the video in the Scene Player, or play audio only. |
| `split_x`, `split_y` | `65`, `55` | Scene Player panel sizes, in percent. Set by dragging the handles. |
| `media_paths` | `{}` | Where each movie file is on this computer. Filled in automatically. |

## Legal use

Double Take is a study tool for media you already have. It works only with files on your computer. It does not download, decrypt, or record anything from streaming services, and it does not support copy-protected (DRM) files.

- **Use media you legally have.** Bring your own legally obtained files.
- **Keep movie decks to yourself.** Decks with clips from copyrighted films or shows are for personal study. Don't share them on AnkiWeb Shared Decks or elsewhere.
- **Free media to start with:** the Blender Foundation's open movies, such as [Sintel](https://durian.blender.org/download/) (licensed CC BY, with subtitles in several languages), public-domain films, and your own recordings.

This section is general information, not legal advice.

## Troubleshooting

| Problem | What to do |
| --- | --- |
| "ffmpeg was not found" | Install ffmpeg (see Installation), then restart Anki. If it still isn't found, restart your computer. |
| The Double Take menu items are missing | Check **Tools → Add-ons** to make sure Double Take is enabled, then restart Anki. If Anki showed an error at startup, include it in a bug report. |
| "The video couldn't be played" | Check that the file plays in a normal video player. If it does, please report the file format in a GitHub issue. |
| Asked where the movie is again | The movie was moved or renamed. Choose it again and the new location is remembered. Cancel to use audio clips only. |
| Translations are on the wrong lines | The two subtitle files were made for different releases. Shift one with Subtitle Edit (see above). |
| Sentences are split in odd places | The subtitles are missing punctuation, so sentences are split by pauses instead. Add punctuation in Subtitle Edit before importing. |
| Chinese or Japanese lines have spaces in them | Choose **Chinese** (simplified or traditional) or **Japanese** as the movie's language when importing. |
| A card has no audio | Run **Tools → Double Take: Create missing clips**. |
| Every line appears twice | The movie was imported twice. Delete the extra deck. |
| Chinese text turns into nonsense characters | Pick the right Chinese option when importing: Chinese, simplified or Chinese, traditional. Older subtitle files use a different encoding for each. |

## Contributing

Bug reports, ideas, and pull requests are welcome.

- **Report a bug** on [GitHub Issues](https://github.com/EmilyWPR/double-take/issues). Include your Anki version (**Help → About**), your operating system, and the steps that cause the problem.
- **Add your language.** If sentences in your language are joined or split wrongly, add an entry to `LANGUAGE_RULES` in `doubletake/subtitles.py` with a test in `tests/test_subtitles.py`. Native speakers catch details no one else will.
- **Read the design notes** in `docs/decisions.md` before changing how video playback works.

### Development setup

You'll need Python 3.13 (64-bit, matching Anki's), Git, and ffmpeg.

1. Clone the repository and create a virtual environment:

```
git clone https://github.com/EmilyWPR/double-take.git
cd double-take
py -3.13 -m venv .venv
.venv\Scripts\activate
pip install "aqt[qt6]" mypy pytest
```

On macOS or Linux, use `python3.13 -m venv .venv` and `source .venv/bin/activate`.

2. Link the add-on folder into Anki's add-ons folder, so Anki loads your working copy:

| System | Command |
| --- | --- |
| Windows (Command Prompt) | `mklink /J "%APPDATA%\Anki2\addons21\doubletake" "C:\path\to\double-take\doubletake"` |
| macOS | `ln -s "$PWD/doubletake" ~/Library/Application\ Support/Anki2/addons21/doubletake` |
| Linux | `ln -s "$PWD/doubletake" ~/.local/share/Anki2/addons21/doubletake` |

3. In Anki, create a separate profile for testing (**File → Switch Profile → Add**) so bugs never touch your real decks.
4. Run the tests with `pytest`. The subtitle, media, detection, and rating logic is tested without Anki running.
5. Restart Anki to load your changes. The debug console (**Ctrl+Shift+;**) is useful for trying Anki's API.

### Project layout

| File | What it does |
| --- | --- |
| `subtitles.py` | Parses, cleans, and merges subtitles; matches translations; splits scenes. No Anki code. |
| `media.py` | Builds ffmpeg commands and clip names. |
| `detect.py` | Finds subtitle files and builds deck names. |
| `ratings.py` | Status tags for understood and missed lines. |
| `importer.py`, `import_dialog.py` | The import window and creating notes. |
| `notetype.py` | The Double Take note type and card template. |
| `scene_player.py`, `web/` | The Scene Player window and its HTML, CSS, and JavaScript. |
| `video.py` | Plays one line of a movie at a time with Qt Multimedia. |
| `review.py` | Buttons, the video window, and following reviews. |
| `movies.py`, `clips.py` | Finding movie files and cutting missing clips. |

### Ideas for future work

- Generating subtitles with Whisper from inside the add-on
- Pinyin for Chinese cards
- The Scene Player following reviews across scenes

## Credits

Double Take builds on ideas from tools the language-learning community has relied on for years:

- [subs2srs](https://subs2srs.sourceforge.net/), the original tool for turning subtitles into flashcards with audio
- [movies2anki](https://github.com/kelciour/movies2anki) by kelciour, for studying movies with Anki
- [asbplayer](https://github.com/killergerbah/asbplayer), for its clickable subtitle list and sentence mining
- [Language Reactor](https://www.languagereactor.com), for dual subtitles while watching

It uses [Anki](https://apps.ankiweb.net)'s add-on API, [ffmpeg](https://ffmpeg.org) for audio clips, and Qt Multimedia for video. Test footage: *Sintel* © Blender Foundation, licensed CC BY.

## License

Double Take is free software, released under the GNU Affero General Public License v3.0 or later (AGPL-3.0-or-later), the same license as Anki. See `LICENSE`.

Created by EmilyWPR.
