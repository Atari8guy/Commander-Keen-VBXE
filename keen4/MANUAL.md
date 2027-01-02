# Commander Keen 4 VBXE — Manual

*Commander Keen in Goodbye, Galaxy!, Episode Four: Secret of the Oracle*, on the
Atari 8-bit computers with VBXE.

## What you need

- An Atari 800XL, 130XE or similar with a **VBXE** (FX core).
- **128K** of RAM with 130XE-style banking.
- NTSC or PAL. Both have only been tested in a simulator.
- One of these:
  - **The disk image, `KEEN4.ATR`** (about 860 KB, double-density sectors). It
    boots by itself with no DOS. Use a disk drive emulator or an Altirra virtual
    disk; it is too big for a real floppy.
  - **The cartridge image, `KEEN4.CAR`/`KEEN4.BIN`** for an **AtariMax 1 MB
    (8 Mbit) Maxflash** cartridge. To save games you also need a disk drive (or an
    emulator of one) with the disk **`KEEN4-SAVE.ATR`**. It has 180 KB, so a real
    double-density floppy will do.

## Controls

| | |
| --- | --- |
| Joystick on the map | walk, in eight directions; fire or Space at a level: go in |
| Joystick left, right | walk |
| Fire | jump; hold it to jump higher |
| Space | pogo stick on and off; hold fire to bounce higher |
| Fire and Space together | shoot; with the joystick up, or down in the air or on a pole, that way |
| Joystick up, down | look up and down; climb a pole |
| Joystick up at a door, switch or gem holder | go in, switch it, put the gem in |
| Fire on a pole | jump off |
| Down and fire | jump down through a thin platform |
| Towards an edge while falling | hold on to it; then up or towards it to climb, down or away to let go |

Under water (level 17) the joystick swims, and fire gives a stronger kick.

You start with five shots; ammunition in the levels gives five more.

The box in the corner shows your points, lives and shots.

Shots stun poison slugs, wormmouths (while they look up), bounders and licks. Mad
mushrooms don't mind them, skypests are only pushed away; a resting skypest can be squashed
with the pogo stick. Bounders don't hurt: they push you, and you can ride on them,
also when they are stunned.

Birds (they hatch when an egg is touched or shot) and arachnuts are only stunned for a
while. Treasure eaters steal the things you could collect. Mimrocks look like rocks and come closer
when you look away. Thunderclouds wake up when they are touched. Berkeloids, mines, darts,
sprites and the Dopefish can't be shot. Twelve inchworms in one place turn into
something that helps.

A council member ends the level, and so do the foot and the wetsuit. Any key
or fire closes a message.

Any key or fire leaves the title screen. If nobody does, the game shows its four demos after 6 seconds, and the
story between the first two; any key or fire ends them, too. Return to Demo goes back there. In the menu, the joystick or the arrow
keys (without Control, too) move, fire or Return selects, Esc goes back; a letter
goes to the entry that starts with it. Entries with an x can't be used now.
New Game asks for the difficulty.

**Return** in a game shows the status window: where you are, points, the points for the next life, council members,
gems, ammunition, lives, drops and the wetsuit. It takes about a second with the cartridge and 3 to 4 from a disk at normal
speed. **P** is the pause (the PC's Pause key). Any key or fire goes on.

**Esc** in a game opens the menu, too, and the game waits. Return to Game goes on; End Game and Quit
lead to the title, after a question. Configure switches the sound effects, the music and the score box off and on.

## Paddle War

**Paddle War** in the menu is a game of its own against the computer: joystick or arrow keys left and right, the lower paddle
is yours. Where the ball hits the paddle decides where it goes; it gets faster. 21 points win. Esc gives up. A game you are in
waits meanwhile.

## High scores

With more than 10000 points a game that is over gets you into the table. Type your name and press Return or fire;
Esc leaves the place without a name. The little figures are the council members you rescued. The table is also
shown between the demos. With a disk for saved games in drive 1 it is kept there, otherwise until you switch off.
Without a disk or a drive the game waits a moment and goes on. End Game and Quit in the menu don't count.

## Saved games

**Save Game** has six places. Choose one, type a name and press Return; fire does that, too, and without
a name the game is called Untitled. Esc gives up. Everything is saved: you go on just where you were, in
the middle of a level. **Load Game** works from the title as well.

- **Started from the disk**: games are saved on `KEEN4.ATR`. The image must not be write-protected.
- **Started from the cartridge**: put `KEEN4-SAVE.ATR` in drive 1 before you choose Save Game or Load Game.
  While a game is being loaded, the disk has to stay in.
- Nothing is ever written to a disk that isn't made for this; the game says NO SAVE DISK IN DRIVE 1.
- Opening the menu in a game takes about 2 seconds with the cartridge, and about 10 from a disk at normal speed.

**Warning:** a game can only be loaded with the build that saved it; any other says FROM ANOTHER VERSION.
A new version of `KEEN4.ATR` also comes without the games and high scores on the old one. Before you build or
copy a new version over it, keep a copy of the old `KEEN4.ATR` (or of the cartridge image and
`KEEN4-SAVE.ATR`) until you have finished those games.

The **HELP** key (F1 in the original) opens the help, in the menu and in the game: the joystick or
the arrow keys choose a topic and turn the pages, fire or Return goes on, Esc goes back. The
pages are those of the original, so they describe the PC's keys and the 1991 order form.

The game starts on the map. Walk to a place and press fire to go in. Leave a level at
its side, or through its exit door, to get back to the map: the level has a flag then
and can't be entered again, and what it blocked is open. Without the wetsuit Keen turns
back at the water. One level is in a city in the desert that comes and goes: walk up to it
while it appears, and go in when all of it is there.

Touching something deadly or falling out of the level costs a life. Then choose with the
joystick and fire: try again, or back to the map (Esc does that, too). You have three lives, and get another at 20,000 points, 40,000, 80,000 and
so on; without any left, the title screen comes back.

With all eight council members free, the ending is shown; fire or a key turns its pages.

## Sound

The effects are those of the PC speaker, and the music is the original's, arranged for
POKEY's voices. While an effect plays, the melody goes on; the other voices may wait.
From the disk, it is quiet while the drive is read. Sound and music can be switched off in the menu
(Configure); they are on again when the computer is.

## Test build

`build.py --test` adds these keys: **N** next level, **B** one level back (the map comes before level 1),
**R** start the level again.
