# Development log — Commander Keen 3 VBXE

A port of Commander Keen 3, *Keen Must Die!*, to the Atari 8-bit with VBXE. It
starts from the Keen 2 port's v1.0.1 engine but has its own copy of the source,
here in `keen3/`; `keen1/` and `keen2/` are not touched.

The rules come from K1n9_Duk3's reconstructed Keen 1-3 source (GPL v2), compiled
there with EPISODE = 3 and VERSION = 1.31. No id Software data is in the
repository: every build reads the player's own Keen 3 v1.31 files. The GOG
edition is v1.31 (KEEN3.EXE: 61,599 bytes, CRC 723DB48E, as in his list).

## Milestone 0: data, layout and budget

```
python keen3/tools/ck3check.py <Keen 3 folder or zip>         # limits and levels
python keen3/tools/ck3dump.py  <Keen 3 folder or zip> <out>   # pictures, texts, sounds
python keen3/tools/build.py    <Keen 3 folder or zip> --test  # -> keen3/build_t/
python keen3/tools/test_levels.py <Keen 3 folder> keen3/build_t atr|car|car127 15 15 3000 5 warp
```

### How the files differ from Keen 2

- 624 tiles, 148 sprites, 14 bitmaps, 45 sounds. The tile tables in KEEN3.EXE
  have 715 entries; the last 91 are not used.
- An item taken leaves the first tile of its row of 13 in the tileset, and an
  opened door leaves the tile on its left (Keen 2: 143 or 276). The converter
  adds those tiles to each level; `co_blank` finds the index by tile number.
- Every hitbox is in whole pixels, so its low bytes are 0 and are not stored:
  592 bytes less in the logic bank, and a shorter `hitbox`.
- Level 9 has two starts (255). LoadLevel uses the last one.
- No level has a switch, bridge, light switch, message statue or warp tile.
- The world map's hidden values are up to $FFE. `map_code` (mkimage.py) turns
  each into one byte; the teleporters' destinations are at +$F0 in the header.

### VRAM

| Area | Address |
| --- | --- |
| Small pictures: IDLOGO, HIGHSCOR, NAME, SCORE, GAMEOVER | $00A000 |
| Sounds: 6,444 bytes and a 512 byte margin | $00D200-$00ED2B |
| Tiles | $010000-$036FFF |
| Sprites | $037000-$0481FF |
| See-through foreground tiles | $048200-$0495FF |
| Scroll area | $049600-$072FFF |
| Pictures | $073000 |
| Current level: 4K of tables, then the map (16K at most) | $07B000, $07C000 |

### Level 15: the row window

Its map is 128 x 120 cells, 15,872 bytes with the engine's four spare rows.
Main memory has 10,496 bytes for a map. So the whole map stays in VRAM and main
memory holds 80 rows of it, row y at place y mod 80. The row address table was
already how everything reads the map, so only the table's rows 80-127 changed.

`row_slide` (keengame.inc) runs before each picture. It keeps up to 32 rows above
the camera in the window and 47 below its top row (fewer at the map's ends, where
there are no more); nothing reads further than about 20 away (RemoveInactive puts things to
sleep there). A row that leaves is first written back to VRAM with whatever
changed in it. The copy in VRAM is therefore no longer the level as it was
loaded: a restart has to load the level again. The game always does that (a
death goes back to the map); the test keys' restart now does too.

Tests (level 15, Keen only, with warps from top to bottom), every map cell
compared with the reference model on every screen: 0 state mismatches in 5,515
updates and 0 differences in 1,862 screens. That is seven runs: disk, cartridge
(with and without warps), PAL, a 4K-bank core with random VRAM and an Ultimate
1MB, late interrupts, and every 9th cartridge switch-off lost. A build without
the write-back is caught as soon as an opened door leaves the window.
Without warps the level runs at 100% speed.

The other 15 levels, Keen only, 500-600 frames each from cartridge, and levels 9
to 14 from disk too: no differences.

### Code space

Bytes free, with Keen 3's data:

| | Main program | Logic bank | Map bank |
| --- | --- | --- | --- |
| Keen 2 v1.0.1 engine, unchanged | 513 | 710 | 1,748 |
| Now: Episode 2's own code out, row window in, 80 objects | 470 | 1,708 | 3,675 |

The test build has only 9 bytes of main program left. Before M1 adds to it,
some of it has to move to a bank.

- The object table has 80 slots, as in the original (Keen 2: 48). Level 5 starts
  with 46 in use.
- What Keen 2 lost here (Elites, Guards, Scrubs, rays, switches, bridges) freed
  1,742 bytes of the logic bank. Episode 3's six new enemies and the turrets
  should need about as much, which is all there is.
- So the Mangling Machine gets a third 130XE bank (M4). On a plain 130XE the
  disk cache then has one bank left. Messie, the teleporters, the boss intro's
  text and the ending go there too if the map bank fills up.

### Messie and no direction

UpdateMessie reads dirtilex[ctrl.dir] and dirtiley[ctrl.dir] with ctrl.dir = 8
when no direction is pressed, one past the end of both. In KEEN3.EXE's stack
frame that is the next array each time: kessieshapes[0] = 144 and
dirtilex[0] = 0. The cell it looks at is 144 further on in the map, and from
none of the 256 cells of Messie's path is that a shore cell ($2200). So Keen
never gets off without a direction, and the port needs no special case.

### Not in yet (after M0)

No actors are spawned. An Ankh can be taken but does nothing. The world map has
only its levels, the ending is a placeholder, and the status screen, high
scores and test_map.py are still Keen 2's.

## M1: Keen in all 16 levels

- The Ankh: 1,400 tics each (they add up), counted down 6 per update. While it
  runs HurtKeen does nothing and a Youth can't stun Keen; falling out of the
  level still kills. The halo (sprites 61 and 62) goes over Keen, 8 pixels left
  of and above him, and blinks for the last 250 tics.
- The status screen is Episode 3's: Ankh time in seconds (tics / 144) and the
  four keycards. The high score screens no longer mention cities, and a saved
  game no longer has them (its mark is K3S 1).
- Room: the main menu, the Controls menu and the saved game's fields moved to
  the map bank (mnbank.inc), and a palette routine nothing called went out.

| Bytes free | Main program | Logic bank | Map bank |
| --- | --- | --- | --- |
| Release build | 1,117 | 1,561 | 3,287 |
| Test build | 656 | 1,561 | 2,908 |

One known difference: the original's status screen still shows what was left of
the Ankh's time after Keen is back on the world map. Here it shows 0, because
the map starts like a level. Look at it again in M5. (Done in M5.)

### Tests (simulator)

- test_levels.py compares the Ankh's timer too. FOCUS=27,1,1 picks the kinds of
  tile Keen is dropped on first. Without it the random runs never met an Ankh
  or an exit. All 16 levels from both images; Ankhs of levels 3, 9, 10 and 14
  on hazards, blinking and running out; the exits of levels 1 to 15 (level 16
  has none); PAL, U1MB, 4K banks, junk in RAM and VRAM, late NMIs and lost
  cartridge switch-offs: no differences. Slowest run 98.3% speed (level 16, with
  restarts in it).
- test_start.py (new): cold starts with other junk in memory each time, the whole
  map against LEVEL80.CK3, and Keen pushed at each of the four gates. 16 from
  cartridge and 12 from disk: no fault. OPENGATE=1 opens the first gate on
  purpose, and the test finds it. (Its first version did not: the Keens-left
  window was still up and Keen never moved.)
- Menu, Controls, status, save, power off, continue, game over and name entry
  looked at from both images. All 45 sounds as in KEEN3.EXE.
- The I window's GATE line now shows level 2's gate (49, 45): 82 is closed.

M1 was tested on the real Atari and approved on Dec 23.

## M2: Grunts, Youths, Balls, Jacks, platforms and turrets

- Grunts, Youths and the sideways platform came with the engine. New: the
  up-and-down platform (it waits 75 tics at the top, none at the bottom), the
  Ball (Keen can ride it), the Jack (it hurts), and both turrets, invisible
  objects that each fire every 400 tics.
- As in the original, turrets fire and sound wherever Keen is in the level. A
  shot far off screen goes away on the next update. Turret shots kill Grunts
  but not Youths.
- Balls and Jacks start towards Keen in both directions, and one that is
  spawned before Keen looks at his position from before the level. After a death
  that can be above the map, so y is compared signed. (The first version did
  not, and Balls set off the wrong way after a restart. The test found it.)

### Drawing order

With crowds in the top rows, sprites came up to 21 lines too late for the beam
(one frame without part of a sprite). Two changes in msprite.inc and sprprep.inc:

- a background cell under several of last frame's sprites is copied once, not
  once per sprite (bit 7 in the cover map);
- the list goes down in bands of two rows. A sprite is drawn as soon as its
  rows are erased and the sprites under it are drawn (SK). Before, sprites that
  overlapped only in height all waited for each other.

After that no sprite was late in any run whose list was checked (RACELOG=1
lists what is late). Queued background animation still can be, which is
harmless.

| Bytes free | Main program | Logic bank | Map bank |
| --- | --- | --- | --- |
| Release build | 987 | 1,178 | 3,287 |
| Test build | 526 | 1,178 | 2,908 |

M3 has to fit in the 1,178 bytes, or part of it moves to another bank.

### Tests (simulator)

- All 16 levels x 1,000 frames from both images: 0 differences in 12,019 updates
  and 4,397 screens. Each new rule was used at least a few times, among them 7
  Grunts and 3 Youths shot, 24 stuns, 79 updates touching a Ball, 235 a platform,
  250 turret shots. A turret shot killing a Grunt was played by script (level 9,
  both images).
- PAL, U1MB, 4K banks, junk in RAM and VRAM, late NMIs, lost cartridge
  switch-offs: no differences. Sounds and the first gates (8 cold starts) too.
- Speed: 98.8% or more in every level run, restarts included. Level 9 (45
  objects, 11 turrets) 99% on NTSC and PAL. In levels 2 and 6 an update with a
  crowd takes just over a frame; the missed time is made up.

### M2B: a freeze on the real Atari (Dec 24)

M2 was fine in Altirra. On the real machine Keen died in level 2, flew off the
screen, and the game stopped. The cause is NOT proven.

- Not reproduced from the game's own code: 144 deaths by Grunts in levels 2 and
  6 with the sound IRQ, U1MB, late VBIs, junk in memory and blitter speeds from
  3 to 13 MB/s all restarted. (NMIJITTER in vbxesim.py could fire two VBIs for one
  frame, one inside the other. That gave the same picture but can't happen on the
  Atari. Fixed in the simulator. POKEYIRQ=1 should be on in every run from now.)
- What does give the same picture: the cartridge coming back by itself
  (CARTBACK=n). The XL OS stops for good when TRIG3 isn't what GINTLK says. The
  VBI now looks first, switches the cartridge off again and counts it (cback).
  This only explains the freeze if it happened from the cartridge.
- Test builds have a stop screen: when the main program has done nothing for 13
  seconds, the VBI shows a text screen. Lines 2-3: BYPASS TRIG3 GINTLK BLITTER
  PORTB SP pend vbilock / curbank level mapmode think gone done lives inb1 /
  cfix cback rfix lbad sioerr sdev spg nbcb. Line 4 is the stack: Y X A P PCL
  PCH, then the callers. No stop screen after a freeze = the CPU or the NMI is
  dead.
- Disk reads that fail are counted (sioerr); they are still retried for ever.

Free: main 955 (release) / 136 (test).

### M2C: the photo (Dec 24)

M2B stopped on the real Atari, from the cartridge (sdev = 1), while level 2 was
starting again after a death. The photo: PORTB E3, SP 23, vbilock 1, level 1,
gone 0, lives 3, cfix / cback / rfix / lbad / sioerr all 0. Stack: 1F FF 00 20 3D 1B
| 48 69 3D 69 BC 0A 89 1D 59 69 3D 69 BC 0A.

- cback = 0: the cartridge did not come back by itself. M2B's guess was wrong.
- The stack is mul16 <- spr_prep <- prep_far <- far_call <- touch_up, over and over,
  without a return address for render. So mul16 runs past its end into render,
  which follows it: its RTS ($1B52 in M2B) was no longer an RTS.
- In the simulator, changing that byte from 60 to E0 (one bit) gives the same
  stack. The real wrong value isn't known.
- In 40 deaths in the simulator nothing writes to any instruction of the main
  program except the operands it changes on purpose. So it is either a write the
  simulator doesn't show or the memory itself. Keen 2's gate (a map byte that
  lost bit 7, cause never proven) looks alike, also only from the AtariMax.

M2C (test builds only): src/ck.asm in extended bank 2 holds a clean copy of the
program's instructions and compares: id 1 a level ends, 2 after every storage
page, 3 level copied to RAM, 4 before the first picture, 5 a few pieces per
frame (all in 3 seconds), 0 the 13-second stop. The screen: line 5 = id, storage
page, number of wrong bytes; lines 6-7 = address, right, wrong. It covers the
main program only, not the logic and map banks. Bank 2 is not used by the disk
cache in test builds. M4 needs that bank: move or drop the checker by then.

### M2D: the cartridge as little as possible (Dec 24)

M2C on the real Atari: after a death, back on the world map, Keen could walk; the
button (into a level) froze the game. No screen from the checker or the 13-second
stop, so probably the CPU or the interrupts were dead (or it was not left long
enough). The same steps pass in the simulator. What the freezes share: a level
being read from the real cartridge. Cause still NOT proven.

- Extended RAM (Ultimate 1MB, or the free 130XE bank) is now filled from the
  cartridge at start-up (xpre), as far as it goes. With an Ultimate 1MB that is
  everything from the world map on: 0 cartridge accesses later except saves.
- What isn't in extended RAM is read with the cartridge on once for the whole
  level (load_pages, pg_bulk), not on and off for every 256-byte page.
- Test builds: the VBI keeps the last 8 frames at $0110 (PCL PCH SP PORTB id spg
  vbilock frame). After RESET they are shown: through DOSINI if the cartridge
  stays off, at start-up if it comes back.

Tests: all 16 levels from the cache, 6 from the cartridge without it, 4 from
disk; 24 entries from the map with fire after deaths; saves; lost switch-offs: no
differences. Free: main 838 (release) / 58 (test).

### M2E: self-test for the damaged byte (Dec 25)

M2D on the real Atari, from the ATR (sdev 0): "DAMAGED", id 4, one byte: $1E74 (the
operand of `adc c16_lo,y`) was $F9, had become $F2. The check just before (id 3)
passed, so it changed during the set-up in start_level. So reading the cartridge is
NOT the cause, as M2C/M2D supposed. In the simulator no instruction writes there:
23,267 writes in that stretch logged, none near $1E74. Cause still NOT proven.

- Test key X: the self-test. Starts level 2 and the world map in turn, checks the
  program after each step, repairs and notes damage (15 finds), until a key, the
  15th find, 1,024 rounds or a 13-second hang. Then the results: rounds (hex), and per
  find: mode + step, address, right, wrong. Mode changes every 4 rounds: bit 0 no
  sound IRQ, bit 1 no VBI, bit 2 VBXE's picture off; bit 3 set: only misread, the
  second reading was right.
- Steps: 3 level copied to RAM, 7 after lv_setup, 8 level_init, 9 map_setup,
  4 before the first picture, 1/2 storage, 6 level running.
- The RESET recorder's screen is gone (room). vbxesim.py knows NMIEN.

Simulator: 38 rounds clean from the CAR, 20 from the ATR; 15 deliberate changes all
found and repaired; a deliberate hang ends in the results. Normal play as M2D.

### M2F: the game plays by itself (Dec 25)

M2E on the real Atari: the self-test ran 162 rounds without a find. But the old map
check window had shown a new case: video memory's sum right (6D58), RAM's 6E02 right
after loading, rfix 0. So the map in RAM was verified after the copy, then changed
before map_setup: the same stretch as M2D's byte. The sum is off by $AA (perhaps one
0 that became $AA). A trace of that stretch: all stores go to fixed places, none to
the map or the program. Cause still NOT proven. M2E never played (no sprite lists,
no deaths) and didn't check the map.

- X now starts a game that plays by itself: level 2, moves at random, Keen dies after
  1-6 seconds (or not much later), the map, level 2 again: about 12 s a round.
- The map in RAM is compared with VRAM too (mck): steps 7, 8 and $A (on the map,
  before a level). Program and map: damage is put right, noted, the game goes on, in
  X's game and in normal play. So M2F may survive what froze M2-M2D.
- I (or a hang) shows the list: rounds; per find flags+mode+step, address, right,
  wrong. First digit: 1 no sound IRQ, 2 VBXE's picture off (both while loading), 4 a
  sound was playing, 8 only misread.
- The map check window is gone.

Simulator: ATR and CAR, with and without Ultimate 1MB, 16 levels: no false alarms; 12
deliberate changes in program and map found and put right; levels as the reference.

M2F on the real Atari (Dec 25): 78 rounds of X and 3 rounds of normal play, no
damage, no freeze. The cause of the freezes stays unknown; a marginal PHI2 (the same
machine has trouble with Street Fighter II) fits best. M2 approved with the checks
left in all test builds.

## M3: Women, Meeps, Ninjas and Foobs (Dec 25)

New file src/actors2.inc (logic bank), contacts in actors.inc. As in the original:

- Woman: 5 hits. Turns at edges, throws fire at random. Her fire splashes on all but
  Women and the dead, kills Grunts and Foobs, not Youths. Fire thrown into a wall
  splashes at once.
- Meep: 1 hit. Its note goes through walls and hurts Keen.
- Ninja: 4 hits (the original tests health before it subtracts). Jumps only when Keen
  is at most 5 tiles above or below.
- Foob: harmless. Yells when on screen, runs away from Keen, dies when touched or by
  any shot. Runs on the spot at a wall (the original's xspeed = 1).

Speed, found with SPAN=1 in test_levels.py (time of every pass):

- Starting a sound copied 512 bytes with the slow general loop: 0.85 frames. Now a
  tight loop, one page if the sound fits.
- Foreground tiles were redrawn once per sprite over them. Now once per band (bits
  1-6 of the cover map).
- See-through tiles reuse last frame's blitter entry (bcbkind 2).
- Longest pass in level 5: from 4.2 to 3.2 frames (an update is due every 2.5). In
  levels 12 and 14 a crowd (38 awake, 14 on screen) still takes about 4: the
  picture is choppier for a moment, and in a pile of 15-18 (only with an Ankh) the
  game slows down too. No single hot spot is left.

Test builds: any key leaves the list (I). X's controls moved to ck.asm.

| Bytes free | Main program | Logic bank | Map bank |
| --- | --- | --- | --- |
| Release build | 774 | 179 | 3,287 |
| Test build | 15 | 179 | 3,287 |

M4 doesn't fit in the logic bank: it has to go to another bank. The checker is in
extended bank 2.

Tests (simulator): 16 levels, ATR and CAR, with and without Ultimate 1MB, 4K banks,
PAL, junk in memory: 0 differences in 10,611 updates and 2,881 screens. HUNT=4,5,6:
Women, Ninjas and Meeps shot dead. 45 sounds, cold starts, deaths, the recorder: OK.
PAL only in the simulator. test_levels.py: after a warp in level 15 the enemies at
the old place sleep on both sides (their rows have left main memory).

Test key J (Dec 25): the level again with Keen at the start of its next Woman, Meep or
Ninja, with an Ankh (about a minute) and 100 shots. From the world map: level 4,
which has all three (3 Women, the Meep, 4 Ninjas, in that order).

## M4: the Mangling Machine (Dec 25)

New file src/machine.inc (logic bank): sparks, heart, arms, feet, and both
explosions. As in the original (KEEN3ACT.C):

- A shot spark or heart: border flash, 1,000 points. The sixth spark stops the arms
  and blows them up. The heart needs no sparks first: it removes the feet and every
  sprite but Keen, blows up the machine row by row and ends the level.
- Mortimer's talk before the level: played by the script engine of the ending
  (fin.inc, F_PLAY goes back to the game), each time the level starts, also after a
  death. Esc, Space or a button skips it; one still held from before must be let go
  first. S, Return and the test keys do nothing during a script: a window opened in the
  middle of a sentence spoiled the rest of the text.
- The text is read from the player's KEEN3.EXE (ck3data.boss_text), not in the repo.

Room: preparing the sprites (sprprep.inc) moved to the map bank. No third 130XE bank is
needed; bank 2 stays free in the release (checker in test builds).

| Bytes free | Main program | Logic bank | Map bank |
| --- | --- | --- | --- |
| Release build | 767 | 121 | 1,669 |
| Test build | 1 | 42 | 1,669 |

More test code has to go to ck.asm. M5 has to use the map bank or bank 2.

Speed: with both arms and both feet moving the level runs at 91-98 % of full speed.
About half the passes take 3 to 3.6 frames instead of 2.5. No hot spot is left. The
sprites are never late for the beam; queued background animation can be (harmless).

Test key K: a shot at the next spark (all six, also those off screen), then the
heart. After the machine comes the ending (M6).

Tests (simulator): 16 levels, ATR and CAR, with and without Ultimate 1MB, PAL and 4K
banks: 0 differences in 14,604 updates and 3,097 screens, with the machine destroyed
completely. (Two level 16 runs of the first batch were repeated: the model's K key
changed while they ran.) Talk: skipping at four moments, held buttons, 19 other keys,
after a death. 45 sounds, 8 cold starts, deaths, self-playing game, J: OK. PAL only in
the simulator.

test_levels.py: KSHOT=n presses K every n frames; INTRO=1 keeps the talk.

### M4B: a freeze on level 16 on the real Atari (Dec 26)

From the ATR, 7th try, Keen just dead, no list; K seemed to do nothing. The photo shows
the left arm's hand twice: where the untouched map has it (row 10) and once more at the
arm's lowest place (row 16), with no pole between. That fits a left arm whose stored y
was already 16 instead of 10 when it first moved. Cause NOT found: about 160 lives on
level 16 in the simulator, with and without K, had no freeze and no such arm.

The checks since M2D covered the main program and the map only, not the logic bank and
the map bank (enemies, machine, key K, sprite preparation). Now they do:

- ck.asm keeps copies of both banks in the last two banks of the disk cache (which gets
  two banks fewer). Only with an Ultimate 1MB; a 130XE has no room.
- 32 bytes in every pass, and everything when Keen has died and when a level is ready.
  Damage is put right and listed; the step digit is B (logic bank) or C (map bank).
- build.py finds what the banks change in themselves (bank_vars); that isn't checked.
- Not covered: variables and tables in RAM, the checker's own bank, the OS.

K also gives about 8 seconds of Ankh now. The first two sparks it hits are at the top of
the machine, usually off screen.

Tests (simulator): 8 deliberate changes in the two banks found and put right; no false
alarm in 30,000 frames of menus, map and levels; levels 2, 5, 9, 12, 14, 15 and 16 as the
model; 4 cold starts.

### M4C: the state screen (Dec 26)

A second photo (Keen alive at his start) shows both arms with one step painted on the
untouched map: the left arm down at row 16, the right one up at row 12. So this isn't one
wrong stored position, as M4B's notes suppose. Still NOT found. Tried without a failure:
the blitter at 4.56 and 3 MB/s (BLITMBS), 60 more lives, skipping the talk throughout.

Found on the way: the "13 seconds without a sign of life" report could not appear. The
check before it takes longer than a frame, and the next VBI started it all over. NMIs are
off first now. So "no report" said nothing about the hang in M2D-M4B.

diag.inc (map bank): SELECT (from the VBI), RESET (CASINI, also when the 6502 has jammed)
or 13 seconds of silence show stack, 40 variables, the first six pobjs, the map in RAM at
the arms (rows 10-18, columns 5 6 17 18) and the damage found. The order is in the file.

### M4D: the freeze explained and fixed (Dec 26)

The M4C page (RESET; SELECT didn't come) from the real Atari: vbilock 1, gone 1, the map in
RAM already fresh, the arms still the old life's, pobjcount 16 (normal: 6), no VBI since 45
frames after the last sign of life. So the 6502 died at the start of lv_setup.

Cause: the VBI wrote the overlay address through VBXE's window (WIN+6..8 = $4006-$4008)
while PORTB could have an extended bank selected. By all the evidence, with an Ultimate
1MB the write also reaches that bank. In the logic bank $4006 is
"lda #0 / sta pobjcount" in lv_setup:

- the list of arms and feet wasn't cleared: old arms went on beside the new ones (the
  "ghosts" in the photos), until the list was full;
- or the address bytes made an instruction that stops the 6502: the freeze.

It can hit the map bank, the checker's bank (its "stopped" entry is at $4006) and the disk
cache's banks the same way. M2's damaged map may be from the cache; not proven.

Shown in the simulator: BUSLEAK=1 models it. The M4C build then gave the ghosts with one
random game and the freeze with another. With M4D the same games run through.

Fix: PORTB = pb_main around the write in the VBI, and in wblit (it wrote its BCB at $7E00
over the map bank: unused there, so harmless so far). RULE: never touch the MEMAC window
with an extended bank selected. test_levels.py fails if it happens (m.leaks).

Keen 1 and 2 have the same VBI code and the same lv_setup at $4000. (Fixed there on Dec 27:
Keen 1 v1.0.1, Keen 2 v1.0.2.)

Tests with BUSLEAK=1: 16 levels, ATR and CAR, three in PAL: 0 differences; cold starts,
45 sounds. Free in the test build's main program: 4 bytes; release 739.

M4D works on the real Atari (Dec 27).

## M5: the world map (Dec 27)

messie.inc (map bank): Messie, the teleporters, the ship. mapref.py is the model.

- Messie (UpdateMessie): 2 pixels a pass, 8 passes a cell, 130 passes at the seaweed. Her
  shape is chosen before the state changes, so it is a pass late, as in the original. She
  keeps her place between levels; a new or loaded game puts her back at (35, 8).
- Keen gets on by touching her sprite's box (32 x 24, his top left corner), off where a
  shore cell lies in the stick's direction. 30 passes before he can get on again.
- Riding, the original reads past its direction table with the stick in the middle. No
  shore cell can come of it on this map (M0), so no direction = no check.
- 16 teleporters: tiles 130-133 twice here, twice there, 134 after. WaitVBL(4) and the
  refresh = two updates a tile. Hold the button and Keen goes on from there: also in the
  original (Episode 1 waits for the button, 3 doesn't).
- The ship: one of the four remarks from the player's own KEEN3.EXE.

Port differences: the camera is clamped after a teleporter (number 7 is at the edge) and
at the start; a game saved while riding Messie also saves the camera where Keen stands (the
original restores him where he got on, but the view where Messie was, so he can be out of
sight); the ship's window waits for the button that opened it to be let go.

The status screen on the map shows what was left of the Ankh, as in the original. A new or
loaded game starts it at 0.

The checker (ck.asm), the damage list, the state page (SELECT/RESET), the self-test (X) and
J and I are gone from the test builds: the freeze is explained. Test keys now: T, K, C, R,
N, P, D, E, 1-9, 0.

The story and the ending's text moved from the map bank to VRAM ($F000, vtx_get in
win.inc). Free now, release / test: main 667 / 504, logic 121 / 37, map bank 3,908 / 3,856.

Tests (BUSLEAK=1 in part, NTSC and PAL, with and without Ultimate 1MB):

- test_map.py: about 70,000 frames, ATR and CAR, with saves, power off and continue:
  0 differences in Keen, camera, Messie, sprites, map and screens. RIDE=1 (17 rides, 16
  landings), RIDE=tele (every teleporter twice).
- 24 cold starts: map right, all four gates closed. 16 levels ATR and CAR, 3 in PAL:
  0 differences. 45 sounds.

M5 approved (Dec 27).

## M6: ending, title, menu, story, high scores, sounds (Dec 27)

The ending (DoFinale) is a script for fin.inc, made by mkimage.py (fin_script) with the
texts of the player's own KEEN3.EXE. Keen 2's flights, explosion and their commands are
out; new are F_TILE, F_FLASH and F_KEY.

- The photos: tile, PhotoFlash, tile. The flash sets EGA colours 0-7 to 8-15 in VBXE's
  palette (and 16, the sprites' black) for 3 updates: the click and WaitVBL(2). The
  original flips between two pages and only one has the "Thank you!" window, so the window
  is away during each flash. The same here.
- FINALE.CK3 loads in two halves. The palette is black meanwhile (the original fades out).
- KEENSLEFTSND, then MORTIMERSND while the end text can be read already. The original only
  lets you scroll after the first sound.
- A note before the 1990 ordering details says they are out of date, as in Keen 1 and 2.
- After it CheckHighScore, the table, the title.

Sounds asked for in map bank code start at once now (snd_svc selects the main bank and puts
the map bank back). Before, they waited until that code was done.

High scores: names and scores are 5 columns further right than in episodes 1 and 2, as in
the original. Title, menu, Story, About ID and Controls work as in Keen 2's port: the title
waits for a key, no demo loop; no Ordering Info and Previews.

Test builds: level 16 picked with a test key now goes to the ending too, not to level 1.

Free, release / test: main 672 / 502, logic 121 / 37, map bank 3,865 / 3,813.

Tests: test_fin.py compares the ceremony, the five photos and FINALE.CK3 pixel for pixel and
the order of the sounds: ATR and CAR, 0 wrong. Ending after level 16 by both ways, a high
score still there after power off (ATR, CAR). 16 levels ATR and CAR, 3 in PAL; the map with
saves, ATR and CAR; 45 sounds; 8 cold starts: 0 differences.

For M7: the manual should warn of the five full-screen flashes.

M6 approved (Dec 28).

## M7: release 1.0 (Dec 28)

- **Test keys only in test builds** (`--test`; the loading text then says TEST). In the
  release build every other key code, with and without Shift, was tried on the map: nothing
  happens.
- **No memory checker in the game.** The freeze it was for is explained and fixed (M4D).
  What stays is the check of each level after loading, as in Keen 2.
- **KeenBuilder 3.0** builds all three episodes from one folder or zip. Its output is
  byte-identical to each episode's `tools/build.py`; for Keen 1 and 2 also to v1.0.1 and
  v1.0.2. Checked with the script, its window, a zip and a PyInstaller one-file program, all on
  Linux; the Windows .exe is made by GitHub Actions. A tag `keen3-v...` starts it too.
- **PAL** (simulator only, there is no PAL machine to test on): all 16 levels, the map with
  saves and power-offs, and the ending: 0 differences.
- Release build: the map with saves on disk (PAL, Ultimate 1MB) and cartridge (junk in RAM),
  24 cold starts with all four gates pushed at: no faults.
- test_levels.py: beating level 16 ends the run, as the ending follows since M6.
