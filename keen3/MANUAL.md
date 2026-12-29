# Commander Keen 3 VBXE — Manual

*Commander Keen in Invasion of the Vorticons, Episode Three: Keen Must Die!*,
on the Atari 8-bit computers with VBXE. Version 1.0.

Earth is safe, but the Vorticons were only the slaves of someone cleverer: the
Grand Intellect. Billy Blaze, eight-year-old genius, flies to their home planet,
Vorticon VI, to find him. Everyone there has orders: Keen must die!

## What you need

- An Atari 800XL, 130XE or similar with a **VBXE** (FX core).
- **128K** of RAM with 130XE-style banking. More RAM is used too: with an
  Ultimate 1MB or another large expansion, the disk version keeps the levels in
  memory and stops reading the disk for places it has already loaded.
- NTSC or PAL. The game runs at the original's speed on both. It is tested on a
  real NTSC Atari; **PAL has only been tested in a simulator**. Where many enemies
  crowd together (levels 12 and 14) the picture can get choppy for a moment.
- One of these:
  - **The disk image, `KEEN3.ATR`** (575 KB, double-density sectors). It boots
    by itself with no DOS. It is too big for a real floppy, so use a disk drive
    emulator such as FujiNet, SIO2SD, SDrive, an SIO2PC with APE or
    RespeQt, or an Altirra virtual disk. Keep the image **writable**: saved
    games and high scores go onto the disk itself.
  - **The cartridge image, `KEEN3.CAR`/`KEEN3.BIN`** for an **AtariMax 1 MB
    (8 Mbit) Maxflash** cartridge. Saved games and high scores go into the
    cartridge's own flash. No disk is needed.

## Starting the game

**Disk:** put `KEEN3.ATR` in drive 1 and switch on. The loading screen shows
dots while the game loads.

**Cartridge, real hardware:** program `KEEN3.BIN` onto the AtariMax cart. In
Maxflash Studio, with the USB programmer, use the *Cartridge* menu's program
option and pick the 8 Mbit cartridge. Without the USB programmer, use *Tools →
Convert BIN to ATR Programming Image* (8 Mbit), boot that ATR with the cart in
the Atari, then switch off, remove the disk and boot the cart. Programming
erases the whole cartridge, including saved games.

**Cartridge, Altirra:** open `KEEN3.CAR` (the cartridge type is in the file).
To keep your saves, let Altirra save the changed cartridge image when it asks.

Cartridges that only emulate an AtariMax (some multi-carts, or a loader that
copies the image into RAM) can play the game but can't keep saves. Saving then
shows "Cartridge error! This cartridge can't be written."

## The title screen and main menu

Press a key or the fire button at the title screen to open the main menu. Move
with the joystick and pick with fire or Return:

- **New Game** — start on Vorticon VI with four Keens, the pogo stick and five shots.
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
| Return | Status screen: score, Keens, charges, keycards, Ankh time (any key to go back) |
| S | Save the game (on the world map only) |
| Q | Sound on or off |
| Esc | Quit to the title screen (asks first; your score can still reach the high scores). Also skips Mortimer's speech in the last level |

## Playing

The **map** shows Vorticon VI. Walk Keen to a level and press fire (or the
pogo button) to go in. Levels you have finished are marked done. Some levels are
gates: you can't walk past until they are done.

- **Teleporters:** stand on one and press fire to come out at another one.
- **Messie:** the lake's monster swims her rounds and rests at the seaweed. Touch
  her to climb on. To get off, push the joystick towards a landing place on the
  shore as she passes it.

In a level, find the **exit sign** and walk through the door beside it. Along
the way:

- **Points:** pick up the treats and toys. An extra Keen every 20,000 points.
- **Raygun charges:** a gun gives five shots, a single charge gives one.
- **Keycards** (yellow, red, green, blue) open the doors of the same colour.
- **The Ankh** makes Keen invulnerable for almost ten seconds; more than one add
  up. The halo around him blinks when it is about to run out. Falling out of the
  level still costs a Keen.
- **Moving platforms** carry Keen when he stands on them.

The last level has a machine instead of an exit. How to beat it is for you to
find out.

### Who you'll meet

| | |
| --- | --- |
| **Vorticon Youth** | Very fast. Knocks Keen out for a moment but doesn't kill. One shot |
| **Vorticon Grunt** | Deadly to touch. One shot |
| **Vorticon Woman** | Pushes Keen, and throws deadly fire. Five shots |
| **Meep** | Pushes Keen. Its song is deadly. One shot |
| **Vorticon Ninja** | Jumps at Keen, deadly to touch. Four shots |
| **Foob** | Harmless, and scared of Keen. A touch is too much for it |
| **Ball** | Bounces around. Harmless; Keen can ride on it |
| **Jack** | Bounces around too, but deadly. Shots don't stop it |
| **Gun turret** | Shoots again and again, and can't be destroyed |

Fire, spikes and other hazards cost a Keen, too. So does falling off the bottom of
a level.

## The ending

**Flashing pictures:** the ending has five bright flashes of the whole screen
within about two seconds, as in the original.

The closing text includes an order form from 1990. It is out of date.

## Saving

Press **S** on the world map, then a number from 1 to 9. A used slot asks
before it is overwritten. **Continue Game** in the main menu loads a slot. High
scores are saved automatically.

The disk version saves onto `KEEN3.ATR`, so the image must be writable. The
cartridge version saves into the cartridge's flash.

The game checks each level after loading it and reads it again if something went
wrong. If you see "This level could not be read correctly", switch off, clean and
reseat the cartridge (or check the disk image), and try again.

## Credits

- **Commander Keen** © 1990-1991 id Software, published by Apogee Software. This
  version runs the levels, graphics, text and sounds of Episode Three, v1.31.
  Episode Three is not shareware: build the Atari version from your own copy, and
  please don't pass the finished images on.
- **Reconstructed Keen 1-3 source code** © 2021–2026 K1n9_Duk3, GPL v2. The
  game logic of this port follows it closely.
- **Atari port** by Atari8guy, with the code written by Claude (Anthropic): AI-coded.
- The port's own code is free software under the GNU General Public License
  version 2 or later; see `COPYING` in the main folder.

Commander Keen is a trademark of id Software. This is an unofficial fan port,
not made or endorsed by id Software or Apogee.
