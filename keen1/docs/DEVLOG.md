# Development log — Commander Keen 1 VBXE (milestones 0 to 7)

A port of Commander Keen 1 to the Atari 8-bit with VBXE. This package covers
milestones 0 to 4: reading the game's data (M0), a scrolling test (M1),
Keen walking, jumping and colliding exactly like the original (M2), whole
levels with items, keycards, doors, hazards, death and the exit (M3), and
the pogo stick, ray gun and every enemy in the episode (M4).

Keen's movement code is ported from K1n9_Duk3's reconstructed Keen 1-3 source
(GPL v2, see `COPYING`); this port is GPL v2 as well.

No id Software data is in this repo. Every build reads the player's own
Keen 1 v1.31 shareware files (`EGAHEAD.CK1`, `EGALATCH.CK1`, `EGASPRIT.CK1`,
`LEVELnn.CK1`, and for M2 `KEEN1.EXE`, which holds the tile wall tables).

## Files

| Path | What it is |
| --- | --- |
| `tools/ck1data.py` | Readers for Keen 1 files: LZW, RLEW, EGA planes, tiles, sprites, bitmaps, levels |
| `tools/ck1dump.py` | M0: dumps everything to PNG and text for checking |
| `tools/ck1vbxe.py` | M1 converter: 8 bpp tiles, per-level byte maps, Keen font → `data.xex` |
| `tools/mkxex.py` | Joins program + data and adds the RUN address |
| `src/keenscrl.asm` | M1 scroll spike (MADS) |
| `src/patchrow.inc` | Unrolled per-row source patch (33 cycles per tile) |
| `tools/vbxesim.py` | Test harness: py65 6502 + OS stubs + VBXE (MEMAC, XDL, blitter at 6.75 MB/s) |
| `tools/test_spike.py` | Runs the XEX in the harness and checks frames against the real level |
| `build.sh` | Builds `build/KEENSCRL.XEX` |
| `tools/unlzexe.py` | Unpacks the LZEXE-compressed `KEEN1.EXE` to read its tile tables |
| `tools/keenref.py` | Python transcription of the original C movement code, for testing |
| `tools/test_m2.py` | Runs KEENM2 beside `keenref.py` with the same input and compares every update and screen |
| `src/keenm2.asm`, `src/keengame.inc` | M2: Keen's walk, jump, gravity, clipping, camera and sprite drawing |
| `build2.sh` | Builds `build2/KEENM2.XEX` |

## Build

Needs Python 3 and MADS. `ck1dump.py` and the tests also need Pillow and py65.

```
python3 tools/ck1dump.py <keen1 folder> out          # M0 dumps
sh build.sh <keen1 folder>                             # -> build/KEENSCRL.XEX
python3 tools/test_spike.py <keen1 folder> build shots # optional check
```

## Running KEENSCRL.XEX

Load it from MyDOS or SpartaDOS X on a 64K+ XL/XE with VBXE (FX core). It is
about 198 KB, so it takes a while over standard-speed SIO. At startup it loads
Keen's 611 tiles and six levels into VRAM.

| Control | Action |
| --- | --- |
| Joystick | Scroll in 8 directions, 2 px per frame |
| Fire held | Scroll at 4 px per frame |
| 1–6 | Levels 1, 7, world map, 16, 8, 15 |
| O | Overlap mode on/off (on at start) |

The bottom status line reads:
`L16 0166,0074 P096 T204 M204 D0000 O`. That is the level, the scroll x,y in
pixels, and the cost of the last redraw in scanlines: P is patching only, T is
patching plus blitting, M is the worst since the level loaded. D counts dropped
frames, the next character shows overlap mode (O = on, - = off) and the last
one the bank step found at start (4 = 4K, 6 = 16K). An NTSC frame
is 262 scanlines.

## How the scroll works

- There are two 336×224 buffers in VRAM, each 21×14 tiles, double-buffered.
- Each buffer has a fixed blitter list of 294 tile copies. A redraw only
  rewrites the source address of each copy from the map, then runs the list.
- Between tile crossings, the immediate VBI just moves the XDL overlay address
  (fine scroll of 0–15 px), so no blitting is needed.
- Overlap mode starts the blitter after the first two rows are patched. The CPU
  patches about 7 lines per row and the blitter copies about 12, so the CPU
  stays ahead.
- With a 16K MEMAC-A window, some FX cores count bank numbers in 16K steps.
  Others count 4K steps but ignore the two low bits, so the window always
  starts on a 16K boundary. At start, a blitter probe through bank 4 works out
  which, and every VRAM access goes through `vwin`, which always picks a
  16K-aligned bank. The last character of the status line shows
  the result (`4` or `6`).
- ANTIC DMA is off and VBXE draws the whole screen, so the CPU runs at the full
  1.79 MHz.

## Results (simulator, NTSC)

| Measure | Overlap off | Overlap on |
| --- | --- | --- |
| Patch 294 tile sources | 96 lines | 96 lines |
| Patch + blit, worst | 286–288 lines | 204 lines |
| Fits in one 262-line frame | No (just over) | Yes, ~58 lines spare |
| Frames checked pixel-exact | 834 of 834, both bank schemes, random start VRAM | |

The blitter speed is modelled from the FX manual's 6.75 MB/s plus a 21-byte
fetch per BCB. The status line on real hardware is the number that counts.

## Milestone 2: Keen moves (KEENM2.XEX)

```
sh build2.sh <keen1 folder>                                   # -> build2/KEENM2.XEX
python3 tools/test_m2.py <keen1 folder> build2 <0-5> 1500 1    # optional check
```

| Control | Action |
| --- | --- |
| Joystick left/right | Walk |
| Fire | Jump (hold longer for a higher jump, as in the original) |
| 1–6 | Levels 1–6 |
| R | Restart the level |

Keen falls out of the bottom of a level and starts again; pogo, shooting,
items, hazards and enemies come in M3 and M4.

How it works:

- The original runs its logic at 6 timer tics (of 145.6 Hz) per update on any
  fast machine. KEENM2 banks 2.43 tics per NTSC frame (2.92 PAL) and runs an
  update each time 6 are banked: 24.3 updates a second, like the PC.
- `keengame.inc` is a line-for-line port of KeenWalk, KeenStartJump, KeenJump,
  AccelerateX, DoGravity, MoveObon, ClipMoveObon, PlayerCheckMapBorders and
  ScrollScreen, with 24-bit positions in the original's global units.
- Wall flags come from the TILEINFO tables in `KEEN1.EXE`. The map in memory
  also holds the four rows the original reads past the bottom of a level
  (padding and info plane), so falling out behaves identically.
- Keen is drawn with the blitter's transparent mode. When the camera crosses a
  tile, his sprite is appended to the full redraw's blitter list. Otherwise the
  VBI restores the tiles under his old position and draws him in the shown
  buffer before the next frame starts.

Test results (simulator): on levels 1–6, 3,644 updates with random and scripted
input matched the reference exactly, and 1,710 screens matched pixel for pixel.

Memory note: code ends at $3F77, just under the MEMAC window at $4000, and the
map area holds 6.75K, so levels 7, 13 and 16 won't fit yet. M3 needs a new
memory layout.

## M3 base: boot disk and cartridge (KEEN1.ATR, KEEN1.CAR)

```
sh build3.sh <keen1 folder>      # -> build3/KEEN1.ATR and build3/KEEN1.CAR
python3 tools/test_boot.py <keen1 folder> build3 atr|car|car127 1 16 800 1
```

The game now runs without DOS, from a boot disk or a cartridge, and every
level (1–16) loads.

| File | What it is |
| --- | --- |
| `KEEN1.ATR` | Double-density boot disk (1,011 sectors: 3 boot + 256-byte sectors) |
| `KEEN1.CAR` | 1 MB AtariMax flash cartridge (CAR type 42). The start-up bank is in banks 0 and 127, so it starts on old and new AtariMax firmware |
| `src/boot.asm` | Boot sectors: read the table of contents, load the program to $0900 |
| `src/cart.asm` | Cartridge start-up bank: copy the program to $0900, cartridge off |
| `src/keen.asm`, `src/storage.inc` | The game, and reading the storage image from disk (SIO) or cartridge banks |
| `tools/mkimage.py` | Packs program + tiles + sprites + all 16 levels into one storage image, then the ATR and CAR |

Controls: joystick walks, fire jumps, 1–9 and 0 pick levels 1–10, N and P
step through all 16, and R restarts the level.

Memory (no DOS, BASIC off): $0600 page buffer, $0700–$08FF boot loader
(free afterwards), $0900–$3FFF program (ends at $2AE9 now), $4000–$7FFF VBXE
window, $8000–$84FF tables, $8500–$AFFF level map (10.75K), $B000–$BFFF free.
VRAM: $010000 tiles, $03A000 sprites, $050000/$064000 screen buffers,
$07C000 the current level.

Cartridge note: the XL OS halts if the cartridge seems to disappear (TRIG3
stops matching GINTLK in its VBI). While a bank is switched in, the VBI skips
the OS, and GINTLK is set again once the cartridge is switched off. The
simulator checks this on every OS VBI.

Loading times at standard SIO speed (19,200 baud): the disk boots in about
80 seconds and a level loads in 1.5–6 seconds. The cartridge boots in about
3.5 seconds and loads levels instantly.

Test results (simulator): booted from disk, from the cartridge starting in
bank 0, and from the cartridge starting in bank 127, with both MEMAC bank
schemes and random start VRAM. All 16 levels × 800 frames matched the
reference exactly (5,184 updates and about 2,400 screens per run).

## Faster scrolling: drawing only the new edges

A full redraw of 294 tiles took 260 of a frame's 262 lines on real hardware.
Now the screen is a single buffer whose origin drifts through a 208K VRAM
area ($048000–$07BFFF):

- **Crossing a tile column** moves the origin by 16 bytes; **crossing a tile row**
  moves it by 5,376. Only the newly exposed edge is drawn: 14 tiles for a
  column, 21 for a row. Each edge lands in memory that has just scrolled out
  of view.
- **One blitter list per update** holds the edge tiles, the tiles under Keen's
  old position and Keen himself. The VBI starts it right after moving the
  overlay. Its order (new top row, column, Keen, new bottom row) means each
  part is finished before the beam reaches it.
- **A full redraw** happens only at a level start, or when the origin would leave
  the area. It is then redrawn at the far end (lists A and B), which is never
  the part on screen. That allows about 24 tile rows of vertical travel between
  full redraws; horizontal travel is effectively unlimited.
- **The status line** now lives in VRAM bank 1. The VBI switches to bank 0 for the
  XDL and restores the bank the main code was using (a shadow copy kept by
  `vwin`).

Status line: P = CPU time of the last update's drawing, T/M = last/worst full
redraw, D = dropped frames, F = full redraws this level, then the bank step.

Beam-race check: the simulator times every VBI list at the real hardware's
measured blitter speed (4.56 MB/s). It then checks that each tile is drawn
before the beam reaches its first visible line. Across all 16 levels the
tightest margin was 17 lines and nothing was late. The largest list was
11.2K, for a diagonal crossing.

A test build with `-d:TEST_REBASE=1` shrinks the area to two tile rows, which
forces constant full redraws; it passes all 16 levels as well.

## Milestone 3: a full level

```
sh build3.sh <keen1 folder>
python3 tools/test_m3.py <keen1 folder> build3 atr|car|car127 1 16 900 1 warp
```

What a level now does, ported from `PlayerCheckTiles`, `OpenDoor`,
`DoorThink`, `KeenDead`, `KeenExit`, `GivePoints` and the tile animation
code:

- **Animated tiles** (fire, the exit sign, …) cycle at the original rate,
  (inttime >> 4) & 3. The level data carries each tile's four frames; on a
  frame change the visible animated cells are redrawn.
- **Items** give 100/200/500/1000/5000 points and disappear; an extra Keen
  every 20,000.
- **Ship parts** (+10,000), **raygun charges** (+5), the **pogo stick** (flag only
  for now), **keycards**.
- **Doors** open with the matching keycard and sink into the floor, drawn
  over Keen as in the original; without the card Keen is pushed back.
- **Hazards** and falling out of the level kill Keen. He jumps up, flies off
  the top of the screen and the level restarts (straight from VRAM, about a
  third of a second). A ship part picked up in that level is lost, and so are
  the keycards. With no Keens left, a new game starts.
- **The exit** door: Keen walks through it behind the door frame and the next
  level loads.
- **Foreground tiles** (intile −1) are drawn over Keen.
- Yorp statue tiles change as in the original. The message window comes
  later, as do switches and teleporters.

Status line: `L01 S00012300 K04 A005 P YR.. J.VE D000`: level, score,
Keens, raygun charges, pogo, keycards (yellow, red, green, blue), ship parts
(joystick, battery, vacuum, everclear), frames dropped.

The keys 1–9, 0, N, P and R now also start a new game (score and Keens reset).

Drawing order in each frame's blitter list, as in the original's refresh:
new top row, new column, the cells under last frame's Keen and placed tiles,
changed map cells, animated cells that something is drawn over, Keen, the
exit door, foreground tiles, sinking doors, new bottom row, then the
remaining animated cells.

Test (`tools/test_m3.py`): plays next to `keenref.py`, which now includes
the tile checks, death, exit, doors and points, and composes the screen the
original would show. With `warp`, Keen is dropped next to the level's items,
doors (with the right keycard), hazards and exit in turn, the same poke on
both sides. Results, all 16 levels × 900 frames, cartridge (levels 1–9) and
disk (9–16 and on into 1): 0 state mismatches, 0 screen differences in
2,571 screens, 18 doors, 19 deaths, 3 exits, 105 item pickups, no blitter
copy late for the beam (worst margin 25.8 lines), no dropped frames.

Memory: $B000–$BDFF now holds intile, tile numbers, the four animation
frames' VRAM addresses and the per-frame cover map. The program is 13.1K of
the 14K available below the VBXE window, so M4 will move some tables out.

### Fix: freeze during play (Dec 21)

Frame drawing is handed to the VBI with a request byte: bit 0 moves the
overlay, bit 1 starts the frame's blitter list. The first M3 build set these
with two separate stores. A VBI landing between them moved the overlay,
cleared the request and never started the list, and the game then waited for
it forever. The same happened if the blitter was busy at that VBI. Now the
request is written in one store, and a list that can't start yet stays
requested for the next frame. `vbxesim.py` has `NMIJITTER=n` (VBI up to n
cycles late at random) and `BLITMBS` (blitter speed). With them, the old
build froze in all four stress runs (frames 585–3,413) and the fixed build
ran 24,000 frames without one.

## Milestone 4a: objects, pogo, ray gun, 128K

```
sh build3.sh <keen1 folder>
python3 tools/test_m4.py <keen1 folder> build3 atr|car 1 16 1200 1 warp
```

- **128K required.** The game logic (physics, tile checks, objects) runs from
  130XE extended bank 0 at $4000 (`far_call`), with the VBXE window switched
  off while it runs; drawing and loading stay in main memory. Main program
  10K, logic bank 8K, object table at $7000 in the bank. A 64K machine gets
  "needs 128K".
- **Object list** as in the original's PlayLoop: Keen is slot 0, shots and
  (from M4b) enemies follow. Each slot is copied into the working object,
  its think runs, and it is copied back (`objfields.inc`, generated by
  `tools/genobj.py`). RemoveInactive, FindFreeObj, ObjectsCollide and the
  contact calls follow the C.
- **Every sprite** is converted (119, about 50K of VRAM) and the renderer draws
  any number of them, last object first so Keen is on top, clipped at all
  four buffer edges. Foreground tiles go over every sprite.
- **Pogo stick** (KeenPogoAir, KeenPogoGround, including the original's
  missing baseshape when starting from the ground), **ray gun** (KeenShoot,
  SpawnPlayerShot, ShotThink, ShotSplash, ShotContact; a click when empty).
- **Controls**, C cycles them (last character of the status line):
  - `F`: fire jumps, Space pogos, fire + Space together shoots (Ctrl and Alt
    in the original; the shot needs both pressed in the same update).
  - `J`: joystick only: fire jumps, straight up + fire pogos, straight
    down + fire shoots.
  - `2`: Joy2B+: fire jumps, button 2 pogos, button 3 shoots.
- **T**: the original's C+T+Space cheat (pogo stick, all keycards, 100
  charges), for testing.

Test results, all 16 levels × 1200 frames, cartridge and disk: 0 state
mismatches (the object list is compared too), 0 screen differences in
3,468 screens, 81 shots, about 1,500 pogo updates, 24 deaths, 23 doors.

## Milestone 4b: Yorps and Gargs

- **Spawning** as LoadLevel does: the converter puts each level's spawn list
  (info plane values 1-10 and Keen's 255, rows then columns) in the level
  data. Yorps (1) and Gargs (2) spawn now; the others come in M4c. Yorps
  placed before Keen's start tile still look at where Keen was before the
  level started (the original's quirk), so they can start off the wrong way.
- **Rnd**, the second random generator (IDASM.ASM, lagged Fibonacci over 17
  words), reset to InitRnd(false) at each level start. Yorps hop with it.
- **Yorps**: walk, stand and look around, hop, push Keen sideways, get
  stunned when Keen lands on them, die when shot. **Gargs**: stand, then walk
  or charge (and leap) towards Keen when he's on the same ground; touching one
  kills Keen; they die when shot. DyingThink and DeadThink for both.
- **KillKeen vs HurtKeen**: falling out of the level keeps Keen's fall speed
  (the original's copy/paste error), being hurt stops it. Keen touches nothing
  once dead.
- **Speed**: inactive objects are checked straight from the table, collisions
  only pair live objects, only marked rows of the cover map are cleared, and
  list entries that still hold the tile template from last frame only get
  their source and destination rewritten. Sprites are taken only near the
  view, and Keen always keeps a place in the list.

Test: all 16 levels × 1200 frames, cartridge and disk, with warps: 0 state
mismatches (every object compared), 0 screen differences in 3,406 screens.
In plain play (no warps) the busiest level, 12, drops 10 frames in 1,500.
The harness now feeds the reference the input the Atari actually used when it
ran late, and counts an update that finished while it waited to warp.

## Milestone 4c: the rest of the enemies

- **Vorticons**: walk, speed up and slow down, jump at random (Rnd(300)),
  stand and look about, then walk towards Keen. Three hits are not enough:
  they die on the fourth (the original checks health before taking one off),
  the Grand Intellect on level 16 needs 105. A dying Vorticon flashes the
  border between cyan and yellow for 300 time units (BorderFlash). The border
  is now cyan, as in the original.
- **Butler robots**: walk, stop at ledges and walls, step back and turn
  round. Shots don't hurt them, they only reset their stand time. They push
  Keen aside, as Yorps do.
- **Tank robots** (v1.31): fall to the ground, roll, stop at ledges and
  walls, and fire at random. **Enemy shots** (SpawnEnemyShot) start 5 pixels
  below the Tank's top, splash at once if fired into a wall, kill Keen and
  Vorticons, and pass through Tanks and the dead.
- **Ice cannons**: fire an ice ball every 128 time units while near the
  screen (four directions). An ice ball breaks into four chunks on anything
  it hits. One that touches Keen freezes him for 800 units and carries him
  along; then he melts and walks again. A Tank shot breaks the ice early.
- **Level 16's chain**: shooting it drops the block four tiles, one every 32
  units, and kills the Vorticon below (the last one in the object list, as
  in the original; it no longer hangs if there is none).
- **One shared list** for doors, cannons, the border flash and the falling
  block, reusing free entries like FindFreePObj. The converter adds the
  block's tiles to level 16's tile set.
- **Speed**: the working object is now in zero page, the wake-up and
  far-away windows are worked out once per update, collisions skip objects
  with no hitbox and reject most pairs with one test, gravity has exact
  fast paths, hitboxes are added straight in, and a think no longer copies
  in the hitbox and move it is about to recompute. Logic on level 12's busy
  start fell from 47,000 to 32,000 cycles per update.

Test: all 16 levels × 1200 frames, cartridge and disk, with warps next to
every new actor: 0 state mismatches (every object and the border colour
compared), 0 screen differences in 6,691 screens. Scripted runs (`SCEN`)
freeze Keen at a level 8 cannon, let a Tank shoot him, shoot level 16's
chain, and kill Vorticons on levels 3 and 4: all match the reference.

Test key **W** (level 16 only): drops Keen on the ledge left of the chain,
facing it. Shoot right to drop the block.

Known: level 12 starts with four Butlers and five Yorps awake at once. The
simulator (NTSC timing) runs it at about 96% speed there, with dropped
frames. A PAL machine has about 20% more time per frame.

## Milestone 5a: the world map

- The game now starts on the **world map** (LEVEL80). Map Keen walks 4
  pixels per update in eight directions, is stopped by walls and by the
  level entrances marked as blocking, and the camera follows him as in
  ControlMapKeen. Press fire (or the pogo button) on an entrance to play
  that level.
- **Completing a level** puts its "done" tiles on the map (one tile or 2x2)
  and removes its entrance. **Dying** costs a Keen and returns to the map,
  with that level's ship part lost. With no Keens left, a new game starts.
  Keen comes back to the map where he left it.
- **Teleporters** on the map play their tile animation at both ends and
  move Keen. The **secret warp** in a level (tile type 24) drops Keen at the
  third warp spot with the same animation (WarpToSecretLevel).
- Entering a level puts map Keen's x in objlist[0], as the original does, so
  enemies placed before Keen's start face the way they would in DOS.
- The map code runs from 130XE extended bank 1 (bank 0 holds the level
  logic). The converter adds the map's info plane after its tiles.
- Differences for now: the "Keens left" window, the ship's "missing parts"
  window and the status screen (Space) come in M5b; the camera is kept inside
  the map where the original could look past its edge after a teleport.
- Test keys still work: 1-9, 0, N and P play a level directly (death restarts
  it, the exit goes to the next one); R starts a new game on the map.

Test (`tools/test_m5.py`, reference `tools/mapref.py`): 6,000 frames from
cartridge and 6,000 from disk with random input, dropping Keen beside
entrances, teleporters and the ship, then ending each level at once by the
game's own flags (completed, died or warped): 0 mismatches in 3,443 map
updates and 0 screen differences in 1,610 screens, with 55 levels entered,
32 completed, 7 warps, 13 teleports and 2 game overs. All 16 levels still
match in `test_m4.py`.

## Milestone 5b, part 1: windows

- **Text windows** in Keen's own 8x8 font (all 256 characters are now in
  VRAM at $006000): DrawWindow, CenterWindow, the growing ExpWin (one size
  per frame), Print, PrintGrey, DrawTile, DrawSprite and Ack's animated
  cursor. As in the original they are placed from the page's byte-aligned
  start, so they sit a little left of centre and shift with the scroll.
  The frame is drawn a character at a time and the blank inside as one fill.
  Closing a window redraws the screen.
- **Keens left** after a new game and after each death (60 frames, or until
  a button or key).
- **The ship** on the world map: "Your ship is missing these parts", with
  the missing parts drawn, then Ack.
- **The status screen**: score, next extra Keen, Keens, ship parts, raygun
  charges, pogo stick and keycards, as ShowStatusScreen draws them. It opens
  with **Return** (the original uses Space, which is a pogo button here) and
  closes with any key or button.

Test: `test_m5.py`, 5,000 frames from disk and 5,000 from cartridge, with the
windows coming up on the way: 0 map mismatches and 0 screen differences
(screens are not compared while a window is up). Main program space is
now nearly full ($3D6E of $4000); the rest of M5b goes in bank 1.

## Milestone 5b, part 2: Yorp statue messages

- Touching a Yorp statue (tile type 22) shows ShowMessage's window with that
  level's text (levels 2, 6, 9, 10, 11, 12 and 15, v1.31 wording) and
  "Press RETURN:" (ENTER on the PC). Return closes it; so does fire, for joystick players. The
  texts live in bank 1 and are copied to $BF00 to be printed.
- Switches and bridges (ToggleSwitch, BridgeCreate, BridgeRemove) are not in
  any Episode 1 level, so they wait for Episodes 2 and 3.
- Save and load move to M6: in the original you restore from the main menu,
  which comes with the title screen.

Test: `test_m4.py` on all 16 levels from disk and cartridge (the harness now
closes windows with fire) and `test_m5.py` on the map: 0 mismatches.

## Milestone 6a: title screen, main menu, saving

- The game boots to the **title screen**: LEVEL90 from (2, 2) tiles with the
  TITLE bitmap at column 8, line 1, as DrawTitleScreen draws it (no status
  line). The converter streams bitmaps into a 32K picture area at $074000,
  so the scroll buffer now ends there (it drifts a little less before a
  full redraw). The "F1 = help" picture is left out: an Atari has no F1.
- A key or button opens the **main menu** (ExpWin, the animated cursor that
  slides between lines, up/down with the joystick, fire or a key to pick):
  New Game, Continue Game, Story, About ID..., High Scores, Controls.
  Controls picks one of the three
  schemes (1-3); C still cycles them during play.
- **Game over** goes back to the title screen (M6b adds GAME OVER and the
  high scores first).
- **Saving**: S on the world map (F5 in the original) asks for a slot 1-9,
  asks before overwriting, and saves score, next extra Keen, Keens, charges,
  pogo, ship parts, completed levels and where Keen and the camera are. In a
  level it says you can save only on the world map. The disk saves to nine
  spare sectors at its own end; the cartridge saves to sectors 4-12 of a
  formatted disk in drive 1 (128- or 256-byte sectors), with a "Disk error"
  window if there is none.
- **Continue Game** asks for a slot, says when it is empty, and starts on the
  world map where the game was saved.
- The window texts now live in bank 1 and are copied in to be printed, which
  made room for this in the main program.

Test: save, overwrite, game over, then Continue Game, from disk and from
cartridge in the simulator: the game comes back with its score, Keens,
completed level and Keen's place on the map. `test_m4.py` (all 16 levels)
and `test_m5.py` (map, two game overs through the title screen) still match.

## Milestone 6b: Story, About ID, High Scores

- **Story** (ShowStoryText): the title map from (42, 2) tiles with the text
  window of ShowText: columns 4-43, 15 lines of STORYTXT.CK1 laid out 38
  wide exactly as PrepareText and GetLineOffsets do it (the converter does
  that part), grey lines for the `~` headings, and the "ESC to Exit" bar.
  Joystick up/down or the arrow keys (- and =, with or without Ctrl) scroll a
  line at a time: the blitter moves the 14 other lines by 8 pixels and only
  the new line is drawn. Shift with an arrow key is PgUp/PgDn. Esc or a
  button goes back to the menu.
- **About ID** (ShowAboutId): the title map from (63, 2 - 1/4) tiles, the id
  logo and the v1.31 text in grey. A key or button goes back.
- **High Scores** (ShowScoreScreen): the title map from (84, 2) tiles with
  the HIGH SCORES, NAME, SCORE and PARTS pictures, seven names and scores,
  and the ship parts each player had as the part tiles. The defaults are
  DemoLoop's: 100 points each for Yorpy, Gargile and Zzapp!.
- **Game over** (CheckHighScore): with a place in the table, a window with
  GAME OVER, the score, the parts, "You got first place!" and "Enter your
  name:" (up to 12 characters, Backspace deletes, Return or Esc ends it);
  without one, GAME OVER for about 5 seconds. Then the high scores for about
  17 seconds, or until a key or button, then the title screen.
- **Where the scores are kept**: one 128-byte page. The disk keeps it in its
  own sector after the nine save slots; the cartridge keeps it in its flash
  with the saved games (below).
- The small pictures (id logo, HIGH SCORES, NAME, SCORE, PARTS, GAME OVER,
  12.4K) stay in VRAM at $00A000, so these screens need no extra loading;
  the title picture is still the one streamed into the picture area.
- Room: the table of contents now lives in the boot loader's page ($0700)
  and the window variables in the page after it, both free once the game
  runs. The screens themselves run in bank 1 and draw with the main
  program's routines: a blit started from bank 1 switches the MEMAC window
  off again before returning, so the bank's code stays visible.

Test (simulator, cartridge and disk): the Story scrolls a line at a time
both ways and pages to the last line; About ID and High Scores draw; a game
over with 5000 points takes first place, the name typed with a Backspace is
kept, the table is written once, and after rebooting the disk the table
still has the new name. `test_m4.py` and `test_m5.py` still match (the
harness now presses Return through the game over screens).

## Saving to the cartridge's flash

The AtariMax 1 MB cartridge is two Am29F040 flash chips, and the game now
writes its saved games and high scores into the cartridge itself, so the
cartridge version needs no disk at all.

- Banks 104-119 are two 64K flash sectors kept erased by `mkimage.py` (the
  game data ends well before them; bank 127 holds the start-up code).
- Each sector is a log of 256-byte pages: a header page ('K','F',
  generation,'!') and records (128 bytes of the slot, slot number 1-10 in
  the page's last byte). The last byte of a page is always programmed last,
  so a page a power cut interrupted never counts. The newest record of a
  slot wins.
- When a sector is full (254 saves), the other one is erased, the newest
  record of each other slot is copied over, the new record is added and only
  then the new header is written. A power cut at any point leaves the old
  sector in charge. Erasing takes about a second; that is the only pause.
- The first time a cartridge is used, the game writes a header. If it does
  not read back (an EPROM, or a device that loads the image into RAM), the
  game saves to the disk in drive 1 as before.
- The flash code runs in bank 1 with interrupts off while the cartridge is
  banked in at $A000. `vbxesim.py` emulates the chips' unlock, program and
  sector erase commands.

Test (simulator): a save from the map lands in the flash (no disk writes),
survives a reboot of the same cartridge and Continue Game restores it; 300
random saves through `slot_io` switch sectors and every slot reads back its
newest data; the high score from a game over goes to the flash; with a
cartridge that ignores writes the save goes to drive 1 and is found again.
`test_m4.py` (16 levels) and `test_m5.py` still match.

## Milestone 6c (part 1): sound effects

- All 41 sounds of SOUNDS.CK1, played as the original plays them on the PC
  speaker: 145 steps a second, each a pitch or a rest, and a sound only
  starts if its priority is at least that of the one playing (IDASM.ASM
  PlaySound / UpdateSPKR).
- POKEY timer 4 (15 kHz clock / 108) gives the 145 Hz interrupt; channels
  1 and 2 joined at 1.79 MHz play the square wave. `mkimage.py` turns each
  PC divisor d into the POKEY one, 3/4 d - 7, so the pitches are the same.
- The sounds sit in VRAM ($00D200). The game asks for one wherever the
  original calls PlaySound; the main program copies it into pages 4-5 at
  the next frame, and the interrupt plays it from there. Held notes are
  packed so every sound fits in 512 bytes.
- Disk I/O stops the sound timer (SIO needs channels 3 and 4) and starts it
  again after.
- Q turns the sound off and on.
- To make room, the status screen (Return) moved to bank 1.

Test (simulator, with a POKEY timer added to `vbxesim.py`, POKEYIRQ=1): the
world map walk, entering a level and Keen's jump play exactly the notes of
the original; the 16 levels and the world map still match from cartridge and
disk with the sound interrupts running.

## Milestone 6c (part 2): the ending

When Keen finishes a level with all four ship parts, DoFinale plays, step by
step as in KEENDEMO.C:

- the world map with the "returns to the Bean-with-Bacon Megarocket" text,
  typed a character at a time (TypeText);
- the space map (LEVEL81): the ship leaves Mars, flies to Earth while the
  screen scrolls, "?" over it, a turn towards the Mothership, "!", and the
  landing (the original's speed tables, one step per game update);
- FINALE.CK1 (decoded by `mkimage.py`, streamed in as two 32K halves) with
  the bedroom window going on and off with its click, and the talk with
  Mom;
- the flight to the Mothership, "TO BE CONTINUED....", then ENDTEXT.CK1 in
  the text viewer (now taking any text and window height);
- then GAME OVER with the high score entry, the table, and the title.

The sequence is a small script in bank 1 (`fin.inc`) run once a game update;
the main program only loads the maps and the picture. WaitVBL counts (70 Hz)
are converted to game updates. The window pictures (WINDON, WINDOFF) stay
in VRAM at $00E900.

Also fixed: windows wider than 32 columns weren't filled inside.

Test (simulator, cartridge): the whole ending plays through, Esc leaves the
end text, a 12345 score takes first place and the title follows; the 16
levels and the world map still match.

Test key F (on the world map): Keen gets the joystick, battery and vacuum and
goes straight into level 16, just left of the Everclear with the exit beyond
it; walk right to pick it up and leave, and the ending plays. (It goes in M7
with the other test keys.) Also fixed: the ending could start a level again
if the last level entered was still marked as asked for.

Windows are now centred on the screen: the original centres them on column
19, which with this port's column mapping put them 32 pixels left of centre
(the GAME OVER window ran off the left edge); the centre column is now 23.
The end text has a grey note above the 1990 Apogee ordering details saying
they are out of date.

Fixed: no sound in the disk version on real hardware. After each disk read
the OS leaves POKEY's serial port in asynchronous receive mode (SKCTL $13),
which holds channels 3 and 4, so timer 4 never fired. The sound set-up now
writes SKCTL = 3 first. (The cartridge never uses SIO, so it was fine.)

## Clean-up after M6

- **No status line**: the debug line at the bottom (level, score, keys,
  timing) is gone from the XDL, with its code and the 8x8 font it used
  (about 1K of the main program back).
- **No attract mode**: the VBI clears ATRACT every frame, so the OS no longer
  cycles the colours (the border flickered after a while without a key).
- **Loading screen (disk)**: the start-up text stays on the normal screen
  with a dot every 16 sectors until the game's screen comes on; the
  cartridge still switches the screen off at once (it loads in a moment,
  and its banks sit where the OS screen is).
- **Extended RAM cache (disk)**: at start-up the game looks for 16K banks
  it doesn't use: the other two 130XE banks, or many more with an
  Ultimate1MB (or another big expansion). Each keeps 63 disk pages; a page
  read once comes from RAM after that. The disk image now puts what is
  loaded most often first (the world map, the levels, then the title map
  and pictures, the ending), and the cache starts at the world map. With
  only a 130XE the world map and the first levels are cached; with 1MB the
  whole game. In the simulator (130XE) going back to the world map went
  from 47 disk reads to none.

Fixed: a flash of garbage in two places.
- At start-up the VBXE screen came on before the VBI had pointed it at the
  title's view, so for a frame it showed an old part of VRAM. It now waits
  for that first.
- A full redraw that was asked for (closing a window, a level start, the
  ending) always drew into list A's end of the buffer area, even when the
  screen being shown was there, so the redraw was visible. It now picks the
  end the shown screen doesn't overlap (or the far end when the screen sits
  across both, as for a far jump).

### The rolling-ball cursor

Every window that waits for a key now shows the DOS version's rolling blue
ball (font characters 9-12, one step every 4 frames, as Get() does with
WaitVBL(5) at 70 Hz) at the text cursor, and erases it when a key or button
comes in: "Press RETURN" messages and Yorp statues, the ship window, the
save/restore prompts and their "Saved"/"not saved yet" replies, and high-score
name entry. The routine is `wcur` in win.inc; `wack` (Ack) and `wgetkey` (Get)
are built on it.

### Cartridge saves: flash only

The cartridge no longer falls back to a disk in drive 1. Saved games and high
scores go only into the AtariMax flash (tested on a real AtariMax). If the
cartridge can't be written (an EPROM, or a loader that holds the image in RAM),
saving shows "Cartridge error! This cartridge can't be written." and the game
carries on. The disk version still saves to its own sectors.

## Milestone 7: release

- **Test keys only in test builds.** R, N, P, 1-9/0, C, T, F and W are built
  only with `-d:TESTKEYS=1` (`python tools/build.py <keen> --test`, into
  `build3t/`); the tests in `tools/` use that build. The release build in
  `build3/` keeps only the player keys.
- **Esc** asks "Quit to the title screen? (Y/N)" (the original's AskQuit,
  without Dos): Y goes to the high scores and the title, as a game over does.
- **Converter**: `tools/build.py` takes the Keen 1 v1.31 folder or its zip
  (files in any subfolder, any letter case), checks all 27 files against their
  v1.31 MD5s, finds MADS, and builds KEEN1.ATR, KEEN1.CAR and KEEN1.BIN.
  `build3.sh` and `BUILD.BAT` call it.
- **PAL**: the simulator takes `PAL=1` (312 lines, PAL bit in $D014). Logic runs
  at 0.487 updates per frame on PAL against 0.405 on NTSC, so the game keeps
  the original's speed; test_m4 (16 levels) and test_m5 pass with 0 mismatches.
- The loading screen shows the version (v1.0).
- **Status screen fix (v1.0 re-release).** Since the status screen moved to bank 1, it
  closed itself with `jmp wclose` from inside that bank; the full redraw then ran
  bank-0 code over the mapped bank and came back into the wrong code, so the second
  Return (or the moment after the first) crashed, jumped to a random level or
  teleported Keen on the map. `show_status` now calls bank 1 and closes the window
  from the main program. Open/close three times on the map and in a level: the
  stack is back where it was each time.
- **Loading text fix.** The loading message went out with CIO PUT RECORD, which
  stops at the first EOL, right after the clear-screen character, so only the dots
  ever showed. It now uses PUT CHARACTERS, and reads "Loading, please wait."
  (the cartridge shows it too).

## KeenBuilder (Windows app)

`tools/keenbuilder.pyw` is a small Tk window over `tools/build.py`: pick the Keen
1 zip or folder (checked against the v1.31 checksums at once), pick an output
folder, Build, Open folder. It builds in a scratch copy of `src/` and `tools/`,
so it can run from a read-only place. `tools/keenbuilder.spec` makes it one
`KeenBuilder.exe` with Python, the converter, the game source and MADS
(`tools/mads.exe`, 2.1.7, MIT) inside; the GitHub workflow builds it on Windows.
`build.py` now runs the converter in-process (no second Python needed), and
MADS 2.1.7 and 2.1.9 give byte-identical images. Tested: the app on Linux under
Xvfb and as a PyInstaller one-file build (KEENBUILDER_AUTO="zip|out" drives it
for tests), output identical to the command-line build.

## 1.0.1: writes that reached the wrong memory

Found in Keen 3 on the real Atari (VBXE, Ultimate 1MB) as a freeze when a level restarted.
Once a frame the VBI can write the new screen address through VBXE's window at $4006-$4008, and
the text windows write a blitter list at $7E00. Both could happen while an extended memory
bank was selected at $4000. By all the evidence an Ultimate 1MB then takes the write too,
so three bytes landed in the game's own code or data (at the start of the logic bank, the
map bank or a disk cache bank).

This game has the same code. It was never seen to freeze this way.
Fix: PORTB selects main memory around both writes.
Nothing else in the game changed; saved games keep their format.

The simulator counts such writes (m.leaks) and the tests fail if there are any;
BUSLEAK=1 lets them reach the bank. With it v1.0 hung after a game over in one map run of
3,000 frames (test_m5, ATR, seed 3) that runs through without it, and in v1.0.1 with it.
All 16 levels and the map match on ATR and CAR.

test_m4.py also finds the objects with U1MB=1 now.
