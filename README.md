# Commander Keen VBXE

Unofficial ports of the first four *Commander Keen* episodes, *Invasion of the
Vorticons* and the first part of *Goodbye, Galaxy!*, to the Atari 8-bit computers with
VBXE: every level, enemy, sound and ending. They run at the original's speed on NTSC and
PAL; Episode 3 can get choppy for a moment where many enemies crowd together. Episodes 1
to 3 are tested on a real NTSC Atari. PAL, and all of Episode 4, is only tested in a simulator.

| [![Commander Keen 1](keen1/docs/screens/level1.png)](keen1/README.md) | [![Commander Keen 2](keen2/docs/screens/level2.png)](keen2/README.md) | [![Commander Keen 3](keen3/docs/screens/level2.png)](keen3/README.md) | [![Commander Keen 4](keen4/docs/screens/level17.png)](keen4/README.md) |
| :---: | :---: | :---: | :---: |
| Marooned on Mars | The Earth Explodes | Keen Must Die! | Secret of the Oracle |

| Episode | Folder | You need | Manual |
| --- | --- | --- | --- |
| 1: Marooned on Mars | [keen1/](keen1/README.md) | nothing: ready to play from the Releases page | [keen1/MANUAL.md](keen1/MANUAL.md) |
| 2: The Earth Explodes | [keen2/](keen2/README.md) | your own v1.31 copy (never shareware), to build it from | [keen2/MANUAL.md](keen2/MANUAL.md) |
| 3: Keen Must Die! | [keen3/](keen3/README.md) | your own v1.31 copy (never shareware), to build it from | [keen3/MANUAL.md](keen3/MANUAL.md) |
| 4: Secret of the Oracle | [keen4/](keen4/README.md) | your own v1.4 EGA copy, to build it from | [keen4/MANUAL.md](keen4/MANUAL.md) |

All need a VBXE (FX core) and 128K with 130XE banking. Each comes as a
self-booting disk image (ATR) and an AtariMax 1 MB cartridge (CAR for emulators,
BIN for a real cartridge), and saves to its own disk image or cartridge flash. Episode 4's
cartridge saves to a disk in drive 1 instead; read the
[warning about its saved games](keen4/README.md#saved-games) before you build it again.

## Building it yourself

The source in this repository holds no id Software data. The build reads your
own **Commander Keen** files (v1.31 of Episodes 1 to 3, v1.4 of Episode 4) and checks them before it starts:

- **Episode 1**: the shareware release, as the unpacked folder or the zip it
  comes in.
- **Episodes 2 and 3** were never shareware, so you need a bought copy. The GOG
  edition is v1.31 and works as it is. It holds Episode 1 v1.31, too.

**Episode 4** needs v1.4 EGA, which the GOG edition has.

### On Windows: KeenBuilder

**KeenBuilder.exe** (in `KeenBuilder-Windows.zip` on the Releases page) does it
with a few clicks and needs nothing else installed:

1. **Folder...** or **Zip file...**: pick your Keen files. Subfolders are
   searched, so a folder that holds all four episodes is fine. A green line for each
   episode says its files check out, and it is ticked.
2. **Save to**: where the Atari files go (Documents\Keen-VBXE to start with).
3. **Build**, then **Open folder**: an ATR, CAR and BIN for each ticked episode.

With Python 3 for Windows installed you can also double-click
`keenbuilder\keenbuilder.pyw`, or make the .exe yourself with
`keenbuilder\BUILD-APP.BAT`.
GitHub builds the .exe from `.github/workflows/keenbuilder.yml`.

### From the command line

You need Python 3. The MADS assembler is included in `tools/` for Windows and for
Linux on a 64-bit PC, so there is nothing else to install there. On a Mac or an
ARM computer such as a Raspberry Pi, get
[MADS](https://github.com/tebe6502/Mad-Assembler) (its `bin` folder has Mac
versions) and put `mads` on the PATH, or set `MADS=<path to mads>`. `MADS`
is always used first if it is set. Don't put another `mads` in an episode's
`tools/` folder: it would be used instead of the included one.

```
python keen1/tools/build.py <Keen 1 folder or zip>
python keen2/tools/build.py <Keen 2 folder or zip>
python keen3/tools/build.py <Keen 3 folder or zip>
python keen4/tools/build.py <Keen 4 folder or zip>
python keenbuilder/engine.py <Keen folder or zip> <output folder>     every episode it finds
```

## Repository

| Folder | What it is |
| --- | --- |
| `keen1/`, `keen2/`, `keen3/`, `keen4/` | One episode each, laid out the same way: `src/` the game (MADS), `tools/` its converter, simulator and tests, `docs/DEVLOG.md` how it was built, `MANUAL.md`, `README.md` |
| `keenbuilder/` | KeenBuilder, the Windows builder for all four |
| `tools/` | MADS 2.1.7 for Windows and Linux, by Tomasz Biela (MIT licence) |

Each episode has its own copy of the source, so work on one never changes the
others.

## Credits

The game logic follows K1n9_Duk3's reconstructed Keen 1-3 source code, and for Keen 4
[Omnispeak](https://github.com/sulix/omnispeak) by David Gow and others. The ports
are free software under the GNU GPL version 2 or later (`COPYING`). AI-coded:
written by Claude (Anthropic) for Atari8guy.

Commander Keen is a trademark of id Software. These ports are not made or
endorsed by id Software or Apogee.
