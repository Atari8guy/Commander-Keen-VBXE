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
| See-through foreground tiles (from M1) | $049000-$04B9FF |
| Scroll area | $04BA00-$073FFF |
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

## Milestone 1: Keen in the Mothership

```
python keen2/tools/build.py <Keen 2 folder or zip>          -> keen2/build/
python keen2/tools/build.py <Keen 2 folder or zip> --test   -> keen2/build_t/ (test keys)
python keen2/tools/test_levels.py <Keen 2 folder> keen2/build_t atr|car|car127 1 16 1200 1 warp
```

`KEEN2.ATR`, `KEEN2.CAR` and `KEEN2.BIN` boot like the Keen 1 port. All 16
levels load; Keen walks, jumps, pogos and shoots; items, keycards, doors,
hazards, death and exits work. The levels hold no enemies, platforms or rays
yet (M3, M4), and switches do nothing (M2).

The source is a copy of the Keen 1 port's v1.0 without that episode's enemies,
Yorp messages, ship window and ending. New or changed:

- **Items**: a pistol (tile > 305) leaves tile 276 behind, as in Episode 2. A
  new game starts with the pogo stick and three shots.
- **See-through foreground tiles** (intile -2, levels 6, 7 and 9; Keen 1 has
  none). IDASM.ASM's DrawTile does (screen AND mask) OR (tile AND NOT mask) on
  each plane, with the next tile as the mask. `mask_bcb` does it with two
  blits, one AND (mode 4) and one OR (mode 3), from pages the converter
  prepares. The AND page has $E0 in every pixel: a source of 0 never occurs,
  and bit 4 of the opaque black (colour 16) is cleared.
- **Animated tiles**: level 5 can show 110 at once and level 12 64 (the queue
  held 64). It now holds 128 and draws 32 a frame; the frames between updates
  carry on with it (`late_idle`), and an update keeps what is left
  (`late_keep`).
- **Early parts of M5 and M6**: title, menu, Mothership map with done marks,
  status screen with the cities, the Elders' messages, high scores with cities
  saved, saving. They work but have not had their own tests yet. A game over
  should show the Earth exploding (M6).

Test results, 16 levels x 1200 frames each from cartridge and from disk: 0
state mismatches in 14,849 updates, 0 differences in 6,453 screens (199 with
Keen behind see-through tiles), 51 doors, 62 deaths, 195 shots. Also passed:
PAL, a cartridge starting in bank 127, randomly late interrupts, and a
4K-bank core with random VRAM and an Ultimate 1MB (levels 5-9 and 12-16). The queued animated tiles
can come within a scanline of the beam in the top row (harmless: one tile's
animation frame); everything else is at least 30 lines ahead in level 12.

Room left: 407 bytes of main program in the test build, 4.7K in the logic bank,
4.5K in the map bank.

Disk boot takes about 160 seconds at standard SIO speed.

## Milestone 2: switches, bridges and lights

Button 2 (the pogo button) at a switch flips it instead of using the pogo
stick, while walking, jumping or on the pogo (KeenWalk, KeenJump, KeenPogoAir;
not KeenPogoGround, as in the original).

- **Switch list**: the info plane isn't in the level data, so the converter
  adds each bridge switch and its bridge's first cell as four bytes at $E0 in
  the spawn page (`SWLIST`), and tiles 270, 480 and 493 where they are needed.
- **Bridges** (`toggle_switch`, `bridge_create`, `bridge_remove` in
  keenm3l.inc): a pobj that sets or clears one cell every 12 tics. Flipping
  the switch part-way turns it round, as in the original. A wall to the right
  of the first cell makes it grow to the left. In the original a door's x is
  in global units, so a door never matches a bridge; here only bridge types
  are compared.
- **Lights**: `lightson` is copied to the VBXE palette in the vertical blank
  (`pal_set`): colours 0-7 black, 8-15 the dim colours 0-7 (IDLIBC.C,
  colors[1]). Windows opened in the dark are dark too, as in the original.
  A new level start, the map and GAME OVER use the normal colours.
- **A Tantalus Ray's switch** (tile 479 at x+3, y+5) only clicks until M4.
- `buttontouched` is cleared at level start. The original keeps the last
  level's value for the first update.
- Test keys: a game over no longer drops back to the world map.

test_levels.py now also compares the bridge objects, the whole map, and the
palette, and warps Keen to switches and flips them. SCEN tokens `j` (fire) and
`p` (Space) play a scripted scene.

Test results, 16 levels from cartridge and from disk, plus longer runs of the
switch levels, a 4K-bank core with random VRAM and an Ultimate 1MB, PAL, and
randomly late interrupts: 0 state mismatches in 19,937 updates, 0 differences
in 7,480 screens (604 of them dark), 110 flips. All four bridges were also
played by script; Keen crosses the one in level 5.

Room left: 292 bytes of main program in the test build.

## Milestone 3: platforms, Scrubs, Youths and Grunts

`src/actors.inc` (logic bank, 1.6K) holds the think and contact routines from
KEEN2ACT.C, KeenContact, RideObj and KeenFrozen. Info values 1, 2, 4 and 6 are
spawned; Elites (3), Guards (5) and sparks (7) come in M4.

- **Scrub**: the original has four walk routines a quarter turn apart. Here it
  is one (`th_scrub`) with a direction and tables.
- **Riding** (`ride`): a Scrub or platform under Keen carries him and sets
  temp4, which makes KeenWalk treat the floor as plain and not start a fall.
  Touched from the side it pushes him; from above it pushes him down.
- **Platforms** never go to sleep off screen, as in the original.
- **Youth**: stuns Keen for 400 tics, then 40 more to get up.
- **Exit door**: Keen's contact is now cleared when he goes through
  (PlayerCheckTiles does). The Keen 1 port's code leaves that out, so there an
  enemy that touches Keen while he walks out could kill him (read in the
  code, not tried).
- **Bands** (msprite.inc): the blitter list used to erase everything first and
  draw all sprites after that. With level 8's crowd the upper sprites came up
  to 10 lines too late for the beam. The rows are now cut into bands that no
  sprite crosses, and each band is finished before the next one down. No
  sprite was late in the runs checked entry by entry; only queued animation
  tiles still are at times, which is harmless.
- **Catching up**: an update that takes longer than a frame used to lose that
  frame's game time. One is only due every 2.5 frames, so the main loop now
  adds the missed time back.

The test records the input each update really used, waits for an unfinished
update, warps Keen onto actors and prints the speed. `REFRESH=1` takes memory
refresh off the CPU's time.

Test results, 16 levels x 1200 frames from cartridge and from disk: 0 state
mismatches in 15,606 updates and 0 differences in 5,148 screens, with 70
kills, 22 stuns and 390 updates riding. Also passed: a 4K-bank core with
random VRAM and an Ultimate 1MB (levels 2, 8, 12, 14, 15, 16), PAL (12) and
randomly late interrupts (8). Speed is 92-100% in levels 8, 12 and 14, with
deaths and restarts counted in.

Room left: 57 bytes of main program in the test build, 2.7K in the logic bank.
M4 needs some of the renderer's code (spr_prep and clip1 don't touch the VBXE
window) moved to a bank first.

## Milestone 4: Elites, Guard Robots and Tantalus Rays

`src/rays.inc` (logic bank) holds the rest of KEEN2ACT.C's actors: Elites
(3), Guards (5), sparks (7), SpawnEnemyShot, TantalusExplode and the shaking
screen. The converter adds a broken ray's eight tiles to the ray levels and
puts their indexes in header bytes 19-26 (`LV_RAY`).

- **Elite**: temp3 counts the hits; the third one kills. Only Keen's shots
  count. A Guard's or Elite's shot kills Grunts, Youths and Scrubs.
- **Spark**: as in the original, anything that touches it saves the city, but
  only Keen's shot sets off the ray (10,000 points, 11 steps of 40 tics).
- **Ray switch** (`doom_seq`): 79 pictures with the camera up to 32 px off,
  "Oops.", then GAME OVER. TheEarthExplodes, which goes in between, is M6.
- A shot spark's class goes to 0 inside the collision loop, so the loop checks
  the class again.

### Speed

A crowd in level 8 (10 sprites) took up to 5.5 frames for an update that is due
every 2.5. In a run of the same length and seed the longest is now 3.2:

- the renderer's arithmetic moved to the logic bank (`sprprep.inc`), which also
  freed 750 bytes of main memory (M4 uses some of it);
- last frame's sprites are remembered as map cells, not clipped again;
- `cell_run` draws a row of cells with one address calculation;
- two enemies are only tested against each other if one can affect the other
  (`ahot`: shots, splashes, the spark);
- faster scans for foreground and animated tiles.

Test results, 16 levels x 1200 frames from cartridge and from disk: 0 state
mismatches in 15,207 updates and 0 differences in 5,649 screens. Another 10
runs with a 4K-bank core, random VRAM and an Ultimate 1MB, on PAL, or with
randomly late interrupts: 5,093 updates and 1,300 screens, also exact. All
eight rays were blown up by script, Elites were killed by script, and the ray
switch was followed to the high scores. Speed is 95-100%, with deaths and
restarts counted in (98-100% in the Ultimate 1MB runs).

## Milestone 5: world map, city progress and saves

The map code came over from Keen 1 and needed little: Episode 2 has no ship
and no teleporters, and no level contains a secret-exit tile, so all of that
is gone (1.1 KB less in the map bank).

- **Levels 1 and 5** are gates: their entrances carry the "blocks" bit
  ($8000), so Keen can't walk past until the level is done. The original's
  comment says the bit must be masked off before the level number is used as
  an index; the port keeps it in bit 7 and masks it when a button is pressed.
  The done mark (2x2) clears the bit, which opens the gate.
- **Cities** are kept when a level is completed and lost again if Keen dies in
  the level where he saved them. All eight end the game: until the ending
  (M6) the port goes straight to the high scores.
- **Status screen**: the eight names in the original's places.
- **Saves**: signature 'K2S', cities and done levels included; on the disk, or
  in the cartridge's flash (banks 104-119).
- New test keys: D finishes the level, F adds a city (up to seven).

`tools/mapref.py` is the original's map loop in Python, `tools/test_map.py`
plays the game's map next to it. It also ends levels (completed or died, with
or without a city), compares score, Keens, shots, cities and done levels with
the original's rules, saves, switches the machine off, boots it from the disk
or cartridge as it was left, and continues.

Test results, 8 runs (4 disk, 4 cartridge, one of each kind in a hardware
variant): 0 mismatches in 17,234 map updates, 0 differences in 7,864 screens,
333 levels entered, 31 saves, 34 power-offs with a restore. By script: high
scores with cities after a power-off, a full flash log changing to the other
sector with every save intact, a cartridge that can't be written, a missing
disk, both gates and both Elder messages.
A short level run after the change (levels 1, 5, 8, 10, 13, 16, half from disk)
was exact too: 954 updates, 366 screens.

### M5a: the map's hidden plane on real hardware (open)

On the real machine Keen walked through level 1's gate, and pressing fire left
the map on screen with level controls. In Altirra and vbxesim M5 is fine, also
with junk in RAM at power-on (new: RANDRAM=seed). Forcing a wrong number (17)
into the info plane gives the same picture: toc[64 + 4*(n-1)] is then an entry
with no pages, so the map in VRAM starts as a level. Why the plane would be
wrong on the real machine is not known yet.

- `mapdiag.inc` (test builds): sums of the plane in VRAM and RAM at load, after
  set-up and now, against the converter's sum (header +40). Key I shows them;
  the window comes by itself if one is wrong.
- Numbers above 16 are never entered (all builds).
- Fixed: `showmsg` ($0801) was not cleared, so a cartridge start with junk
  there opened an empty message window in the first level.

M5 confirmed on the real machine: after the one bad start above, a power cycle
and ten cold starts of M5a from the real AtariMax were fine, saves too. So the
data on the cartridge was right, and one load went wrong; the cause was not
found.

## Milestone 6: sound and presentation

- **Load check**: the converter puts the 16-bit sum of each level's data in
  its header (bytes 44-45). After a level or map is loaded into VRAM the sum is
  checked, and a wrong one is loaded again, up to 8 times, past the extended
  RAM cache. It adds 4-7 frames to a load. The I window counts bad loads
  (REREAD). It doesn't cover the program, tiles or pictures, nor damage later.
- **Endings** (`fin.inc`, map bank), scripts like Keen 1's: `fin_boom`
  (TheEarthExplodes: after a ray switch, and when no Keens are left) and
  `fin_good` (DoFinale: all eight cities). New commands: PATH (a flight from a
  table), BOOM (60 pictures, up to 21 sprites), FULL (RF_ForceRefresh), CLR
  (EraseWin). Esc leaves a flight. Sprite 132 (the ship) needs `cmp #$FF`,
  not `bmi`, for "no sprite". Fades are left out, as in Keen 1.
- **End text**: with a note that the 1990 ordering details are out of date.
- Quitting with Esc goes to the high scores without the explosion.
- Test keys: X the Earth explodes, E the happy end.

Test results: every picture of the flights and the Vorticon ship is exact
(121, 21 and 119 steps), and 45 of the explosion's 60 were caught and exact.
`tools/test_snd.py`: all 42 sounds match KEEN2.EXE tick by tick. Bad data once,
always, and in the RAM cache: found and re-read. Levels 4, 9, 12 and 15 and the
map were run again without differences.

Both endings confirmed on the real machine and in Altirra.

## Milestone 7: release 1.0

- **Test keys only in test builds** (`--test`; the loading text then says TEST).
  In the release build all 59 other key codes were tried on the map and in a
  level: nothing happens.
- **Bad data that stays bad** (eight tries): a window says so, after the Keens
  Left window, and the game goes on.
- **KeenBuilder 2.0** (`keenbuilder/`) replaces Keen 1's `tools/keenbuilder.pyw`
  and builds both episodes. `engine.py` looks for each episode in the chosen
  folder or zip and runs that episode's own converter, untouched, in a scratch
  copy. The two converters share module names, so the engine loads one set at a
  time, and the .exe carries them as plain files instead of frozen modules.
  Output is byte-identical to `tools/build.py` and `keen2/tools/build.py`, from
  the script and from a PyInstaller one-file app (Linux). Not run on Windows
  yet. The assembler used here is the Linux build of the same MADS, 2.1.7.
- **PAL**: levels 1, 5, 8, 13, 14, 16, both endings and the map exact in the
  simulator, at 98.4-100.1% speed.
- Release build on the map, disk and cartridge, with junk in RAM, PAL and an
  Ultimate 1MB: 4 runs, 5,188 updates, 1,745 screens, no differences.
- Levels 2, 7, 11 and 15 on NTSC: no differences.

### 1.0.1: the open gate again, and the cartridge switch-off

On the real AtariMax the first gate once more let Keen through after a start,
and not after the next one. The load check was in that build and gave no
message, so the data in VRAM was right: the "bad read" idea was wrong.

Ruled out in the simulator: reading memory never written (every read was
tracked from power-on to level 1) and the first start's flash erase with a slow
chip (SLOWFLASH=1).

A weak spot that gives the fault: the upper part of the info plane, first gate
included, is at $A000-$ADFF, under the cartridge. After every page the
cartridge was switched off with one access to $D580, GINTLK was set to whatever
TRIG3 said, and nobody looked. If that access is lost after the map's last page
(simulated: LOSEOFF, stuck.py), the copy goes to ROM: the map looks right, the
gate is open, wrong level numbers turn up. In the simulation Keen also leaves a
trail (the COVER table is up there too), which was not reported, so this is
likely but not proven. Why an access would be lost is not known.

- `cart_off`: again until TRIG3 is 0. Also after flash access and at start-up.
- `start_level` compares the map in RAM with VRAM after the copy; if it
  differs: cartridge off, copy again, up to 8 times.
- Test builds: FIXED in the I window counts switch-offs, copies and loads that
  had to be repeated; the window opens by itself if any is not 0.

Tests: the exact lost access, every 7th, 9th and 50th one lost, and a lost byte in
the copy: gate right each time. Four map runs (4,928 updates) and levels 4, 9, 12
and 16 without differences.

### 1.0.2: writes that reached the wrong memory

Found in Keen 3 on the real Atari (VBXE, Ultimate 1MB) as a freeze when a level restarted.
Once a frame the VBI can write the new screen address through VBXE's window at $4006-$4008, and
the text windows write a blitter list at $7E00. Both could happen while an extended memory
bank was selected at $4000. By all the evidence an Ultimate 1MB then takes the write too,
so three bytes landed in the game's own code or data (at the start of the logic bank, the
map bank or a disk cache bank).

This game has the same code. It was never seen to freeze this way, but it may be behind the open first gate
(see 1.0.1; not proven).
Fix: PORTB selects main memory around both writes.
Nothing else in the game changed; saved games keep their format.

The simulator counts such writes (m.leaks) and the tests fail if there are any;
BUSLEAK=1 lets them reach the bank. With it the old version's world map goes wrong;
now all 16 levels and the map with its saves match on ATR and CAR, and both endings
(one on each).
