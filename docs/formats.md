# File formats

## Text: `romfs/message/*.bin`
All game text is here: 191 files, 190 of them string files (`name_sort.bin` is a sort-key
table). Layout and control-code notation are documented in `tools/msg.py`. Strings are
UTF-16LE behind pointers. **File size matters**, see below. An unchanged rebuild of all 190
files is byte-identical (`python tools/msg.py baseline <message dir>`).

Buffer sizes (table at 0x6C197C in the program, three per mode, bytes):

| Mode | Mode file | Event files, together | 
|---|---|---|
| Labyrinth | `dungeon.bin`: 81,920 | 131,072 |
| Town | `ground.bin`: 90,112 | 262,144 |

A `dungeon.bin` that is too big fails without a message and **all** its text is blank: battle log,
item questions, explorers' lines. `build.py` therefore stops at 81,408 and 89,600 bytes and stores
equal strings once (`MsgFile.build(share=True)`), except in `common.bin`. 81,408 was tested on screen.
Event files stay loaded until the mode changes. Labyrinth: the worst case fits. Town: about 30
different quest or advice files opened in one visit could fill it (calculated, not seen).

`{C700}` is an optional break: if the line fits, both halves are joined. Put a space before it.

- `common.bin`: names, descriptions, menus, battle and system text (31,241 strings).
- `main*`, `sub01`, `tutorial_d`, `quest_script_*`, `information_script_*`, `fac_*`,
  `ground`, `dungeon`: story, quests, town and dungeon dialogue.
- `sfd_dummy_all`: every string in it also occurs in another file.
- Many strings marked `{D114}` or `{D115}` look unused or debug-only (inferred). They are
  translated anyway since 0.1.9.
- `romfs/message_debug/*.dbin` holds only message identifiers (ASCII), no text to translate.
- Compiled scripts (`romfs/script/**/*.lua`, Lua 5.1, 32-bit) hold 20 Japanese strings; three
  can reach the player. `tools/luatext.py list` shows them, `LINES` in it holds the English.
- The executable has only programmer error messages in Japanese (missing flag, menu error), so
  it is not patched. The Home Menu title in `exefs/icon.bin` is unchanged: Japanese, and
  "Sekaiju to Fushigi no Dungeon2" in the English slot.

Volume without `sfd_dummy_all` and the `{BDxx}` index prefix: 16,565 unique strings,
260,815 characters.

## Fonts: `romfs/font/*.dic` + `*.img`
`KAND` dictionaries list per-glyph width data, so the game already has a variable-width
font. Glyph sheets are `\0cte` textures. A `.dic` has the glyph count at 0x08 and 20-byte entries
from 0x10: code, x, y, width, height (u16), x offset, y offset (s16), advance (u16), two unused.
The original `sy12` draws g j p q y above the baseline; `tools/fontfix.py` lowers them with the
y offset, redraws i j l and sets one blank pixel before each letter (`tools/spacing.py`).
Monster, D.O.E. and effect names are cut after 10 characters (battle log, headers, effect window).
`tools/squeeze.py` joins letters into glyphs that count as one; run it to see the groups. The name table
is at places 2385-2904 of the order table in `common.bin`.

## Scripts: `romfs/script/**/*.lua`
Compiled Lua 5.1. They refer to text by hash.

## Textures (`romfs/image_2d/*.img`)
Header: `00 'cte'`, u32 format, width, height, bits per pixel, 0, data offset (0x80).
Pixels are in 8x8 Morton-order tiles, stored upside down. Formats seen: 2 RGB8, 3 RGBA8,
6 RGB565, 7 and 8 8-bit, 9 RGBA4, 10 RGB5A1; 4 and 5 look like ETC1 / ETC1A4 (by size).
`python tools/images.py sheet OUT.png REGEX` shows them. `build.py` writes them.

## Texture editing (added 2026-12-23)
- `python tools/images.py baseline` re-encodes every supported texture unchanged: 1,240
  identical, 0 differ. The other 30 (ETC1, formats 4 and 5) can be viewed but not written;
  none of them holds Japanese.
- `python tools/imgtext.py preview OUT.png [REGEX]` shows labels before and after;
  `build.py build VERSION` writes them to `romfs/image_2d/`.
- Label boxes (x, y, width, height, text) are listed in `work/ui/images.json`.

## Electronic manual: content 1, `romfs/Manual.bcma` (added 2026-12-23)

- A `darc` archive holding five LZ10-compressed `darc` archives: info, contents list, large
  pages, small pages, textures. Uncompressed parts rebuild byte for byte.
- Page text sits in `txt1` panes of `.bclyt` layouts, one pane per printed line. Every page
  exists in a large and a small version with different line breaks.
- `tools/manual.py` joins panes back into paragraphs by position and pane number, wraps the
  English over the same panes, and narrows the font when a paragraph is too long (lowest
  68%, three places). Links between paragraphs may not run back to an earlier sub-page.
- Text is drawn with the console's system font, which the game does not contain, so widths
  are estimates (Arial plus 10%).
- Commands: `roundtrip`, `check`, `preview PAGE OUT.png [large|small]`, `build VERSION`.

Food descriptions: 3 lines of 290 px. Guild and inn main buttons: about 110 px (16 px font); inn
Take Out buttons about 95 px, guild Manage buttons about 170 px, member buttons about 95 px.

`tools/popcheck.py` lists popup lines that are too wide; run it before every build.
`tools/choicecheck.py` does the same for answers to script questions (340 px, one line).
Text inside scripts loses plain spaces; `luatext.py` writes the blank glyph `SP` of `fontfix.py` instead.

## Test-only mods
`tools/playtest_mods/scenes.py list` names 179 scenes; `scenes.py A B C` makes `work/emulator/scenemod`,
where New Game plays those three instead of the opening. Best use:
`scenes.py m01_opening01 m01_opening02 SCENE`; other orders can stay black or skip a scene. `mkt.py` opens the town facilities and adds
money (`work/emulator/testmod`). Use them with `playtest.py run ... --build DIR`. Never ship either.
After runs named `work/emulator/runs/q_SCENE`, `tools/playtest_mods/boxes.py` collects each different
dialogue box into sheets (`box_N.png`), and `boxes_mid.py` does the same for lines on a black screen
(`mid_N.png`). To tell a test limit from a patch bug, run the scene in the Japanese game with only the
changed `script_entry_list.bin`.

`bossfloor.py` and `bossscene.py` change the first labyrinth's second floor and boss entrance.
`dunscene.py` plays labyrinth scenes on entry; it hangs on the floor card (5th labyrinth), because the
scenes need their own event floor. The same labyrinth without it plays normally.

`bossfloor.py N F` fills rows 0 to F of `random_formicary.bin`, but the 1st and 2nd labyrinths still
start on normal floors, so another table decides the first floors. The first real boss fight was reached on foot (2nd labyrinth, B7F).
`bossall.py` (boss row in all 42 tables of `random_formicary.bin`) and `bossfix.py` (floor 1 of
`formicary_fix_map.bin`) are loaded by the game but floor 1 stays an ordinary floor, also in a new game.
Quicker test starts: suspend in a labyrinth (menu, System, Suspend, left for YES), save the state with
`playtest.py --save`, then load it. A labyrinth floor is the same on every run with the same input.
Options pages change with left and right; A edits a value. Values have a fixed start position (`{C5xx:00yy}`,
yy = x) and must end by x = 212. Class descriptions: 214 px a line (12 px font).
Map header on the lower screen: 252 px before the START icon, shared by the labyrinth name and "B1F-4".
The 7th, 8th, 11th and 12th names, and the 6th from B10F, pass under the icon (up to about 25 px).

## Play copy
`tools/onefile.py build VERSION OUT.cxi` makes one patched game file (RomFS and its hashes rebuilt).
`tools/play.py setup DIR` installs a stand-alone copy with the game, as in `E:/Emu/Azahar`.
`work/emulator/play/Play EMD2.bat` starts a second Azahar with its own saves, sound on. `playtest.py`
never touches it. `python tools/play.py update VERSION` puts a newer build in and keeps the saves.

## Review tool

`tools/review.py dump REGEX OUT.txt` lists source and English side by side; `fix FIXES.txt`
applies `NUMBER|old|new` lines and refuses changes to control codes. Its width warning
assumes the 344 px dialogue box, so warnings on descriptions (12 px font) are expected.

## Limits measured on screen (0.1.10, Azahar)
Widths are pixels as counted by `build.measure`; a space is 6 px.

| Place | Limit |
|---|---|
| Dialogue | 338 px, 3 lines |
| Narration (`{C200}`) | 366 px, then 326 px; 2 lines |
| Centred message box | 340 px |
| Small popup (assume it unless seen otherwise) | 262 px, measured with ruler text |
| Popup on the lower screen (`{F27B:}`) | 285 px |
| Second menu button (studio, Sell) | about 134 px, sy16 |
| Monster Tome resistance | about 35 px, sy12 ("Norm") |
| Big numbers (`{B400}`...`{B401}`) | 1 px above small text; put `{C601:0002}` before, `{C600:0001}` after (line height + 1, line height) |
| Popup height code | `{C615:0016}` 1 line, `{C60B:000C}` 2, `{C602:0003}` 3 |
| Popup with YES / NO | `{C60B:000C}` 1 line, `{C602:0003}` 2; anything lower is covered by the buttons |
| Large popup | 351 px fits, measured with ruler text |
| Town menu / wharf menu / item actions | 120 / 100 / 85 px |
| Field submenus | 86 to 88 px (12 px font) |
| Item description | 290 px (12 px font), about 125 characters, 3 lines (2 for equipment) |
| Skill description | 284 px (12 px font), **77 characters** |
| Fort description | 3 lines, **63 characters** including line breaks |
| Effect (ailment, buff, meal) title / description | **10 characters**, an icon counts / 285 px, 3 lines (12 px font) |
| Skill name / class name in the header | 21 / 10 characters |

Character limits count line breaks and control codes. Extra characters are dropped silently.
The buffer was not located in the executable. Quest list titles: 193 px (12 px font).
Quest details: 4 lines of about 290 px; the box ends there, a hard cut was not tested.

- `{D700}`, `{D701}`: the engine prints a Japanese plural suffix. Never use them in English.
- `db24.dic` (floor title card) had few Latin letters. `tools/fontfix.py` adds them; an empty
  pixel in that font is 128, not 0.

## Playtest tool
`tools/tour.py [NAME ...]` records the town menus (state `town`, test copy) to `work/emulator/runs/q_NAME`;
`tools/screens.py OUTDIR LIST` keeps one picture of each different screen of the runs in LIST.
Tabs in Options and the Monster Tome turn with START + right, not R.

`tools/playtest.py run SCRIPT OUTDIR --from STATE --build DIR` plays input as an emulator movie
with volume 0. It turns the motion sensors off with a small executable patch, for testing only;
that patch is never part of a build.

### Walking through a labyrinth in tests

- `mkt.py`, then `easy.py` (monsters have 1 HP) and `nofortgate.py` (2nd labyrinth stairs do not insist on a
  fort). All three change only `work/emulator/testmod`.
- `walk.py STATE OUT MOVES [SAVESTATE]`: `u d l r` dash, `U D L R` one tap, `a` the A Button, `w` wait 6 s. The first
  tap may only turn the leader. With SAVESTATE it suspends at the end; stand beside the stairs, not on them, and
  with no monster near, or the save is lost.
- A floor is the same every time it is loaded from one saved state. A fort is finished on moving to the next floor.
- `bounce.py STATE N`: takes the stairs next to the leader N times, saving each time, and stops when a message is
  open. A D.O.E. moves only on some floor changes; waiting turns do not move it or change its route.
- `dungeon/monster_data_info.bin`: 140-byte records, HP at offset 4, then TP and the five stats.
  `dungeon/level_data_info.bin`: 313 creatures of 1984 bytes, rows of 20 bytes (u32 experience, then gains).

## Labyrinth floor table (`random_formicary.bin`)

2432 bytes per labyrinth, 24-byte rows. Byte 12 = 100 marks the boss row, byte 13 its fixed map. The row number is
not always the floor: labyrinth 2 has row 8, and its boss was met on B7F. Editing the table did not give a jump to a
boss floor; the playtest walked there with `tools/playtest_mods/walk.py`.

`stairscene.py` plays labyrinth functions or `tu_*_start` scenes when the leader steps on stairs. Scenes kept in
another labyrinth's `mainNN_d.lua` need that file and its `message/mainNN_d.bin` copied over the 2nd labyrinth's
(`main02_d`) in the test copy; a scene that is not loaded stops the ones after it.
