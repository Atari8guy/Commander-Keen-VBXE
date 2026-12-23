# Commander Keen 2 VBXE — Manual

*Commander Keen in Invasion of the Vorticons, Episode Two: The Earth Explodes*,
on the Atari 8-bit computers with VBXE. Version 1.0.1.

The Vorticon Mothership hangs above Earth, with eight Tantalus Rays aimed at
eight great cities. Billy Blaze, eight-year-old genius, has slipped on board.
Put every ray out of action before the Vorticons fire.

## What you need

- An Atari 800XL, 130XE or similar with a **VBXE** (FX core).
- **128K** of RAM with 130XE-style banking. More RAM is used too: with an
  Ultimate 1MB or another large expansion, the disk version keeps the levels in
  memory and stops reading the disk for places it has already loaded.
- NTSC or PAL. The game runs at the original's speed on both.
- One of these:
  - **The disk image, `KEEN2.ATR`** (554 KB, double-density sectors). It boots
    by itself with no DOS. It is too big for a real floppy, so use a disk drive
    emulator such as FujiNet, SIO2SD, SDrive, an SIO2PC with APE or
    RespeQt, or an Altirra virtual disk. Keep the image **writable**: saved
    games and high scores go onto the disk itself.
  - **The cartridge image, `KEEN2.CAR`/`KEEN2.BIN`** for an **AtariMax 1 MB
    (8 Mbit) Maxflash** cartridge. Saved games and high scores go into the
    cartridge's own flash. No disk is needed.

## Starting the game

**Disk:** put `KEEN2.ATR` in drive 1 and switch on. The loading screen shows
dots while the game loads.

**Cartridge, real hardware:** program `KEEN2.BIN` onto the AtariMax cart. In
Maxflash Studio, with the USB programmer, use the *Cartridge* menu's program
option and pick the 8 Mbit cartridge. Without the USB programmer, use *Tools →
Convert BIN to ATR Programming Image* (8 Mbit), boot that ATR with the cart in
the Atari, then switch off, remove the disk and boot the cart. Programming
erases the whole cartridge, including saved games.

**Cartridge, Altirra:** open `KEEN2.CAR` (the cartridge type is in the file).
To keep your saves, let Altirra save the changed cartridge image when it asks.

Cartridges that only emulate an AtariMax (some multi-carts, or a loader that
copies the image into RAM) can play the game but can't keep saves. Saving then
shows "Cartridge error! This cartridge can't be written."

## The title screen and main menu

Press a key or the fire button at the title screen to open the main menu. Move
with the joystick and pick with fire or Return:

- **New Game** — start on the Mothership with four Keens, the pogo stick and three shots.
- **Continue Game** — load one of nine saved games (1–9, Esc to go back).
- **Story** — the story of the game. The joystick or the arrow keys scroll;
  fire or Esc leaves.
- **About ID...** — the original credits.
- **High Scores** — the top seven.
- **Controls** — choose one of the three control schemes below.

## Controls

Move with the joystick in all three schemes. Choose the scheme under
**Controls** in the main menu.

| Action | 1: Fire jump, Space pogo | 2: Joystick only | 3: Joy2B+ buttons |
| --- | --- | --- | --- |
| Jump | Fire | Fire | Fire |
| Pogo stick (on/off) | Space | Up + fire | Button 2 |
| Shoot the ray gun | Fire + Space together | Down + fire | Button 3 |

Hold the jump longer to jump higher. On the pogo stick, hold jump as you land
to bounce higher.

### Keys

| Key | What it does |
| --- | --- |
| Return | Status screen: score, Keens, charges, keycards, cities saved (any key to go back) |
| S | Save the game (on the world map only) |
| Q | Sound on or off |
| Esc | Quit to the title screen (asks first; your score can still reach the high scores). Also skips the flights in the endings |

## Playing

The **map** shows the Mothership. Walk Keen to a level and press fire (or the
pogo button) to go in. Levels you have finished are marked done. Some levels are
gates: you can't walk past until they are done.

In a level, find the **exit sign** and walk through the door beside it. Along
the way:

- **Points:** pick up the treats and toys. An extra Keen every 20,000 points.
- **Raygun charges:** five shots each.
- **Keycards** (yellow, red, green, blue) open the doors of the same colour.
- **Switches** on the walls: stand in front of one and press the pogo button.
  Some make a bridge grow or shrink. Light switches turn the lights off and on;
  Vorticon Grunts and Elites don't jump in the dark.
- **Moving platforms** and **Scrubs** carry Keen when he stands on them.
- **Vorticon Elders**, held in stasis, have something to tell you.

### Saving the Earth

Eight levels hold a **Tantalus Ray**, each aimed at one city: London, Cairo,
Sydney, New York, Paris, Rome, Moscow and Washington, D.C. **Shoot the spark**
in the machine to destroy the ray and save its city. If Keen dies in that level
before he reaches the exit, the city is in danger again.

**Don't touch the ray's own switch.** It fires the ray, and the Earth explodes.
The same happens when you run out of Keens.

Save all eight cities and finish the level to see the happy ending.

### Who you'll meet

| | |
| --- | --- |
| **Scrub** | Cleans floors, walls and ceilings. Harmless; ride on it. One shot |
| **Vorticon Youth** | Very fast. Knocks Keen out for a moment but doesn't kill. One shot |
| **Vorticon Grunt** | Deadly to touch. One shot |
| **Vorticon Elite** | Deadly to touch, and it shoots. Three shots |
| **Guard Robot** | Fires bursts, deadly to touch, and can't be killed |

Fire, spikes and other hazards cost a Keen, too. So does falling off the bottom of
a level.

## Saving

Press **S** on the world map, then a number from 1 to 9. A used slot asks
before it is overwritten. **Continue Game** in the main menu loads a slot. High
scores are saved automatically.

The disk version saves onto `KEEN2.ATR`, so the image must be writable. The
cartridge version saves into the cartridge's flash.

The game checks each level after loading it and reads it again if something went
wrong. If you see "This level could not be read correctly", switch off, clean and
reseat the cartridge (or check the disk image), and try again.

## Credits

- **Commander Keen** © 1990-1991 id Software, published by Apogee Software. This
  version runs the levels, graphics, text and sounds of Episode Two, v1.31.
  Episode Two is not shareware: build the Atari version from your own copy, and
  please don't pass the finished images on.
- **Reconstructed Keen 1-3 source code** © 2021–2026 K1n9_Duk3, GPL v2. The
  game logic of this port follows it closely.
- **Atari port** by Atari8guy, with the code written by Claude (Anthropic): AI-coded.
- The port's own code is free software under the GNU General Public License
  version 2 or later; see `COPYING` in the main folder.

Commander Keen is a trademark of id Software. This is an unofficial fan port,
not made or endorsed by id Software or Apogee.
