# Source image

Game: Sekaiju to Fushigi no Dungeon 2 (Etrian Mystery Dungeon 2), Nintendo 3DS, Japan.
Target language: English (`work/translation/en`).

| Field | Value |
| --- | --- |
| File | `Sekaiju to Fushigi no Dungeon 2 (Japan).cia` (project root, read-only input) |
| Size | 879,752,192 bytes |
| SHA-1 | `A5DA758976ED95D36D6ED0CD7B572BB77043167B` |
| MD5 | `7F3E9ADF6F71701E5A2288C6836E0E18` |
| Title ID | `00040000001B2500` |
| Title version | 0 (TMD) — no update or DLC content in this file |
| Product code | `CTR-P-BD5J` |
| SDK strings | NW4C 3.7.4, CTR SDK 11.4.0 |

## Contents

| Index | Offset | Size | Product code | Kind | Crypto | SHA-256 vs TMD |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 0x3940 | 0x3457F000 | CTR-P-BD5J | application (ExeFS 3.7 MB, RomFS 834 MB) | NCCH encrypted, 7.x method (flags[3]=0x01) | match |
| 1 | 0x34582940 | 0x179000 | CTR-P-CTAP | electronic manual (RomFS 1.5 MB) | NCCH encrypted, original method | match |

The CIA layer itself is not encrypted (content type 0, NCCH headers readable), and both
content hashes match the TMD, so the file is intact. The logo region hash of content 0
also matches.

## Decryption (2026-12-23)

The user chose https://github.com/xxmichibxx/Batch-CIA-3DS-Decryptor-Redux (commit
`2fb1ac549a4006dd5261b8545e943527960ceeff`, v1.0.6.3). Its `bin/decrypt.exe` (SHA-256
`35506bc9c5610cd41c7a6e6c377b01bca30217e61d5b5e4842156120fa9e59a0`, unsigned) was run on a
copy in `work/source/decrypt/`. Then:

```
python tools/ctr3ds.py extract work/source/decrypt/bin/emd2.0.ncch --out work/source/content0
python tools/ctr3ds.py extract work/source/decrypt/bin/emd2.1.ncch --out work/source/content1
```

ExHeader, ExeFS and RomFS superblock hashes all match. Content 0 has 3,262 RomFS files and
a 6,823,936-byte decompressed executable. Content 1 is the electronic manual, translated
since 0.1.8.

## Delivery plan for real hardware

The game patch is meant to ship as replaced files, not a rebuilt CIA: Luma3DS game patching
(`/luma/titles/00040000001B2500/romfs/...` and `code.bin` or `code.ips`) and the
matching mod folder for emulators. That keeps every change inside what the retail
loader supports. Any executable change (for a variable-width font) must be listed in
this folder with its hardware risk.

The electronic manual is the exception. It is content 1 of the title, which LayeredFS does
not reach, so `tools/manual.py build` also writes a CIA with a new content 1. Risks:

- The content, content-info and TMD hashes are recomputed, but the TMD signature cannot be.
  Installing needs custom firmware that skips signature checks. Not tested.
- Installing it replaces the installed title. Back up the save first.
- Content 0 in that CIA is byte-identical to the source, so it is still the Japanese game;
  the LayeredFS folder is still needed on top of it.
- The CIA holds the whole game. It is for local testing only and must not be released.

The patch works without the manual. Leaving the CIA out removes all of these risks.
