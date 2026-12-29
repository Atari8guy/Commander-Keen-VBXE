# Commander Keen 1 VBXE

An unofficial port of *Commander Keen in Invasion of the Vorticons, Episode
One: Marooned on Mars* (id Software, 1990) to the Atari 8-bit computers with
VBXE. All 16 cities, the world map, every enemy, the pogo stick and ray gun,
the original sounds, the story, high scores, saved games and the ending, at the
original's speed. Tested on a real NTSC Atari; PAL has only been tested in a
simulator.

| ![Title screen](docs/screens/title.png) | ![The map of Mars](docs/screens/map.png) |
| :---: | :---: |
| Title screen | The map of Mars |
| ![Level 1, with a Yorp](docs/screens/level1.png) | ![Level 8, with an ice cannon](docs/screens/level8.png) |
| Level 1, with a Yorp | Level 8, with an ice cannon |

- Needs a VBXE (FX core) and 128K with 130XE banking.
- `KEEN1.ATR` boots by itself; `KEEN1.CAR` (emulators) and `KEEN1.BIN` (real
  cartridges) are for an AtariMax 1 MB cartridge.
- How to play: **[MANUAL.md](MANUAL.md)**.

Build it with KeenBuilder (see the [main README](../README.md)), or with Python 3
and MADS, from the v1.31 shareware files or the GOG edition:

```
python keen1/tools/build.py <Keen 1 folder or zip>      (Windows: keen1\BUILD <folder or zip>)
```

The images go to `keen1/build3/`. `--test` adds developer keys and writes to
`build3t/`. The tests (`tools/test_m4.py`, `tools/test_m5.py`) use that build
with a 6502 + VBXE simulator (`tools/vbxesim.py`, needs py65 and Pillow) and
compare the Atari game with a Python transcription of the original code, update
by update.

How it was built, milestone by milestone: [docs/DEVLOG.md](docs/DEVLOG.md).
(Paths in it are relative to this folder. KeenBuilder has since moved to
`../keenbuilder/`, and MADS to `../tools/`.)

The port is free software under the GNU GPL version 2 or later (`../COPYING`).
AI-coded: written by Claude (Anthropic) for Atari8guy.
