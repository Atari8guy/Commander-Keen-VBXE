# Commander Keen 3 VBXE

An unofficial port of *Commander Keen in Invasion of the Vorticons, Episode
Three: Keen Must Die!* (id Software, 1991) to the Atari 8-bit computers with
VBXE: all 16 levels, the map of Vorticon VI with its teleporters and Messie, every
enemy, the Mangling Machine, the original sounds, the story, high scores, saved
games and the ending.

| ![Title screen](docs/screens/title.png) | ![The map of Vorticon VI](docs/screens/map.png) |
| :---: | :---: |
| Title screen | The map of Vorticon VI |
| ![Level 2, under the Vorticon Women](docs/screens/level2.png) | ![Level 5, in a Vorticon house](docs/screens/level5.png) |
| Level 2, under the Vorticon Women | Level 5, in a Vorticon house |

- Needs a VBXE (FX core) and 128K with 130XE banking.
- Runs at the original's speed. Where many enemies crowd together (levels 12 and
  14) the picture can get choppy for a moment.
- Tested on a real NTSC Atari. **PAL is only tested in a simulator.**
- `KEEN3.ATR` boots by itself; `KEEN3.CAR` (emulators) and `KEEN3.BIN` (real
  cartridges) are for an AtariMax 1 MB cartridge.
- How to play: **[MANUAL.md](MANUAL.md)**.
- Episode 3 was never shareware. The build needs **your own copy of v1.31**; the
  GOG edition is that version.

Build it with KeenBuilder (see the [main README](../README.md)), or with Python 3
and MADS:

```
python keen3/tools/build.py <Keen 3 folder or zip>
```

`--test` adds developer keys and writes to `build_t/`. The tests use that build
with a simulator (`tools/vbxesim.py`, needs py65 and Pillow) and compare the
Atari game with a Python transcription of the original code:

| Test | What it checks |
| --- | --- |
| `tools/test_levels.py` | The levels, update by update and pixel by pixel |
| `tools/test_map.py` | The map, Messie, teleporters, saves and power-offs |
| `tools/test_fin.py` | The ending |
| `tools/test_snd.py` | All 45 sounds |
| `tools/test_start.py` | Cold starts: the map and its gates |

How it was built, milestone by milestone: [docs/DEVLOG.md](docs/DEVLOG.md).

The game logic follows K1n9_Duk3's reconstructed Keen 1-3 source code. The port
is free software under the GNU GPL version 2 or later (`../COPYING`). AI-coded:
written by Claude (Anthropic) for Atari8guy.
