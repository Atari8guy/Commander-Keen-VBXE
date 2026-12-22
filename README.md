# Commander Keen 1 VBXE

An unofficial port of *Commander Keen in Invasion of the Vorticons, Episode
One: Marooned on Mars* (id Software, 1990) to the Atari 8-bit computers with
VBXE. All 16 cities, the world map, every enemy, the pogo stick and ray gun,
the original sounds, the story, high scores, saved games and the ending — at
the original's speed, on NTSC and PAL.

- Needs a VBXE (FX core) and 128K with 130XE banking.
- Comes as a self-booting disk image (`KEEN1.ATR`) and an AtariMax 1 MB
  cartridge (`KEEN1.CAR` for emulators, `KEEN1.BIN` for a real cartridge).
- How to play: **[MANUAL.md](MANUAL.md)**.

The game logic follows K1n9_Duk3's reconstructed Keen 1-3 source code. The
port is free software under the GNU GPL version 2 or later (`COPYING`).
AI-coded: written by Claude (Anthropic) for Atari8guy.

## Building it yourself

The source in this repository holds no id Software data. The build reads the
**Commander Keen 1 v1.31 shareware** files, either the unpacked folder or the
zip it comes in, and checks them before it starts.

### On Windows: KeenBuilder

**KeenBuilder.exe** (in `KeenBuilder-Windows.zip` on the Releases page) does it
with a few clicks and needs nothing else installed:

1. **Zip file...** or **Folder...**: pick the Keen 1 shareware. A green line
   says the files check out.
2. **Save to**: where the Atari files go (Documents\Keen1-VBXE to start with).
3. **Build**, then **Open folder**: `KEEN1.ATR`, `KEEN1.CAR` and `KEEN1.BIN`.

With Python 3 for Windows installed you can also double-click
`tools\keenbuilder.pyw`, or make the .exe yourself with `BUILD-APP.BAT`.
GitHub builds the .exe from `.github/workflows/keenbuilder.yml`.

### From the command line

You need Python 3 and the [MADS assembler](https://github.com/tebe6502/Mad-Assembler)
(on the PATH, or set `MADS=<path to mads>`; on Windows the copy in `tools\` is
used).

```
python tools/build.py <Keen 1 folder or zip>      (Windows: BUILD <folder or zip>)
```

The images go to `build3/`: `KEEN1.ATR`, `KEEN1.CAR` and `KEEN1.BIN`.

`--test` builds a version with developer keys (level select and warps) into
`build3t/`. The tests in `tools/` (`test_m4.py`, `test_m5.py`) use that build
with a 6502 + VBXE simulator (`tools/vbxesim.py`, needs py65 and Pillow) and
compare the Atari game with a Python transcription of the original code,
update by update.

## Repository

| Path | What it is |
| --- | --- |
| `src/keen.asm` | The game (MADS): main program, two banks of logic and screens |
| `src/boot.asm`, `src/cart.asm` | Disk boot loader and cartridge start-up |
| `tools/build.py` | The converter and build: Keen files → ATR, CAR, BIN |
| `tools/keenbuilder.pyw`, `tools/keenbuilder.spec` | KeenBuilder, the Windows point-and-click builder, and how to make its .exe |
| `tools/mads.exe` | MADS 2.1.7 for Windows, by Tomasz Biela (MIT licence, `tools/MADS-LICENSE.txt`) |
| `tools/mkimage.py`, `tools/ck1data.py` | Read the Keen files and lay out the disk and cartridge |
| `tools/vbxesim.py`, `tools/test_*.py`, `tools/keenref.py`, `tools/mapref.py` | Simulator and tests |
| `docs/DEVLOG.md` | How the port was built, milestone by milestone |

Commander Keen is a trademark of id Software. This port is not made or
endorsed by id Software or Apogee.
