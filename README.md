# Sangokushi IX with Power-Up Kit — English Translation

A fan translation of **Sangokushi IX with Power-Up Kit** (三國志IX with パワーアップキット,
Koei, 2004) for the PlayStation 2 into English. Sangokushi IX is the game released in the
West as *Romance of the Three Kingdoms IX*: you lead a warlord of late Han China, set
policies for your cities and officers in the Strategy Phase, and watch every force carry
out its orders at the same time in the Action Phase, with armies, tactics and
formations on one large map. The Power-Up Kit edition, which was only released in Japan,
adds new scenarios, Challenge Mode (short challenge scenarios and the Trial Stories, 32
stages in five chapters), an officer and item editor, and the import of
custom officers from *Romance of the Three Kingdoms VIII*.

> **This is a full machine translation.** All of the game's text was translated from
> Japanese by an AI model, not by a human translator, and it has not been
> proofread by a fluent Japanese speaker. Expect occasional mistranslations, awkward
> phrasing and inconsistent terms. Corrections are welcome.

> **This is a beta.** All of the game's text is in English and the main screens
> have been played through, but not every event and ending has been seen yet.
> Expect some text that is squeezed, cut short or wrapped oddly.

The names and game terms (officers, places, tactics, formations, items, titles) follow
the official English release, *Romance of the Three Kingdoms IX*, so the patch reads
like that game; all of the text itself is a new translation of the Japanese.

This repository contains the English text and the tools that build the patch.
It does **not** contain the game, any of its data, or the Japanese script — you need
your own copy of the game.

## Screenshots

| | | |
|:-:|:-:|:-:|
| ![Title](docs/screenshots/01_title.png) | ![Main menu](docs/screenshots/02_main_menu.png) | ![Scenario select](docs/screenshots/03_scenario_select.png) |
| Title screen | Main menu | Scenario select |
| ![Scenario description](docs/screenshots/04_scenario_description.png) | ![Advisor](docs/screenshots/05_advisor.png) | ![City commands](docs/screenshots/06_city_commands.png) |
| Scenario description | Advisor on the map | City commands |
| ![Officer list](docs/screenshots/07_officer_list.png) | ![Biography](docs/screenshots/08_biography.png) | ![Help](docs/screenshots/09_help.png) |
| Officer list | Biography | Help |
| ![Trial Story banner](docs/screenshots/10_trial_story_banner.png) | ![Create Officer](docs/screenshots/11_create_officer.png) | ![Name entry](docs/screenshots/12_name_entry.png) |
| Trial Story stage banner | Create Officer (editor) | Officer name entry |

## What's translated

- All of the game's message text: advisor and officer lines, reports, diplomacy,
  plots, battle and duel lines, historical and scenario events, the endings, help
  lines and the glossary, the tutorials, the challenge scenarios and the Trial Stories
- All 720 officer biographies
- All 20 scenario titles and descriptions, the tutorial, challenge and Trial Story
  descriptions and conditions
- Menus, labels, buttons, lists, info panels and system messages, including the
  Power-Up Kit editors and the gallery
- About 735 officer names and their courtesy names, provinces, areas, cities, forces,
  items, titles, ranks, tactics and formations; the random name tables for
  generated officers
- Graphics: the 34 Trial Story stage banners (with Stage Clear and Time Up), the
  Strategy Phase / Action Phase banners and the ability labels of the officer card,
  redrawn at build time with an original English font
- A proportional English font, with word wrapping
- Officer name entry in the letters A–Z and a–z (up to 4 letters per name part); the
  help glossary sorted in English alphabetical order

Long names and labels are shortened, or squeezed, where the game's boxes are too small.

## Applying the patch (players)

1. Download the release zip (`Sangokushi_9_PUK_English_v<version>.zip`) from the
   Releases page. It contains the patch, `sangokushi_9_puk_en_v<version>.xdelta`.
2. You need an unmodified ISO image of the Japanese DVD (serial `SLPM-65673`):

   | | |
   |---|---|
   | Size  | 2,496,921,600 bytes |
   | CRC32 | `774751B1` |
   | MD5   | `96c6875bd547a41d356fdb80f5d279f5` |
   | SHA-1 | `40d4915105bfb333db1435b48d667df02d24bc02` |

3. Apply it with an xdelta tool, e.g.
   [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher), or the command line:

   ```
   xdelta3 -d -s sangokushi_9_puk.iso sangokushi_9_puk_en_v<version>.xdelta sangokushi_9_puk_en_v<version>.iso
   ```

4. Open the patched .iso in PCSX2.

The patched image has the same serial, so it uses the same memory card saves as the
Japanese game.

## Bonus save (optional)

Some officers can only be registered with save data from other Koei games, by clearing
challenges, or by typing secret names in kanji (not possible with the English name
entry). The release page has a separate download,
`Sangokushi_9_PUK_English_bonus_save.zip`, with a play-data save in which they are
already registered and everything is unlocked. The game made this save itself.

- **40 officers registered** (40 of 100 slots): Da Qiao, Xiao Qiao, Diao Chan, Lu Lingqi,
  Cai Yan, Ma Yunlu, Huang Yueying; Lady Zou, Lady Zhen, Bao Sanniang, Hua Man, Dong Bai,
  Lady Fan, Xin Xianying, Xiahou Lingnu; and the 25 figures from other eras (Kong Qiu,
  Sun Bin, Xiang Ji, Liu Bang, Han Xin, Zhang Liang, Yue Fei, Genghis Khan and others).
  Bao Sanniang, Hua Man, Xin Xianying and Xiahou Lingnu have no portrait on the game disc
  (blank pictures), so the save gives them portraits from the custom officer set; these can
  be changed under Register New Officer > Edit > Face.
- **Unlocks**: the 5 extra What If scenarios and 2 extra Challenge scenarios, all movies
  and items in the Gallery, unlimited tactics and the higher stat / tactic caps in the
  officer editor, and the choice of starting place.

The zip contains `BISLPM-65673SAN9WPK.psu` (the save: import it with a memory card
manager, e.g. [mymcplus](https://github.com/thestr4ng3r/mymcplus) for PCSX2 card images,
or uLaunchELF on a PS2) and `Sangokushi_9_PUK_bonus.ps2` (a PCSX2 memory card that holds
only this save: put it in PCSX2's memcards folder and select it for slot 1).
Importing **replaces your own play data** (registered officers and unlocks): back it up
first. The registered officers can still be edited or deleted in the game.

The save is for the English patch: on the unpatched Japanese game it loads, but the
officers' names are blank.

## Building from source

Requirements: Python 3.10+, `xdelta3` (for the patch file).

```
python -m venv .venv
.venv/bin/pip install -r requirements.txt
cp /path/to/your/disc.iso sangokushi_9_puk.iso   # must match the checksums above
.venv/bin/python tools/setup.py                  # extracts script/ from your disc
.venv/bin/python tools/build.py                  # writes build/sangokushi_9_puk_en.iso + .xdelta
```

`tools/setup.py` checks the disc's SHA-1 and generates `script/`, the Japanese text
from your disc. `script/` and `build/` are never committed.
The build is reproducible: the same disc and sources give a byte-identical patch.

To make a release package, run `.venv/bin/python tools/package.py <version>` after building:
it writes `release/Sangokushi_9_PUK_English_v<version>.zip` with the versioned xdelta
patch and a plain-text README.txt. The disc image itself is never packaged.

## Repository layout

| Path | Contents |
|---|---|
| `tl/msg/` | English for the game's message file, by message id (`@id`, `@id.unit`) |
| `tl/rtdn/` | English officer biographies |
| `tl/elfstr/` | English for strings in the game program, by address |
| `tools/setup.py`, `tools/build.py` | Create `script/`; build the patched disc and the patch |
| `tools/tl.py` | Validates translations and checks line and page layout (`show`, `check`, `stats`) |
| `tools/iso.py`, `filetable.py`, `msgfile.py`, `msgscript.py`, `text.py`, `s9lz.py` | Disc image (ISO 9660 + UDF), the game's file table, message format, compression |
| `tools/elfseg.py`, `elfstr.py`, `asm.py`, `stackbuf.py`, `codefix.py` | English code and data segment, program strings, small code patches |
| `tools/vwf.py`, `latinfont.py`, `wrap.py`, `tokens.py`, `x11.py` | Proportional font (original stroke drawings), word wrapping, name tokens |
| `tools/colwidth.py`, `infopanel.py`, `boxes.tsv` | List column widths, info panel layouts, text box sizes |
| `tools/nameentry.py`, `helpindex.py` | English name entry, English glossary index |
| `tools/gfx.py` | Redrawn graphics |
| `tools/package.py` | Makes the release zip (patch + README.txt with checksums) |
| `tools/dev/`, `tools/emu/` | Development helpers (surveys, disassembly, PCSX2 automation) |

## Known issues

- **The movies keep their Japanese subtitles and captions** (event and scenario
  opening movies, the staff roll): they are part of the video.
- **Not every screen has been seen yet**: historical and court events and the endings
  were checked only through the same text boxes elsewhere in the game, not in play.
  Reports with a screenshot are welcome.
- The title-screen logo and the small logo on the main menu stay in Japanese.
- Officer name entry offers the letters A–Z and a–z instead of kanji, with up to 4
  letters for the surname and for the given name. The item name entry of the editor
  keeps its Japanese pages (full-width letters work there).
- The 25 secret officers that the Japanese game registers when their kanji names are
  typed in Create Officer cannot be made this way in English; they come with the
  bonus save, a separate download on the release page.
- Some labels are squeezed to fit narrow boxes, and some terms are shortened.
- Installing to the PlayStation 2 hard disk has not been tested.

Tested in PCSX2 only. Bug reports with a screenshot and where it happened are welcome.

## Credits

- Translation and hacking: [damon-daemon](https://github.com/damon-daemon)
- Sangokushi IX with Power-Up Kit © Koei Tecmo. This is an unofficial fan project, not
  affiliated with or endorsed by Koei Tecmo. Please support the official releases.

## License

The tools, fonts, documentation and English translation text in this repository
are released under the [MIT License](LICENSE). This covers only original work in
this repository: the game itself and all of its content (code, Japanese text,
graphics, audio) are copyright Koei Tecmo and are not included or licensed here.
