# Etrian Mystery Dungeon 2 — translation project

An open toolchain for translating **Sekaiju to Fushigi no Dungeon 2** (Nintendo 3DS,
CTR-P-BD5J, title ID `00040000001B2500`), plus the English translation built with it.

## Contribute

All the text a player normally reads is in English, but much of the game has not been
played through yet, and no human has proofread it against the Japanese so far. If you
want to contribute to this project or the next in any way — be it bug reports,
proofreading or playtesting — please join my Discord:

**[discord.gg/nZBZfTDfCP](https://discord.gg/nZBZfTDfCP)**

## Play it

**[Download v0.8.0](https://github.com/retro-trans/Etrian-Mystery-Dungeon-2/releases/tag/v0.8.0)**, the first
public release: all the text a player normally reads is in English.

### Apply

You need your own copy of the Japanese game as a **decrypted `.cxi`** (the main content of the
digital version). Encrypted files, and `.cia` or `.3ds` files, do not match the patch.

| Your file | Patch |
|---|---|
| Japanese version, CTR-P-BD5J, decrypted `.cxi`, 878,178,304 bytes | `EMD2-English-v0.8.0.xdelta` |

Its SHA-256 must be `099ee9e6a96ee3d7d38d2169e9cb764cc9d55905a20095406a627c97967474c2`.
[docs/source.md](docs/source.md) records how this copy was decrypted; another tool can set a header
byte differently, and then the checksum does not match.

Use [Retro Trans](https://github.com/retro-trans/retro-trans-tools), or apply the patch with
DeltaPatcher or xdelta3:

```sh
xdelta3 -d -s "my_game.cxi" EMD2-English-v0.8.0.xdelta "EMD2-English-v0.8.0.cxi"
```

Open the new `.cxi` in the Azahar emulator. It was tested in Azahar 2127.1.1. **It has not been tested
on a real 3DS**, and a console cannot run a `.cxi` directly. If you build the translation yourself,
you also get a `luma` folder for Luma3DS game patching, which is untested too.

## Translate it

Fork it to fix the English, or to take the game into another language. Start with
**[docs/formats.md](docs/formats.md)** for the control codes, fonts and the width of each
text box.

You need Python 3.8 or later with Pillow and NumPy, and Windows, because the picture text
is drawn with Windows fonts. You also need a decrypted copy of the game's main content
(content 0) that you dumped yourself:

```sh
python tools/ctr3ds.py extract my_game.cxi --out work/source/content0   # unpack your copy
python tools/build.py restore                                           # English + your Japanese text -> units.json
#   ... edit the "en" fields in work/translation/en/units.json ...
python tools/popcheck.py                                                # popup lines that are too wide
python tools/choicecheck.py                                             # answers that are too wide
python tools/build.py build 0.2.0                                       # patch -> work/output/
```

The build stops if a control code is missing, a letter has no glyph or a file outgrows the
game's buffer, and it reads every message file back to compare. Before you commit, run
`python tools/strip_jp.py`: it updates the `*.en.json` files, which hold no Japanese.

You need your own copy of the game. This repository contains no game image, no game data
and no dump of the original Japanese script. The tools read those from your copy.

## What is here

| Path | Contents |
|---|---|
| `docs/formats.md` | **start here** — text files, control codes, fonts, pictures and measured text limits |
| `docs/source.md` | the exact game version this was made from, with checksums |
| `tools/build.py` | restore, report on and build the translation |
| `tools/ctr3ds.py` | read-only unpacker for 3DS images |
| `tools/` | the rest: font, picture, script and manual editors, checkers, and the scripted playtest runner |
| `work/translation/en/*.en.json` | the English translation, by file and string ID |
| `work/glossary/` | 2,134 terms: classes, skills, items, monsters, quests |
| `work/ui/images.json` | position and text of every relabelled picture |
| `BASE_RULES.md` | the rules this translation follows |
| `CHANGELOG.md` | every build, what changed, and what broke |

## Do not sell this

This translation is free. Do not sell it, and do not sell anything made with it - no
pre-patched game images, no loaded SD cards or consoles, no paywalled or ad-gated
downloads.

It is an unofficial fan translation of a game Atlus, Sega and Spike Chunsoft own. Selling
it takes money for work that was given away, and it is the surest way to get a project like
this shut down.

The tools, documentation and English text are under the [MIT License](LICENSE). It does not
cover the game.

## Credits

| Role | |
|---|---|
| Project lead | pow |
| Proofreading | *none yet — volunteers welcome* |

Translation passes, tooling and reverse engineering were done with Claude (Anthropic),
directed by pow. The translation is machine-produced and then edited. The English title
logo was generated as an image, using the first game's English logo as a reference.

Many names follow the [Mystery Dungeon Franchise Wiki](https://mysterydungeonwiki.com/wiki/Etrian_2:Classes);
the rest were translated for this project. Playtesting uses the
[Azahar](https://github.com/azahar-emu/azahar) emulator.

## Status

The translation is a work in progress. `CHANGELOG.md` is the honest record, including the
builds that broke something and why.

**Translated:** story, quests, menus, items, skills, monsters, dungeon messages, tutorials,
picture text and the title logo.

**Still in Japanese on purpose:** the kana and kanji name-entry keys, programmer error
messages and the title on the HOME Menu.

**Seen in English so far, in an emulator:** the opening, the town and its menus, the first
two labyrinths, parts of the third and fourth, building a fort, and most story scenes of
chapters 2 to 9, viewed one at a time with test shortcuts.

**Not tested yet:** the story played in order, a fort battle, bosses other than the second
labyrinth's, the electronic manual inside the game, and real hardware.

The electronic manual is translated here, but it is not in the released patch: it lives in a
separate part of the title, outside the `.cxi`.

### Human proofreading

Every line is machine-translated first and then went through machine review passes
(accuracy, editing for clarity and character voice, proofreading). So far **no lines** have
been read by a human against the Japanese.
