# Commander Keen 4 VBXE

An unofficial port of *Commander Keen in Goodbye, Galaxy!, Episode Four: Secret
of the Oracle* (id Software, 1991) to the Atari 8-bit computers with VBXE: all 18
levels, the map, every creature from the poison slugs to the Dopefish, the eight
council members, the original sounds and music, the story, the demos, the help,
high scores, saved games, Paddle War and the ending.

| ![Title screen](docs/screens/title.png) | ![Border Village, with a poison slug](docs/screens/level1.png) |
| :---: | :---: |
| Title screen | Level 1, Border Village, with a poison slug |
| ![Isle of Fire, with a Berkeloid](docs/screens/level16.png) | ![Well of Wishes, with the Dopefish](docs/screens/level17.png) |
| Level 16, Isle of Fire, with a Berkeloid | Level 17, Well of Wishes, with the Dopefish |

- Needs a VBXE (FX core) and 128K with 130XE banking.
- **Only tested in a simulator so far**, NTSC and PAL, not on a real Atari.
- `KEEN4.ATR` boots by itself; `KEEN4.CAR` (emulators) and `KEEN4.BIN` (real
  cartridges) are for an AtariMax 1 MB cartridge.
- Saved games go to `KEEN4.ATR` itself, or from the cartridge to the disk
  `KEEN4-SAVE.ATR` in drive 1. See the [warning](#saved-games) below.
- How to play: **[MANUAL.md](MANUAL.md)**.
- The build needs **your own copy of Episode 4, v1.4 EGA**; the GOG edition has
  that version. Other versions are refused.

Build it with KeenBuilder (see the [main README](../README.md)), or with Python 3
and MADS:

```
python keen4/tools/build.py <Keen 4 folder or zip>      (Windows: keen4\BUILD <folder or zip>)
```

## Saved games

**Warning: a saved game only works with the build that saved it.**

- Building the same version again into the same folder keeps the games on `KEEN4.ATR`.
- Building a **changed version** writes a new `KEEN4.ATR`, and the games and high scores on the old
  one are **gone**. Copy the old `KEEN4.ATR` somewhere else first, and finish those games with it.
- `KEEN4-SAVE.ATR`, the cartridge's disk, is never written over. But after a change of version its
  games say FROM ANOTHER VERSION, so keep the old cartridge image, too.

## Tests

`--test` adds developer keys and writes to `build_t/`. The test uses that build
with a simulator (`tools/vbxesim.py`, needs py65 and Pillow) and compares the
Atari game with a Python transcription of the original's behaviour:

| Tool | What it does |
| --- | --- |
| `tools/test_levels.py` | The levels, update by update and pixel by pixel |
| `tools/test_map.py` | From the map into the levels and back |
| `tools/test_message.py` | The message windows, pixel by pixel |
| `tools/test_title.py` | The title screen and the menu |
| `tools/test_save.py` | Saved games in every level, the menu in a game, missing and wrong disks |
| `tools/test_help.py` | The help and the ending, pixel by pixel |
| `tools/test_status.py` | The status window and the pause, every step, pixel by pixel |
| `tools/test_demo.py` | The original's own demos, every update |
| `tools/test_story.py` | The story between the demos, its pictures and its speed |
| `tools/test_scores.py` | The high scores, typing, the disk they are kept on |
| `tools/test_paddle.py` | Paddle War, tic by tic |
| `tools/test_game.py` | The whole game in one go, from the title to the title |
| `tools/test_sound.py` | What POKEY gets: every effect and song, tone by tone |
| `tools/ck4check.py` | Checks the data files against the port's limits |
| `tools/ck4dump.py` | Writes the graphics and levels as PNGs |

How it was built, milestone by milestone: [docs/DEVLOG.md](docs/DEVLOG.md).

The game logic follows [Omnispeak](https://github.com/sulix/omnispeak), an open source
reimplementation of Keen 4-6: Copyright (C) 2012 David Gow, (C) 2017-2021 Omnispeak
authors, GNU GPL version 2 or later. It was rewritten for the 6502. The port is free software under the same licence (`../COPYING`).
AI-coded: written by Claude (Anthropic).

Commander Keen is a trademark of id Software. This port is not made or endorsed by id
Software or Apogee.
