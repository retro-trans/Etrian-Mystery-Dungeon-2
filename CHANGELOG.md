# Changelog

Builds are numbered 0.x.y, starting at 0.1.0.

## 0.8.0 — 2026-12-26 (first release, for the Azahar emulator; not tested on hardware)
- Same game files as 0.1.28, byte for byte. The version number marks the first release.
- Released as one xdelta patch for the decrypted `.cxi`. The electronic manual is not in it, because it is a separate
  part of the title.
- `tools/onefile.py` creates its output folder.

## 0.1.28 — 2026-12-25 (local build, checked in the Azahar emulator, not on hardware)
- **Numbers level with their text:** the game's bold number font sits one pixel above the small text. English now lowers
  the number by one with the game's own height code: storage and stored money at the inn, explorers and Guild Cards at
  the guild, "Number held" in the shop, and the eight records on the Guild Card.
- "Price" and "Total" stay as they were: the "en" beside "Price" is a picture at the number's height, and "Total" could
  not be checked.
- Only `message/common.bin` and `message/ground.bin` differ from 0.1.27; untested on real hardware.
- For contributors: `tools/build.py restore` recreates the working file from the published English and your own copy of
  the game. A clean copy of the repository rebuilt this version byte for byte. `tools/strip_jp.py` had stopped early
  and left some of the English files here out of date; fixed.

## 0.1.27 — 2026-12-25 (local build, skill screen checked in the Azahar emulator, not on hardware)
- **Even letter heights in the small font:** b, d, t, m, n, o, r, g, p, q and y were drawn one row too short in the
  original font. Each now repeats one straight row, so it matches its neighbours. Y, 2, 3, 4 and 5 lost a pale row
  sticking out on top, and the feet of A and 4 are clearer. Widths are unchanged, so no text moved.
- Only `font/sy12.img` differs from 0.1.26. Same size and format as the original; untested on real hardware.
- `tools/playtest.py`: new `--game FILE` option, and the test window now opens minimised.

## 0.1.26 — 2026-12-25 (local build, partly tested in the Azahar emulator, not on hardware)
- **Missing spaces fixed:** three questions written inside the game's scripts lost their spaces ("Whatwillyoudo?" in the
  white snake scene, chapter 6; Traore's question after the ending; a stairs question). They now use a blank glyph
  drawn in the slot of an unused kanji. Seen on screen for Traore's question only.
- Two answers shortened: "I'll keep adventuring here for now" had spilled out of its box, and "Behead the snake, save
  Nadhica" had touched the edge. Measured only, not seen on screen.
- New tool: `tools/choicecheck.py` lists script answers that are too wide. 21 answers, none too wide.
- Real hardware: the changed font sheets and scripts are untested there, as in earlier builds.
- **One patched file:** `onefile/EMD2-English-0.1.26.cxi` holds the game with the English inside, made by the new
  `tools/onefile.py`. An unchanged rebuild equals the original byte for byte; all 3,262 files and all hashes were
  checked. Started once in Azahar without the patch folder: the opening is in English. The electronic manual is not
  in it. Its signature no longer matches, so it is for emulators; not tried on hardware.

## 0.1.25 — 2026-12-25 (local build, partly tested in the Azahar emulator, not on hardware)
- Monster Tome: "Normal" was cut off in the last cell of the resistance row. It is now "Norm", seen on screen.
  "Tough" was also wider than its cell and is now "Hard", there and in the tutorial about resistances (measured only).
- The unrelated "Normal" that 0.1.24 shortened by mistake is back.
- `work/ui/playthrough/` holds one picture of each different screen from the test runs, with a README.

## 0.1.24 — 2026-12-25 (local build, partly tested in the Azahar emulator, not on hardware)
- **Cut-off text fixed**, found on a tour of the town menus:
  - Studio, Sell: the storage choices ("Storage: Weapons" and so on) ran past the button. They now read "Weapons",
    "Armor", "Extras", "Supplies" and "Materials", as in the Buy menu. Seen on screen (Materials was not listed).
  - Rename: the warning about offensive content was wider than its box. Seen on screen.
  - Monster Tome: this build tried to shorten "Normal" in the resistance row but changed the wrong text. Fixed in 0.1.25.
- Measured too wide and shortened, not seen on screen: two popups about rewards sent to storage, the popup about saving
  a Guild Card QR Code, another warning about offensive content, and a fort battle popup that had grown from two
  lines to three ("You won! Take the stairs to rejoin the main party").
- `tools/popcheck.py` now also checks popups on the lower screen (285 px).
- Seen on screen for the first time or again with the current font: all four Options tabs, storing money and items,
  saving, forging and fusion explanations and lists, facility levels, subclass explanation, removing an explorer,
  Guild Card, message log.
- New tools: `tools/tour.py` opens the town menus one by one, `tools/screens.py` keeps one picture of each different
  screen, `tools/playtest_mods/popshow.py` shows chosen popups in the test copy. Pictures: `work/ui/playthrough/`.
- Not tested: a fort battle being fought, bosses other than the 2nd labyrinth's, the story played in order, the
  manual, a real 3DS.

## 0.1.23 — 2026-12-25 (local build, partly tested in the Azahar emulator, not on hardware)
- Five fort battle popups reworded: "You won the defense!" is now "You won the battle!" (two messages), "Take the
  stairs onward?" is now "Take these stairs?" (two), and "Is it okay?" is now "Leave?". Widths measured, not seen
  on screen.
- Seen on screen: the 4th labyrinth entered from the wharf; its fort and D.O.E. tutorial with pictures; buying a
  Basic Fort, the finished fort and its floor; sending a member there and calling them back; the labyrinth map;
  "A D.O.E. appeared near the fort!"; the tutorial that starts when a D.O.E. is on the party's floor. All fit.
- This was played with test-only changes (weak monsters, story and fort checks skipped). None are in the build.
- Not tested: a fort battle being fought. A D.O.E. came near the fort but did not enter it in about 45 floor changes.
  Also not tested: the other bosses, the story played in order, the manual, a real 3DS.

## 0.1.22 — 2026-12-25 (local build, partly tested in the Azahar emulator, not on hardware)
- **Stairs question corrected:** "Take the stairs to the next floor?" also appeared when going back up. It now
  reads "Take these stairs to another floor?".
- The members posted at a fort are now called the "defense force" everywhere ("The defense found items!" and
  "the defense team" are gone); one fort message is now "Returning to the main party".
- 20 popups had a doubled centring code, now single as in the Japanese. Only the reward screen's was seen on screen.
- Seen on screen: the first real boss fight, Shellbeast in the 2nd labyrinth (B7F): the warning before the
  floor, "Go on / Stay here", the entrance, battle log, victory, result and reward screens, and Nadhica's
  scene at the wharf afterwards. Also the new stairs question.
- This was played with test-only changes (weak monsters, story and fort checks skipped). None are in the build.
- "Nice work Rewards" on the reward screen is the game's own English artwork and is unchanged.
- Checked after the build (no change needed): all 40,605 strings read back from the finished files equal the
  translation. Characters from the Japanese set remain only in the 270 name-entry keys and in 289 long names, where
  they are slots redrawn as groups of English letters.
- All labyrinth tutorials not met in play were shown one by one with a test-only script: forts, D.O.E.s and fort
  battles, blast skills, hunger, Skill Point and Spread Tiles, gathering, rescue, Geomagnetic Pole, resistances,
  turning skills off, natural recovery. All fit. The power spot tutorial overlapped the status bar in this
  test; it normally plays between floors, where it was not seen.
- Not tested: the other bosses, a fort battle being fought, the story played in order, the manual, a real 3DS.

## 0.1.21 — 2026-12-25 (local build, partly tested in the Azahar emulator, not on hardware)
- **YES and NO covered the second line of some questions.** Eight are moved up: stairs to the next floor,
  stairs back to town, Geomagnetic Pole, record your adventure, invite an explorer, add to the party now,
  finish registering, really discard. The two stairs questions were seen on screen, the other six not.
- "The fort on B1F-4 is finished!" touched the right edge of its box; it now sits in the middle.
- Fort reminder at the stairs: a missing full stop added (this last change was not looked at on screen).
- Seen on screen: a fort finished, a member sent to it, called back and given fort equipment; the reminder
  to build a fort; the tutorials about Crystal Tiles, dashing and moving diagonally; choosing a target for
  an ally; a sleep trap and a Light Switch; the skull floor warnings; the 2nd labyrinth from B1F to B5F.
- This was played with test-only changes (weak monsters, one story check skipped). None are in the build.
- Not tested: real boss fights, fort battles, the story played in order, the manual, a real 3DS.

## 0.1.20 — 2026-12-24 (local build, partly tested in the Azahar emulator, not on hardware)
- **Options screen:** two camera settings were cut off ("Always f") and "Interrupt for Allies" lost its
  end. They are now "Near" and "Far", and "Give Ally Orders". The third camera setting and the two Y Button
  settings were also too long and are now "Automatic", "Corners" and "Straight". The help text on that
  screen explains "Automatic" and "Corners".
- Landsknecht class description: the full stop at the end was cut off; the last lines are reworded.
- Wharf, labyrinth conditions: "No Food Effects" ran over the box edge, now "No Food Effect".
- Seen on screen with this build: all four option pages ("Automatic", "Corners" and "Straight" only
  measured), Look Around, Suspend and loading a suspended game, Give Up Exploring, registering an explorer,
  Manage Members and its "To Fort" lists. Seen on 0.1.19: a new game from the first scene to the 1st and
  5th labyrinths.
- Tried and not reached: sending a member to a fort (a fort is finished only after walking to the next
  floor, not by leaving and coming back) and a real boss fight (level 1 parties fall on the first floor).
  The popups for sending members pass the width check but have not been seen.
- Not tested: real boss fights, fort battles, the story played in order, the manual, a real 3DS.

## 0.1.19 — 2026-12-24 (local build, partly tested in the Azahar emulator, not on hardware)
- **Monster names were cut after 10 characters in the battle log** ("Flying Liz used Dive Kick!"). All long
  monster and D.O.E. names now show in full. `tools/squeeze.py` picks groups of letters that count as one
  character, and `tools/fontfix.py` draws them in blank space of the font sheets (sy12, sy16), in place
  of rare kanji that no text of the game uses.
- The same method brings back most full effect names shortened in 0.1.18. Only names too wide for the
  effect list stay short, such as "Elem Def↑".
- Seen on screen: "Flying Lizard" in the battle log, "Attack Fish" in the effect window, the 6th and 9th
  labyrinths, and fights on the first floor. The other names are checked by the tool only.
- Known: on the lower screen, long labyrinth names (from the 6th on) reach the START icon in the map
  header, so the floor number at the end can be hidden. The upper screen shows the floor.
- Tested again after the build: the fort tutorial in the 2nd labyrinth, all pages. Two more tries to reach
  a boss floor failed, so no real boss fight has been seen.
- Story scenes, played one by one with a test script (89 in this round, chapters 2 to 9, the ending with
  staff credits, and after the ending): about 1,800 captured images read; all text English, none cut off.
- Fourteen of those scenes show no dialogue when started this way:
  m02_tsuginoasa, m03_emirutachitodeau, m04_meikyu03cleargonoasa, m05_kohannadeikato, m05_yadonadeikato,
  m06_meikyu05cleargo, m06_uwabamigoasa, m06_uwabamigoyoru, m06_yadomeikyu06bosschu, m07_meikyu06cleargo,
  m07_meikyu07cleargo01, m08_meikyu07cleargo, m08_yadomeikyu07cleargo, m08_meikyu08try1st. Also
  m08_meikyu08cleargo, which drops to the inn menu. The Japanese game does the same, so the patch is not
  the cause, but their text has not been seen on screen. The three "bosschu" lakeside and lake scenes
  (m05, m06, m09) only show a picture before the game saves.
- Not tested: real boss fights, sending members to forts and fort battles, the story played in order, the
  manual, a real 3DS.
- Hardware: the font files keep their size, but these glyphs are wider than the original ones (up to
  60 pixels instead of 16). They work in the emulator; check them first on a console.

## 0.1.18 — 2026-12-24 (local build, partly tested in the Azahar emulator, not on hardware)
- **Effect names** (ailments, buffs, meals): the effect window cuts its title after 10 characters, so
  "Physical Defense Up" and "Physical Defense Down" would both have read "Physical D". 143 names in that
  list are now short ("Phys Def↑", "Phys Def↓", "AttackFish"). Skills, the food menu and popups keep
  their full names. New `tools/effects.py` checks the length and writes `overrides.json`.
- Four effect descriptions were too wide for the window and are shorter.
- Seen on screen: Party > Status > Other in a labyrinth after a meal. The 0.1.16 doubt is settled: these
  descriptions have no character limit, only about 285 pixels a line.
- Coverage: 16,565 different texts in the message files. 15,640 have English (2,610 of them sort keys);
  925 are left as they are: 269 single characters of the name keyboard and 656 without any Japanese.

## 0.1.17 — 2026-12-24 (local build, partly tested in the Azahar emulator, not on hardware)
- **Small font fixed** (menu descriptions, lists, storage lines, item text): g, j, p, q and y were drawn
  above the line and now hang below it; L, Q and some punctuation sat one pixel high. i, j and l are
  redrawn. Every letter and punctuation mark now has the same gap, so words look even.
- i and l are one pixel wider than before, so about 160 descriptions were re-broken or slightly
  reworded, and nine quest and advice titles were shortened.
- New `tools/spacing.py` works out the letter gaps.
- Seen on screen: inn, studio, alehouse, wharf, labyrinth menu and equipment screens. Most of the
  reworded descriptions are only measured, not seen.
- Hardware: only the small font's two files changed (`font/sy12.dic`, `font/sy12.img`), same sizes.

## 0.1.16 — 2026-12-24 (local build, partly tested in the Azahar emulator, not on hardware)
- **Fort screens:** two popups were cut off at the sides and all eight fort descriptions were cut after
  63 characters. Rewritten to fit; they are shorter and say "Search: 3 areas".
- **Two pictures were still Japanese** and had been missed: the class tabs in the fort equipment list
  (`win_cap_item2`, three-letter names) and the "Sent 1" to "Sent 4" labels (`wp_cit01`).
  All other textures were looked through again; only the kana name keys have Japanese left.
- **Popups:** about 115 more were wider than the small box and now use two or three lines. Which box a
  popup uses is not known for each, so most are only measured, not seen.
- The 12th labyrinth's title picture also says "Hyperspatial Sea".
- Seen on screen: building a fort, fort list, ordering and eating food.
- **Not checked:** descriptions of food effects and ailments (up to 118 characters) could be cut off like
  the fort ones. They should be under Party > Status in a labyrinth.
- Not seen: sending members to a fort, fort battles, boss fights, most labyrinth story scenes, the manual.

## 0.1.15 — 2026-12-24 (local build, partly tested in the Azahar emulator, not on hardware)
- **Fix, serious: battle and labyrinth messages were blank in builds 0.1.5 to 0.1.14.** The battle log,
  questions such as "Use Medica on ...?" and what explorers in labyrinths say did not appear.
  The game loads `message/dungeon.bin` into a fixed 81,920-byte space and ours was larger. It is
  now 81,280 bytes: repeated text is stored once and about 90 lines are shorter, some with less detail.
  Seen on screen: battle log, traps, item use, target choice.
- `build.py` stops if `dungeon.bin` or `ground.bin` would not fit.
- **Missing spaces:** "Leostepped on" is now "Leo stepped on". 387 texts had the same fault.
- **Small popups:** about 40 more texts were too wide or too long and now fit.
- **12th Branch** is "12th Branch Hyperspatial Sea" everywhere, so the name fits its boxes. Labyrinth
  descriptions fit in three lines.
- The text about leaving a fort battle now says that the defense will fail.
- Playtest: fort tutorial, 5th labyrinth entrance, epilogue scene (it displays correctly when started
  through the game's own test scene).

## 0.1.14 — 2026-12-24 (local build, partly tested in the Azahar emulator, not on hardware)
- **"Landsknecht"** is now complete in the status header, which shows 10 characters. The class name
  uses one glyph that draws "ht", put in place of a kanji found in no text and on no name key.
  This changes `font/sy12.*` and `font/sy16.*` (same file sizes). Seen on screen in both sizes.
- Playtest: one town scene each from chapters 2 to 9, started directly after the real opening.
  Every line fits. The epilogue scene stayed black when started this way and was not seen.
- `scenes.py`: the first two slots run into each other; put the scene to test in the third slot.

## 0.1.13 — 2026-12-24 (local build, partly tested in the Azahar emulator, not on hardware)
- **Popups:** the game has a small popup box (260 px) and a large one (at least 351 px), measured
  with ruler text. 14 messages on the small one were too wide (cursed or fort gear, SD Card, empty
  storage, full guild) and now fit.
- **Runaway line:** the message at the stairs to the bottom floor put two sentences on one
  852 px line. It has three lines again, like the Japanese.
- **Buttons:** shorter rescue, fort and sigil labels ("Rescue", "Form Party", "Finish",
  "Other Fort", "Combine").
- Long lines on the facility rewards page, in Yobo's letters and in the dungeon log shortened, as a
  precaution. A few lost minor detail.
- New check: `tools/popcheck.py`. No popup line is over its limit.
- Seen on screen: "Monsters" button and the "No shields or armor stored" popup. The other new texts
  were only measured.

## 0.1.12 — 2026-12-24 (local build, partly tested in the Azahar emulator, not on hardware)
- **Food descriptions:** the box shows about 290 px. 12 of 15 were longer and were rewritten to fit.
- **Buttons:** "Manage Guild" is now "Manage", "Learn Subclass" "Subclass", "Send to Fort" "To Fort",
  "StreetPass Settings" "StreetPass", and "Monster Tome" in the Notes menu "Monsters".
- **Developer text:** the 65 debug labels and 17 debug script lines are in English too. Players
  never see them. The text files (apart from the name-entry keys) and the scripts have no translatable Japanese left.
- **Fix:** `luatext.py` kept only the last change when a script had several. Earlier builds changed
  one line per script, so they were not affected.
- `playtest.py` could stop early on a plain black or white scene; `PLAYTEST_STILL=60` avoids that.
- Playtest: food orders, forging menu, guild menus and advice, inn storage popup. Single scenes from
  chapters 4, 5, 6 and 8, the ending and most of the staff roll, started directly with a test-only
  scene table (`tools/playtest_mods/`), so not as part of a real playthrough.
- The first ending scene stays white when started that way. The Japanese game does the same.
- Not seen: "Monsters" button, food after eating, forging or fusing an item, forts, boss fights,
  StreetPass, add-ons, the manual, most of the story in between.
- Known: "Landsknecht" loses its last letter in the status header (10-letter limit).
- Still Japanese: kana and kanji name-entry keys, programmer error messages in the executable,
  Home Menu title.

## 0.1.11 — 2026-12-23 (local build, partly tested in the Azahar emulator, not on hardware)
- **Title logo:** the artwork in `work/ui/branding/` replaces the plain lettering in `title01` and
  `title01demo` (330 px wide, centred). Seen on screen.
- **Manual:** 39 screenshots relabelled in English (`tools/manualimg.py`, `tools/etc1.py`). Read
  back from the built file; the manual itself has not been opened in an emulator or on a console.
- **Quests:** the list cuts titles after about 193 px, so 34 were shortened (some are looser than
  the Japanese). Goal, reward and note lines were reworked to fit about 290 px.
- 13 advice and achievement titles, two storage popups and two storage menu words shortened. The
  popups, the menu words and the "Defeat X x3" quest wording were not seen on screen afterwards.
- `playtest.py` runs at a fixed speed so that loading stays in step with the input.
- Playtest: inn, studio (buying a weapon), alehouse quests and the first floor of the 3rd
  labyrinth. They were opened with a test-only script that sets story flags and adds money
  (`work/emulator/testmod`). It is not part of any build, and the story between was not played.
- Not seen: food orders, forging, fusion, guild advice, forts, bosses, most of the story, ending.
- Still Japanese: kana name-entry keys, developer-only text, Home Menu title. The title would need
  a decrypted copy of the game content inside the CIA.
- `tools/play.py`: a separate Azahar copy for playing, with saves that test runs never touch.

## Unreleased — English logo artwork
- Generated a new English Etrian Mystery Dungeon 2 logo with ImageGen, based on the first game's English logo and incorporating a matching numeral 2.
- Saved the 1774 x 887 transparent RGBA PNG master, generation prompt, and source provenance under `work/ui/branding/`.
- Saved the first-game reference under `incoming/logo-references/`. This is standalone artwork; no game build or title texture was changed.

## 0.1.10 — 2026-12-23 (local build, partly tested in the Azahar emulator, not on hardware)
First build seen running. Everything below came from looking at real screens.
- **Skill descriptions:** the game shows only 77 characters, counting line breaks and control
  codes. 255 were longer and lost their endings, so they were rewritten to fit. All 334 with a
  weapon or class prefix now use a short one ("Sword:", "Rapier, any hand:", "Not gun/fist:").
- **Item descriptions** hold about 125 characters and, for equipment, two lines of text. 129
  were rewrapped and about 25 shortened.
- Narrow popups, wide messages, menu buttons and wiki qualifiers in names shortened to fit.
- An engine insert that prints a Japanese plural was removed from 23 texts.
- Floor title card: English letters added to its font (`db24`), grey boxes removed.
- 33 letters in the small font sit closer together.
- Small menu text in 29 tutorial pictures is now English (`tools/tutoui.py`). The build holds
  139 redrawn textures.
- New tool: `tools/playtest.py` plays scripted input in the emulator, muted, and saves frames.
- **Real hardware, untested:** `db24.dic` grew from 2,296 to 3,776 bytes and the font width
  tables changed; replaced script files (since 0.1.9); the full CIA's signature is invalid.
- Known cuts: "Landsknecht" shows as "Landsknech" in the status header (10-letter limit), and
  the last letter of "Monster Tome" is clipped in the Notes menu.
- Still in Japanese: about 38 screenshots inside the manual, name-entry keyboard characters
  and the kana keyboard texture, 65 developer scene labels, 17 programmer-only script lines,
  programmer error messages in the executable, and the Home Menu title.

### Playtest coverage of 0.1.10 and its last test builds
- Seen: boot, title, new game, guild and registration, town, wharf, labyrinth select, floors
  B1F and B2F with their tutorials, item bag, battle, level up, message log, map, skills screen,
  Options (Sound tab), Monster Tome, Item Almanac, auto save, loading, result card. No emulator
  errors.
- Not seen: shops, inn, alehouse, quests, forts, bosses, chapters after the first labyrinth,
  ending, Suspend, StreetPass and online screens, add-on content, the manual, real hardware.
- Quest texts are up to 147 characters before names are filled in. Their screen's limit is
  unknown, so some could be cut like the skills were.

## 0.1.9 — 2026-12-23 (local test build, not run in an emulator or on hardware)
- Translated the 1,770 strings that 0.1.8 left in Japanese because they looked unused: debug
  menus, cut skills, monsters, materials, old help text and spare slots. 1,705 are now in
  English. The other 65 are developer labels for jumping to scenes; the game's scripts also
  contain them, probably as lookup names, so changing them could break the debug menu.
- Three lines written directly in compiled scripts are translated (`dungeon_base.lua`,
  `main06.lua`, `sub01.lua`). **New kind of change for real hardware:** the build now also
  replaces script files. Only those text constants and their length fields differ.
- The three developer marker icons are redrawn as T, U and D (temporary, unused, debug).
- Sort readings follow the reviewed name when several names share a reading.
- New tool: `tools/luatext.py`, called by `build.py`.
- Still in Japanese: 269 name-entry keyboard characters (they are what the player types), the
  kana keyboard texture, the 65 labels above, 17 programmer-only lines in the scripts, tiny
  menu text in tutorial screenshots, about 38 screenshots inside the manual, programmer error
  messages in the executable, and the Home Menu title.
- Unconfirmed until seen on screen: box sizes, manual text widths, icon meanings.

## 0.1.8 — 2026-12-23 (local test build, not run in an emulator or on hardware)
- Accuracy review finished for all game text: no drafts left. Editorial read and
  proofreading done for all of it as well. The same translator did every pass.
- Electronic manual translated (584 text entries, 1,160 placed paragraphs, contents list).
  It ships as `manual/Manual.bcma`, a rebuilt content 1, and a full CIA, because LayeredFS
  cannot replace the manual. **The CIA's TMD signature is no longer valid**: it needs custom
  firmware that skips signature checks, and has not been installed anywhere.
- New tool: `tools/manual.py`. `strip_jp.py` also writes `manual.en.json`.
- Text fixes, among them: "Give Up Exploring" in Traore's advice matches the menu label,
  a doubled word in the Guild Card advice, a tense slip in the 6th labyrinth scenes,
  "TP cost N" spacing in skill upgrades, and shorter labels in tight boxes.
- Still in Japanese: 1,770 strings judged unused, kana keyboard keys, three marker icons,
  small menu text in tutorial screenshots, and about 38 screenshots inside the manual.
- Unconfirmed until seen on screen: box sizes, manual text widths (estimated from Arial),
  icon meanings, and whether the unused strings really never appear.

## 0.1.7 — 2026-12-23 (local test build, not run in an emulator or on hardware)
- Accuracy review done for the main story (1,934 entries) and quests 001 to 070. No
  mistranslations found; Mukkoran now calls Yobo "Boss" in the quests, as in the story.
- The guide label for passing turns in place reads "March", matching the tutorial.
- 0.1.6 was a same-day build with the images below, replaced by this one.

## 0.1.6 — 2026-12-23 (replaced by 0.1.7)
- 90 textures redrawn in English: buttons, tabs, windows, button guides, shop screens,
  class banners, tutorial captions, icons, the turn counter, the piracy notice and the
  title logo. Same format and size as the originals; only label areas change.
- New tools: `images.py` can write textures (1,240 re-encode byte for byte), `imgtext.py`
  and `tutotext.py` draw the labels, `review.py` supports the review passes.
- Left in Japanese: kana keyboard keys and kana tab, three small marker icons that look
  like development placeholders, and small menu text inside tutorial screenshots.
- `S`, `C` and `St` replace the one-character icons for seal, curse and stance; what each
  marks in play is inferred from the character, not seen on screen.
- Labels use Windows fonts (Arial Narrow, Candara, Arial Black) drawn into the pictures.

## 0.1.5 — 2026-12-23 (local test build, not run in an emulator or on hardware)
- Every player-facing string in the text files now has English: item, equipment,
  material, monster, skill, status, quest summary and achievement descriptions, dungeon
  messages, shared menus, explorer names and sort readings.
- 33,069 strings replaced in 152 files; rebuilt files re-extract to the same text.
  1,770 strings judged unused (debug menus, test scenes) stay in Japanese by inference.
- Monster Tome, Item Almanac, Lakeside Wharf and Assess Scroll now follow the wiki names.
- Fixed "Hardened Shell", the overheal duration, and a dropped "Runemaster" in a quest.
- Not done: accuracy, editorial and proofreading passes; text drawn in images
  (`work/ui/images.json`); the electronic manual.
- Unconfirmed: item and codex boxes are assumed to use the 12 px font and three rows
  (two in the codex). Preset explorer names are kept to 6 letters, because the Japanese
  ones look cut to 6 characters.
- Two prompts and one line appear as Japanese inside `dungeon_base.lua`, `main06.lua` and
  `sub01.lua`; whether the game shows them is unknown.

## 0.1.4 — 2026-12-23 (local test build, not run in an emulator or on hardware)
- Town interface (`ground`) and dungeon title banners in English.
- Labyrinth and class descriptions shortened to fit the space the Japanese uses. Many
  short menu labels are still wider than the Japanese; whether they overflow is unknown
  until seen in game.
- 12,330 strings replaced in 152 files; rebuilt files re-extract to the same text.

## 0.1.3 — 2026-12-23 (local test build, not run in an emulator or on hardware)
- Drafted the whole main story (chapters 1 to 9 and the epilogue), tutorials, all quest
  conversations, facility dialogue and Traore's advice.
- Fixes: `~` in tutorial headings replaced with `-` (no glyph in the game's fonts);
  ソードマン is "Landsknecht", サッピアオルコン is "Sappiaorkon", per the glossary.

## 0.1.2 — 2026-12-23 (local test build, not run in an emulator or on hardware)
- Chapter 1 story text (`main01`, 111 strings) drafted in English; no accuracy or
  editorial review yet.
- 1,892 names from the wiki glossary and 92 drafted names inserted.
- Changes only `romfs/message/*.bin`, as LayeredFS files; the executable is untouched.
- Dialogue wraps at 344 px in the 16 px font, inferred from the source text.
- 0.1.0 and 0.1.1 were same-day pipeline tests, replaced by this build.

## Project log

### 2026-12-23 — project setup
- Created the folder layout from `AGENTS.md` (`work/`, `docs/`, `tools/`, `incoming/`).
- Identified the source image: title `00040000001B2500`, `CTR-P-BD5J`, title version 0;
  checksums and layout in `docs/source.md`. Both content hashes match the TMD.
- Added `tools/ctr3ds.py`: read-only CIA / NCSD / NCCH reader with `info` and `extract`
  (ExHeader, ExeFS with `.code` decompression, RomFS, per-file SHA-1 manifest, header
  hash checks). Only `info` and the hash checks have run on real data.
- Added `work/glossary/glossary.json`: 75 sourced entries (15 classes, 15 characters,
  7 town places, 27 dungeons, 8 forts, 3 mechanics), mostly from the Mystery Dungeon
  Franchise Wiki's Rosetta Stone pages. None is matched against game text yet. Each entry
  says whether its English is official, in-game or unofficial. Character gender, role and
  personality are still unresearched.
- Added nine term files in `work/glossary/` (items, monsters, monster skills, class
  skills, quests, dishes, achievements, tiles, traps): 2,059 names, no descriptions.
  1,902 use the wiki's English, 156 are project drafts (`status=draft`) awaiting review,
  1 is open.
- Added `tools/test_ctr3ds.py`, a synthetic-image self-test for the extractor.
- Glossary decision: パイレーツ is "Pirate" (the game shows it in English on class
  select), not the Etrian Odyssey III name "Buccaneer".
- Decrypted a copy of the image with the tool the user chose and extracted both partitions;
  all header hashes match. See `docs/source.md`.
- Added `tools/msg.py` (text files: export, statistics, unchanged-rebuild check). All 190
  text files rebuild byte-identically. See `docs/formats.md`.
- Added `tools/build.py` (translation database, wrapping importer, checked builds).
- Added `tools/menu.py` for interface text: keeps the layout codes at line starts and
  reports English wider or taller than the Japanese.
- Old builds are kept as zip files in `work/output/old/`, because no xdelta tool is
  installed here.
- Open terminology point: dungeon names use the wiki's "1st Branch Jungle Ruins", while
  the story text says "1st labyrinth". To settle in the editorial pass.
- `ground` strings 62 to 212 look like a developer scene-select menu and are left in
  Japanese (inferred from their labels, not confirmed in game).
- Added `tools/templates.py` (one translation for texts that differ only in numbers or
  elements), `tools/readings.py` (English sort readings), `tools/strip_jp.py`
  (English-only `*.en.json` copies) and `tools/images.py` (texture contact sheets).
- Found Japanese drawn into game textures; list in `work/ui/images.json`. The class name
  bars are in English letters but use other names (SWORDMAN, PALADIN, CURSE MAKER).
