# Keen 4 VBXE - development log

## Milestone 0: the data

Keen 4 is another program than Keen 1-3, so the readers are new. The tables are
in KEEN4E.EXE itself (LZEXE, unpacked with `unlzexe.py`); `ck4data.py` holds
their places for v1.4 EGA and checks the files and the unpacked program by CRC-32.

| Data | Where |
| --- | --- |
| Pictures, sprites, tiles | EGAGRAPH.CK4, Huffman compressed |
| Levels | GAMEMAPS.CK4, Carmack and RLEW: background, foreground and info plane |
| Tile properties | in the program: top, right, bottom, left, misc, animation |
| Keen's actions | in the program: 30 bytes each (sprites, type, timer, speeds, next) |
| Random numbers | in the program: US_RndT's 256 bytes |
| Sounds, music | AUDIO.CK4 |

`ck4check.py` finds no level that breaks the port's limits. The most background
tiles are 286 (level 10), the most foreground
tiles 409 (level 1). Level 1 leaves the least VRAM free: 122,112 bytes.

## Milestone 1: Keen in the levels

```
python keen4/tools/build.py <Keen 4 folder or zip>          -> keen4/build/
python keen4/tools/build.py <Keen 4 folder or zip> --test   -> keen4/build_t/ (test keys)
python keen4/tools/test_levels.py <Keen 4 folder> keen4/build_t atr|car|car127 1 17 250 1 warp
python keen4/tools/test_title.py <Keen 4 folder> keen4/build_t atr|car|car127 cards|easy|normal
python keen4/tools/test_help.py <Keen 4 folder> keen4/build_t atr|car|car127 0..4|title|ending
python keen4/tools/test_sound.py <Keen 4 folder> keen4/build_t atr|car|car127 effects|play|wonder|0..18
```

All 17 levels load. Keen walks, jumps, pogos, slides over slopes, holds on to
edges and climbs up, looks up and down, jumps down through platforms, and swims
in the Well of Wishes with his bubbles. Deadly tiles, falling out and leaving a
level work. Nothing else is in the levels yet.

### Source files

| File | What it is |
| --- | --- |
| `keen.asm` | start, VBI, loading a level, main loop, input |
| `storage.inc` | disk and cartridge reading (from Keen 3) |
| `keenlogic.inc` | Keen's actions, movement, clipping and the camera |
| `swim.inc` | swimming, its clipping and camera, bubbles |
| `draw.inc` | scrolling, tiles and sprites with the blitter |
| `anim.inc` | animated tiles (milestone 2), changing tiles (milestone 3) |
| `objects.inc` | objects, items, poles, doors, switches, dying (milestone 3), shooting (milestone 4) |
| `menu.inc` | title screen and menu, only in memory while they are shown |
| `save.inc` | a part of it: saved games |
| `creatures.inc` | creatures and platforms, assembled for each level (milestone 6) |
| `scorebox.inc` | points, lives and shots (milestone 5) |
| `unlz.inc` | unpacking (after milestone 2) |
| `boot.asm`, `cart.asm` | starting from disk and cartridge (from Keen 3) |

### Timing

The original counts time at 70 Hz. An update takes two to five of its tics and
Keen's speeds change every other tic, so every update depends on the clock. The
port keeps the same clock on NTSC and PAL.

### Main memory

| Address | What |
| --- | --- |
| $0900-$6BFF | program; what switches banks must be below $4000 |
| $4000-$7FFF | 130XE banks: 1 background map, 2 foreground map, 3 bit 8 of both and the animation timers |
| $6C00-$7FFF | main memory: the info places as loaded, the objects |
| $8000-$88FF | animated tiles |
| $9000-$9FFF | VBXE window |
| $A100-$B5FF | info places, level header: size, start, tile pages, tile properties |
| $B600-$BAFF | row tables, a page with two packed tiles |

### VRAM

| Address | What |
| --- | --- |
| $00000 | display list, blitter list |
| $01000 | tile ring, 22 x 14 tiles |
| $14000, $24000 | the two screens |
| $34000- | the level's tiles, 256 bytes each |
| up to $80000 | Keen's sprites |

### Fitting the cartridge

(Replaced by packing, see below.) With one tile in a page the data would not fit an AtariMax 1 MB cartridge. Background
tiles use 16 colours, so the image holds two of them in a page, 4 bits a pixel,
and `rdtile` unpacks them while loading. Foreground tiles need a 17th value
(see-through) and stay as they are.

### Tests

`keen4ref.py` is a Python model of the original's Keen, transcribed from
Omnispeak. `test_levels.py` boots the real image in the simulator, plays at
random and compares Keen's whole state after every update, and about every
eighth screen pixel for pixel with one put together from the game files.

| Image | Levels | Updates | Mismatches | Screens | Different |
| --- | --- | --- | --- | --- | --- |
| ATR | 1-4, 14-16 | 1900 | 0 | 242 | 0 |
| CAR | 5-8, 17 | 1400 | 0 | 178 | 0 |
| CAR, starting in bank 127 | 10-13 | 1000 | 0 | 128 | 0 |

Level 9 (Miragia) was left out: its walls come and go with the tile animation,
which came with milestone 2. Not tested: a real Atari.

## Milestone 2: animated tiles

`anim.inc` follows RFL_AnimateTiles. Every animated tile number of a level has a
timer (38 at most, level 12). All its cells share it, but only those in the 21 x
14 tiles of the picture buffer change, in the map too. A cell that leaves the
picture keeps the tile it had, and catches up when it comes back. So the walls of
Miragia act as they look. Most animated cells in one picture: 63 (level 14); the
original allows 90.

- **Converter**: a level now also holds the tiles its tiles turn into, five pages
  with the frames and timers, and each cell's timer in bits 2-7 of the third plane.
- **The map is kept in VRAM**, and copied to the banks when a level starts. Play
  changes the banks only, so a death needs no disk reads.
- **$8000-$88FF** holds the frames, timers and the list of cells.
- **A bug from milestone 1**: starting the pogo stick at the very tic the standing
  action ends left a small push down, so the first bounce came too early. The
  original clears it when Keen stands, and keeps it when he runs.

Test results, all 17 levels, ATR and CAR: 0 mismatches in 2,280 updates, 0
differences in 285 screens. The model itself was compared with a test build of
Omnispeak, with a checksum of all tiles in the picture at every update: 398 random
runs, 159,325 updates, 0 differences. An update still takes about 2.3 tics, so
about 30 pictures a second, with the blitter at the speed of a real one.

## Packing

Levels and tiles are now LZ packed, and `unlz.inc` unpacks them while loading. The
disk image went from about 1 MB to about 300 KB.

## Milestone 3: items, poles, doors, switches, dying

- **Objects** (`objects.inc`): up to 96, with the same variables and actions as Keen.
  They wake up near the picture and sleep away from it, as in the original.
- **Items**: points, lives, ammunition, drops and gems, with the original's limits.
- **Poles, doors, gem holders, switches and bridges**. Changed tiles go into the
  map in the banks; the next start of the level copies the old map back.
- **Dying** costs a life. After the last one a new game starts.

Different from the original, on purpose:

- **Below the map.** In Crystalus the camera can go past the last row, where the
  original shows whatever is in memory. Here the last row is repeated.
- **Objects in one layer** are drawn from the end of the list; the original goes by
  when each came into its layer. It can only matter where two overlap.

Bugs found on the way: objects overwrote Keen's vertical movement, which moved the
camera wrongly; and, since the animation tables moved to an odd page, some
animated tiles stood still. The test now compares the list of animated tiles too.

| Image | Updates | Mismatches | Screens | Different |
| --- | --- | --- | --- | --- |
| ATR | 1700 | 0 | 221 | 0 |
| CAR, blitter at real speed | 1700 | 0 | 221 | 0 |
| CAR, starting in bank 127 | 1700 | 0 | 221 | 0 |

All 17 levels each time, with a new random place every 50 updates. Not tested: a
real Atari.

## Milestone 4: shooting

Keen shoots on the ground, in the air and on poles. Shots end at walls, but go
through the holes that poles leave in floors.

Fire and Space together shoot, as in the Keen 1-3 ports. Keen 4 has that itself as
"two-button firing", so the port follows its rules: the pogo stick waits about a
seventh of a second for the other button, or until Space is let go.

| Image | Updates | Mismatches | Screens | Different |
| --- | --- | --- | --- | --- |
| ATR | 1614 | 0 | 210 | 0 |
| CAR, blitter at real speed | 1870 | 0 | 238 | 0 |
| CAR, starting in bank 127 | 1870 | 0 | 238 | 0 |

The model was compared with a test build of Omnispeak again: 0 differences. Left
out are shots that get stuck in the wall at the map's right edge: there the
original reads past the map, and the border hides it.

## Milestone 5: score box, exit doors, idle actions

- **Exit doors.** Doors without a target are the way out of some levels: the original
  puts Keen outside the map, and its camera then ends the level. Milestone 3
  wrongly sent him back. The comparison with Omnispeak missed it, as it didn't check
  how a level ends; now it does.
- **Score box**: a sprite. Its picture is in VRAM, and only digits that change are
  copied into it.
- **Idle actions**: Keen looks up, shrugs, moons (at the four places in the Pyramid
  of the Moons where the original has it) and reads his book.

| Image | Updates | Mismatches | Screens | Different |
| --- | --- | --- | --- | --- |
| ATR | 1700 | 0 | 221 | 0 |
| CAR, blitter at real speed | 1616 | 0 | 210 | 0 |
| CAR, starting in bank 127 | 1700 | 0 | 221 | 0 |
| All three, waiting (`IDLE=1`) | 2340 | 0 | 296 | 0 |

The screens now include the score box. Model against Omnispeak: no differences
where the original stays inside the map. One was found outside it, off the screen:
a dying Keen beyond the right edge.

Room left: 6,303 bytes of main program and 708,608 bytes of cartridge.

## Milestone 6: platforms and the first creatures

- **Each level brings its own code.** The program would not hold all creatures, so a
  level's pack now has the tables of its sprites and actions, its creatures' pictures
  and their code. `tools/creatures.py` lists who needs what; `mkimage.py` writes
  `levels.inc`, which assembles `creatures.inc` once for each level with only the parts
  it needs (4.4 to 6 KB with the tables; there is room for 8 KB). Sprite and action
  numbers are a level's own, except Keen's.
- **Touching** (`collide`): first Keen with everything, then all pairs, each side by the
  rule of its action, like CK_PlayLoop. Platforms and bounders push or carry Keen.
- **Creatures**: poison slug, mad mushroom, skypest, wormmouth, bounder, lick; moving and
  falling platforms with their flames; stars over the stunned ones.
- **Difficulty**: the creatures of the easy, normal and hard game, weaker gravity and
  more ammunition in the easy one.
- **Speed**: level 16, with eight platforms, took 4.6 tics an update at first; more than 5
  would slow the game down. Now a platform that has nothing near it takes a short way, a
  foreground tile over several sprites is drawn once, and it is 3.7. The other levels
  take 2.3 to 2.8.

Memory now: program $0900 to $50FF, then the level's tables and code up to $6FFF;
more tables at $8900-$8FFF; the info places as loaded at $A500; more of the objects at
$BB00; which tiles are drawn, $0400-$05FF.

Tests. The model against Omnispeak, random play on all levels in all three
difficulties: about 950,000 updates. The only differences were where something had left
the map at the right (a dying Keen, a skypest in the outer wall): the original reads
memory there that isn't the map. The Atari game against the model, ATR and CAR: about
12,800 updates and 1,600 screens of the final version, 0 differences. Random play
found that a push has to go on from where the last platform moved, and play next to
chosen creatures (`HUNT=...`) a stunned bounder at a ceiling in the wrong picture.
Not tested: a real Atari.

## Title screen and menu

- `titles` (keen.asm) loads `title.inc` (now `menu.inc`) to LVT, where a level's code goes, so it takes
  no memory from the levels. It runs at the start and when the last life is lost.
- `mkimage.py` draws the menu as the original does (US_DrawCards): the wrist computer,
  the card's picture, marks and letters. Each card is stored with nothing and with
  everything selected; the program only copies strips from one or the other. Title and
  menu take 30 KB, packed. They load while the title is shown.
- The line at the bottom names the stick and fire instead of arrows and Enter.
- Only New Game and the three difficulties work. The others have the original's mark for
  entries that can't be used. The original goes on to a demo after the title; here the
  title stays.

Tests: title and three menu pictures against Omnispeak's own screen, with the original's
words at the bottom: every pixel is the same. `test_title.py` goes through both cards
with stick, fire and keys, starts all three difficulties and loses the last life, from
ATR and CAR. The levels again: 1,700 updates, 221 screens, 0 differences.

## Milestone 7: all creatures and the council members

- **Creatures**: eggs and birds, arachnuts, thunderclouds, berkeloids, inchworms and the
  foot, treasure eaters, mimrocks, the Dopefish and its schoolfish, sprites, mines and
  dart guns. Council members, the janitor, Lindsey and the wetsuit can be touched; their
  messages are still missing. Only the mirage is left: it belongs to the map.
- **KEEN4E.EXE decides.** Omnispeak differs from the program in a few places (treasure
  eaters, mimrocks, berkeloids, how a bird lands, an arachnut at Keen's very place); the
  port does what the program does.
- **Boxes**: birds and fish are moved as a box of a fixed size. Until such a one
  gets a new sprite, the original takes the tiles it is in from the box, not from the sprite;
  that decides when it wakes up and what it lands on.
- **Each level has shorter tables** now: only its own rules are in them. The
  fullest, level 5, has 73 bytes left.
- **Speed**: 2.3 to 3.4 tics an update, and 4.2 under water, where some fifteen
  creatures are awake at a time. (More than 5 would slow the game down.)
- Keen's own bubbles ask for their random numbers in another order than in the original.
  It can't be noticed, but the Dopefish's bubbles then drift differently.

Tests. The model against Omnispeak (with those places corrected), each creature in each
of its levels: about 1,350,000 updates. What differed had a known reason: the bubbles, and
things outside the map, where the original reads other memory. The Atari game
against the model, final version, ATR and CAR: about 22,000 updates and 2,700 screens, 0
differences. Besides random play: twelve inchworms put in one place, and
runs found with the model in which rare things happen (a stunned mimrock, darts
flying sideways), played again by the game. Not tested: a real Atari.

## Milestone 8: the map

- **The map is level 0** of the program, with a code part of its own (`map.inc`): Keen
  walking and swimming, the entrances, the flags, the flight by foot and the city in the
  desert. The image now holds 19 levels, with level 18, the rocket.
- **Done levels** are kept in `done`. When the map is loaded, their entrances go, and so do
  the tiles they blocked; they get a flag. Keen throws the flag of the level he comes from: its way is
  worked out while it flies, the original has a table.
- **The city** changes foreground tiles only: the background is the same in all its pictures
  (the converter checks that). Keen can only go in while the whole city is there, and it
  does not stay when he stands in its place.
- **Out of the water** Keen starts to walk as in KEEN4E.EXE, not as in Omnispeak.
- **Memory**: the program grew by a page (256 bytes), too much for level 5. Three of the tables that come
  with a level moved to free pages ($0800, $A000, $BF00). Level 5 now has 457 bytes left.
- A level's code is under the 130XE banks, so it can't switch them. The city did, at first, and
  the game stopped when it was to appear for the first time. The random tests didn't see it, as they
  never stayed in one place for so long.

Tests. The model against Omnispeak, final version: 357,000 updates on the map and 97,000 in
the levels, 0 differences. The Atari game against the model, ATR and CAR, 0 differences:
about 8,000 updates on the map; 3,200 in the levels; the whole cycle of the city. `test_map.py`
goes into each of the 18 levels and back, twice by foot. Title and menu as before. Not
tested: a real Atari.

## Milestone 9: messages

- **Windows**: what the council members, the princess, the janitor and Keen say, the window and
  the countdown while a level is loaded, "Try Again" and "Game Over". `mkimage.py` draws them
  from the words, font and pictures in the player's files: 61 pictures, 76 KB packed.
- **Showing one**: it is unpacked into the hidden screen, by way of the bank that holds no map, and
  the blitter copies it over the picture he sees.
- **The code** (`message.inc`) takes no memory from the levels: it is kept in VRAM and changes places
  with the first 2 KB of the level's code while it is needed (`swap`).
- **Words**: those of KEEN4E.EXE. Omnispeak's own text file differs in a few letters.
- "One moment" is left out (the next window comes at once), and "Try Again" starts the level
  from memory, without the window of the loader.
- Level 5 has 201 bytes left.

Tests. All windows in all their states, 102 pictures, against Omnispeak's own screen: the same
but for those letters. `test_message.py` shows them in the Atari game, answers the questions and
checks that the level's code is back: ATR and CAR, 0 differences. The levels again, all 19:
2,300 updates, 290 screens, 0 differences. Not tested: a real Atari.

## Milestone 10: sound and music

- **From the player's own files**: `sound.py` reads the PC speaker effects and the AdLib songs in
  AUDIO.CK4 and turns them into lists for POKEY. Which song belongs to a level is read from KEEN4E.EXE.
- **Voices**: channels 1 and 2 together play the melody, with 16 bits and 1.79 MHz, so that it is in
  tune. Channel 3 is the second voice, channel 4 the bass and the drums.
- **Effects** have 140 steps a second, more than there are frames. Channel 4 is then a timer: its IRQ
  plays the tones on channel 3, and the VBI reads them ahead from VRAM. Effects of one tone, the
  steps for example, need no timer. An effect gives way only to one as important or more.
- **Music** runs in the VBI at the original's 70 tics a second, on NTSC and PAL. The interrupts take 1.6 %
  of the time (music and effects, PAL).
- **Disk**: SIO needs POKEY, so it is quiet while the disk is read.
- **Memory**: the start-up code and the loader of the levels moved to places that are free later
  (`init.inc`, `loader.inc`), which pays for the player. Its variables are in the OS's IOCBs.
  Level 5 has 123 bytes left.
- The sounds made in the update that ends a level are not compared with Omnispeak.

Tests. Which sound when: the model against Omnispeak, about 520,000 updates on the map and in the
levels, 0 differences; every rare sound of a creature was among them. The Atari game against the
model, ATR and CAR, now with the sounds: about 6,300 updates, 0 differences, but the treasure
eater's theft and the foot of the inchworms did not happen in those. `test_sound.py`: all 52 effects (at most
1.07 steps of 1/140 s off) and the six songs, note by note. Map, messages and title as before.
Not tested: a real Atari.

## Milestone 11: the ending and the help

- **Pages**: both are texts with pictures in EGAGRAPH.CK4, and the original lays them out while it
  shows them. `textpages.py` does that now and writes a list for each page: words, parts of
  pictures, waits. `help.inc` draws from it. All 84 pages take 91 KB; as pictures they took 400.
- **The ending** comes after the words of the eighth council member, with its animations and its
  music, that of level 7. Then the title comes back; the high scores are still to do.
- **Help**: the HELP key, in the title, the menu and the game. The level's music starts again after it.
- **Memory**: the code is a part of `message.inc`, so it costs the levels nothing. What has to
  be below the 130XE banks runs in the marks for the foreground tiles ($0400). Level 5 still has 123 bytes.
- **Time**: a page takes 1.4 s from the cartridge, and 3 to 4 s from a disk at normal speed. The pointer and the arrows stay in
  memory: the blinking arrow would read the disk each second and interrupt the music.

Tests. The layout against Omnispeak's own screen: 104 pictures, all pages and all steps of the
animations, the same. `test_help.py`: every page in the Atari game, pixel by pixel, and that the
game goes on as it was. Levels, map, messages, title and sound as before. Not tested: a real Atari.

## Milestone 12: the menu in a game, saved games

- **Menu** (`menu.inc`, was `title.inc`): cards are now drawn letter by letter with the blitter, from a sheet
  in the screen that isn't shown. The pictures of whole cards needed the place where the tiles of a level are.
  Dialogs take every other dot of the menu behind them away, like the original's picture with the mask does.
- **Differences**: Quit leads to the title, as there is no DOS. The cards have what makes sense here: POKEY on
  or off, the score box. "Return to Demo" and Paddle War can't be chosen yet.
- **Memory**: it is read from the disk or cartridge when it is needed. Meanwhile the level's code waits in
  VRAM: 11 pages where the messages are kept, 12 more behind the ring and behind the first screen. The levels
  have as much left as before. Switches change one instruction (`play`, `mu_on`, `scorebox`).
- **Saved** (`save.inc`): Keen's variables, objects, timers, the places in the map, and what is different in
  the three planes of the map. 11 to 13 pages of 256 bytes, 40 are reserved for each game. To load one, its level is
  loaded as usual, then this is put over it; only then there is a picture.
- **Where**: behind the game on KEEN4.ATR, or on KEEN4-SAVE.ATR. Both have a directory that starts with
  K4SV; it is read again before anything is written. A game that is written over counts as gone until the new one is
  complete. A sum finds damaged ones.
- **Building** keeps KEEN4-SAVE.ATR, and the games on KEEN4.ATR if nothing else in it has changed.

Tests. `test_save.py`: in all 19 levels, after 130 random updates, a game is saved with the keys a player uses and
loaded in a machine that was just started, in another level. The state and the map are the same, and 90 more
updates with the same input go alike, with the same pictures; ATR once, the cartridge with two other random seeds.
Every card and dialog, pixel by pixel. No disk, another disk, changed after the name was typed, write-protected, an error
in the middle, another build, a damaged game. With the real speed of the blitter, PAL and late interrupts, too.
Levels (ATR and CAR), map, messages, title, help and sound as before. Not tested: a real Atari, a real drive.

## Milestone 13: the status window and the pause

- **Status window** (`status.inc`, a part of `message.inc`): Return. Its picture is unpacked straight into the ring, names and
  numbers are written over it with the code of the help; digits, gems and council members are letters there.
  It comes down and goes up with the original's speed, 8 lines each tic. Each step is put together in the
  hidden screen from the window and what was behind it, both kept in the ring, which is filled again afterwards.
- **Pause**: P, as there is no Pause key. The music waits and goes on where it was.
- **Time** until the window moves: 0.9 s from the cartridge, 3.5 s from a disk at normal speed.
- **Memory**: the messages' code has 14 pages now, 3 more. Level 1, the fullest, still has 13 pages of VRAM. Level 5 is as before.
- While there is no picture yet after loading, Esc, Return and P wait.
- The help drew the pound sign, which has no columns in the font, 256 wide. It was drawn from zeros, so nobody saw it.

Tests. The layout against Omnispeak's own screen: 59 pictures, 20 states, all steps down, the pause: the same, but for
the name of level 7, where Omnispeak's text file has a typo. `test_status.py`: in all 19 levels, twice with random
numbers, every step down and up, the pause, then the game and its pictures go on as in the model. CAR everywhere, ATR in
six levels; real speed of the blitter, PAL and late interrupts in three. Levels, map, messages, title, help, sound and
saved games as before. Not tested: a real Atari.

## Milestone 14: the demos

- **Recordings**: the original's four demos (what is pressed, for how many updates of 3 tics) come with the player's files.
  After 420 tics of the title the game plays them one after the other, with the same random numbers, then the title is
  back. Any key or fire: the menu. HELP: the help.
- **Code** (`demo.inc`): 1 KB with the recordings. It is loaded into the fourth 130XE bank, and goes where the level's places
  were kept for a second life, which a demo never needs. It takes the place of `input`. What starts it is in 128 bytes
  behind the places that no level uses. The program itself has grown by 2 bytes.
- **"DEMO"** is drawn with the score box's sprite: its picture is changed meanwhile, and read again afterwards.
- **Level 19**, the room with the high scores, is in the image now, but nothing goes there yet.
- HELP pressed while the title was loading had been forgotten; now it is looked at.

Tests. `test_demo.py`: all five recordings (the fifth is for the high scores), 3164 updates and 394 pictures, the same as in
the model; the model ends each of them where Omnispeak does, compared at every update. Then the four as the title starts
them, CAR, one also ATR: 0 wrong, and the score box is as before. They take 32 to 39 s in the simulator, 28 to 35 in the
original. The other tests as before. Not tested: a real Atari.

## Milestone 15: the high scores

- **Where**: level 19, as in the original: a room with an empty table, recording 5 walks through it. `scores.inc` is that level's
  own code. Names and points are written into the tile ring, so everything drawn later takes them along.
- **When**: after the last life and after the ending, first with a place for the name if there are enough points, then the
  recording, then the title; and between the second and the third demo. A game ended in the menu doesn't count.
- **The table** has a page of VRAM behind the sprites, first with the original's names (from the player's own EXE). With a
  disk for saved games in drive 1 it is also in the last page of their area, which was not in use: older disks work. It
  doesn't depend on the build. The disk is asked once, when the table is needed for the first time, and written only if it is one of ours.
- **Names**: 19 letters, or until they are 112 dots wide (the original has only the width).
- **Demos**: for the first pictures the score box could be seen in place of "DEMO". Not any more.

Tests. The table against Omnispeak's own screen, with eight entries, up to eight council members: the same, dot by dot.
`test_scores.py`: recording 5 (271 updates, 34 pictures), first and last place, typing, the disk after a new start, no disk,
another one, write-protected, Esc, fire, a name that is too long; ATR and CAR. The ending leads there, too. All other
tests as before. Not tested: a real Atari, and how long a real one waits without a drive.

## Milestone 16: Paddle War

- **The game** (`paddle.inc`, a part of `menu.inc`): the original's rules, tic by tic, up to four at once: the computer's paddle
  moves in two of three tics, the ball gets faster every tenth time Keen hits it, 21 points win. Stick or keys.
- **Saved games** take less memory now: what a map page is compared with is read where it is, in VRAM, and the disk's
  directory lies in a free page before the blitter's list. The menu's code has 24 pages, one more.
- "Return to Demo" works from the title, as there are demos now.
- A damaged saved game ends like a lost one, but its points don't count for the high scores any more.

Tests. `test_paddle.py`: points, paddles, ball, speed, random numbers and sounds after every picture against a model written from
Omnispeak's source, until somebody has won or lost; 1 in 40 pictures, and the last words, dot by dot.

## Milestone 17: the story

- **The story** scrolls by between the first and the second demo, with the song of level 12. The text becomes a strip 336 dots wide;
  each line of the screen shows one of its lines, squeezed to 40 to 320 dots.
- **How** (`story.inc`, `tools/story.py`): one list of 1510 blitter entries that never changes, except for two bytes an entry: which line, and
  which of the four strips that share the bytes of VRAM. Code for that, 12 KB of it, is written into the fourth 130XE bank first.
  A picture takes 34 ms in the simulator, 60 if the blitter does only 4.5 MB a second; the original moves on every 57 ms.
  91% of the dots of the letters are exactly the original's, the others come from the dot beside.
- **Loading**: 4 s from the cartridge, 13 from a disk at normal speed. The list is stored in columns, which pack better; the
  blitter puts them together.
- The simulator looked for zeros before the blitter's AND mask, the hardware (and Altirra) after it. Corrected; nothing else depended on it.

Tests. The strip and the sizes of all lines against Omnispeak's: the same. `test_story.py`: 37 pictures from the first to the last line,
the speed, the ways out.

## The whole game in one go

`test_game.py` goes from the title to the title: a new game, into all levels from the map, a life lost, eight council
members, the ending, a name in the high scores, the next demo. Nothing is reset in between. Each time a level or the map starts,
everything is where the model puts it. Nobody plays it, though: the test takes Keen to the doors and to the
way out. Level 14 is not needed for the ending, but it is entered, too.

## KeenBuilder

KeenBuilder builds Episode 4, too (v1.4). It works in a scratch folder, so it first takes along the images that are in the
output folder: that way the saved games on `KEEN4.ATR` and `KEEN4-SAVE.ATR` stay, as with `build.py`. The screenshots in
`screens/` come from the simulator.

## Still to do

Play it on a real Atari, or at least in Altirra: all of this has only been tested in the simulator.
