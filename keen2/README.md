# Commander Keen 2 VBXE

An unofficial port of *Commander Keen in Invasion of the Vorticons, Episode
Two: The Earth Explodes* (id Software, 1991) to the Atari 8-bit computers with
VBXE: all 16 levels, the Vorticon Mothership's map, every enemy, the moving
platforms, switches, bridges and Tantalus Rays, the original sounds, the story,
high scores, saved games and both endings, at the original's speed. Tested on a
real NTSC Atari; PAL has only been tested in a simulator.

| ![Title screen](docs/screens/title.png) | ![The Mothership map](docs/screens/map.png) |
| :---: | :---: |
| Title screen | The Mothership map |
| ![Level 2, with Scrubs on the girders](docs/screens/level2.png) | ![Level 7, with a Vorticon ahead](docs/screens/level7.png) |
| Level 2, with Scrubs on the girders | Level 7, with a Vorticon ahead |

- Needs a VBXE (FX core) and 128K with 130XE banking.
- `KEEN2.ATR` boots by itself; `KEEN2.CAR` (emulators) and `KEEN2.BIN` (real
  cartridges) are for an AtariMax 1 MB cartridge.
- How to play: **[MANUAL.md](MANUAL.md)**.
- Episode 2 was never shareware. The build needs **your own copy of v1.31**; the
  GOG edition is that version.

Build it with KeenBuilder (see the [main README](../README.md)), or with Python 3
and MADS:

```
python keen2/tools/build.py <Keen 2 folder or zip>
```

`--test` adds developer keys and writes to `build_t/`. The tests use that build
with a simulator (`tools/vbxesim.py`, needs py65 and Pillow) and compare the
Atari game with a Python transcription of the original code:

| Test | What it checks |
| --- | --- |
| `tools/test_levels.py` | The levels, update by update and pixel by pixel |
| `tools/test_map.py` | The map, city progress, saves and power-offs |
| `tools/test_fin.py` | Both endings |
| `tools/test_snd.py` | All 42 sounds |

How it was built, milestone by milestone: [docs/DEVLOG.md](docs/DEVLOG.md).

The game logic follows K1n9_Duk3's reconstructed Keen 1-3 source code. The port
is free software under the GNU GPL version 2 or later (`../COPYING`). AI-coded:
written by Claude (Anthropic) for Atari8guy.
