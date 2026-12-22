# Development log — Commander Keen 2 VBXE

A port of Commander Keen 2, *The Earth Explodes*, to the Atari 8-bit with
VBXE. It starts from the finished Keen 1 port's engine but has its own copy of
the source, here in `keen2/`; the Keen 1 files in the rest of the repository
are not touched. KeenBuilder will build both.

The rules come from K1n9_Duk3's reconstructed Keen 1-3 source (GPL v2),
compiled there with EPISODE = 2 and VERSION = 1.31. No id Software data is in
the repository: every build reads the player's own Keen 2 v1.31 files. The GOG
edition is v1.31.

## Milestone 0: data and layout

```
python keen2/tools/ck2check.py <Keen 2 folder or zip>         # limits and levels
python keen2/tools/ck2dump.py  <Keen 2 folder or zip> <out>   # pictures, texts, sounds
```

`ck2dump.py` needs Pillow; `ck2check.py` needs only Python.

| File | What it is |
| --- | --- |
| `tools/ck2data.py` | Readers for the Keen 2 files, with the v1.31 checksums |
| `tools/ck2check.py` | Checks the data against the port's limits and the original's rules |
| `tools/ck2dump.py` | Dumps tiles, sprites, pictures, levels, texts and sounds |

### How the files differ from Keen 1

- `EGALATCH.CK2` and `EGASPRIT.CK2` are not compressed.
- Sounds, story, help, previews, end text and the tile tables are inside
  `KEEN2.EXE` (LZEXE), at the offsets in `STATIC/ripck2.pat`.
- 689 tiles, 134 sprites, 18 bitmaps, 42 sounds (Keen 1's 41 and EARTHPOW).

### VRAM

| Area | Address |
| --- | --- |
| Small pictures: IDLOGO, HIGHSCOR, NAME, SCORE, GAMEOVER | $00A000 |
| Sounds: 5,673 bytes and a 512 byte margin | $00D200-$00EA28 |
| Small picture: SAVED (Keen 1's second group was at $00E900; the longer sounds need that) | $00F000 |
| Tiles | $010000-$03B0FF |
| Sprites | $03B100-$048C3F |
| Scroll area | $049000-$073FFF |
| Pictures | $074000 |
| Current level | $07C000 |

### Code space

Keen 1 v1.0 leaves 743 bytes in main RAM, 1,671 in the logic bank and 969 in
the map bank. Its enemy code (`enemies.inc`, `enemies2.inc`) is 3,810 bytes,
part of which Keen 2 still needs. Plan: put new Keen 2 code in a third 130XE
bank. The disk cache then has one bank on a plain 130XE; an Ultimate1MB still
has plenty.

### Rules to port, from the source

| What | Where in the C | Notes |
| --- | --- | --- |
| Spawn values | LoadLevel | 1 Grunt, 2 Youth, 3 Elite, 4 Scrub, 5 Guard, 6 moving platform, 7 spark, 255 Keen. Level 2 has other values in the info plane; they are ignored |
| Grunt | GruntWalk, GruntJump, GruntStand | health 1: one shot. Jumps only with the lights on |
| Youth | YouthWalk, YouthJump | speed 250; stuns Keen for 400 time units (KeenFrozen) |
| Elite | EliteWalk, EliteShoot, EliteJump | health 2, checked before it is lowered: three shots. Jumps only with the lights on. Enemy shots pass through it |
| Scrub | ScrubWalkLeft/Down/Right/Up, ScrubFall | walks round corners; Keen rides it |
| Guard | GuardMove, GuardShoot, GuardStand | cannot be killed; fires bursts |
| Platform | PlatformMove, PlatformTurn | moves left and right, waits 75 units at each end; Keen rides it |
| Riding | RideObj | sets temp4; used by Scrubs and platforms |
| Switches | ToggleSwitch | tiles 480/493, pogo button. The info value under the switch is the bridge's offset, two signed bytes (y, x) |
| Bridges | BridgeCreate, BridgeRemove | tile 270, one per 12 units |
| Light switch | TurnLightsOff | tile 271. Colours 0-7 go black, 8-15 become 0-7 |
| Ray switch | ToggleSwitch | tile 479 at (+3,+5) from the switch: the screen shakes, "Oops.", then TheEarthExplodes and game over |
| Spark | SparkContact, TantalusExplode | any touch marks the city saved; only Keen's shot blows it up (10,000 points) |
| Cities | SparkContact | level 4 London, 6 Cairo, 7 Sydney, 9 New York, 11 Paris, 13 Rome, 15 Moscow, 16 Washington D.C. Dying in the level loses it again |
| Winning | WorldMap | all eight cities saved: DoFinale |
| Elders | ShowMessage | tile 559, levels 8 and 10 |
| Enemy shots | SpawnEnemyShot | start 9 pixels down (Keen 1: 5) |

### Levels

`ck2check.py` finds in every ray level one spark with its switch exactly where
TantalusExplode expects it. Bridge switches: one in level 5, one in 13, two in
16. Light switches: 4, 13, 15 and 16. In all there are 73 Grunts, 59 Scrubs, 33
Elites, 29 Youths, 16 Guards and 13 platforms.

Busiest: level 8, with 32 enemies (16 of them Youths), and level 12, with 21
enemies and 6 platforms. These are the ones to time in M3 and M4.

### Other start values

A new game starts with the pogo stick already in hand (InitGame, Episode 2).
