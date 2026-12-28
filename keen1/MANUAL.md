# Commander Keen 1 VBXE — Manual

*Commander Keen in Invasion of the Vorticons, Episode One: Marooned on Mars*,
on the Atari 8-bit computers with VBXE. Version 1.0.1.

Billy Blaze, eight-year-old genius, has built a spaceship in his backyard and
flown it to Mars. While he was out exploring, the Vorticons stole four parts
of his ship. Find the battery, the vacuum cleaner, the joystick and the
Everclear in the Martian cities, then fly home before your parents notice.

## What you need

- An Atari 800XL, 130XE or similar with a **VBXE** (FX core).
- **128K** of RAM with 130XE-style banking. More RAM is used too: with an
  Ultimate 1MB or another large expansion, the disk version keeps the levels in
  memory and stops reading the disk for places it has already loaded.
- NTSC or PAL. The game runs at the original's speed on both.
- One of these:
  - **The disk image, `KEEN1.ATR`** (533 KB, double-density sectors). It boots
    by itself with no DOS. It is too big for a real floppy, so use a disk drive
    emulator such as FujiNet, SIO2SD, SDrive, an SIO2PC with APE or
    RespeQt, or an Altirra virtual disk. Keep the image **writable**: saved
    games and high scores go onto the disk itself.
  - **The cartridge image, `KEEN1.CAR`/`KEEN1.BIN`** for an **AtariMax 1 MB
    (8 Mbit) Maxflash** cartridge. Saved games and high scores go into the
    cartridge's own flash. No disk is needed.

## Starting the game

**Disk:** put `KEEN1.ATR` in drive 1 and switch on. The loading screen shows
dots while the game loads.

**Cartridge, real hardware:** program `KEEN1.BIN` onto the AtariMax cart. In
Maxflash Studio, with the USB programmer, use the *Cartridge* menu's program
option and pick the 8 Mbit cartridge. Without the USB programmer, use *Tools →
Convert BIN to ATR Programming Image* (8 Mbit), boot that ATR with the cart in
the Atari, then switch off, remove the disk and boot the cart. Programming
erases the whole cartridge, including saved games.

**Cartridge, Altirra:** open `KEEN1.CAR` (the cartridge type is in the file).
To keep your saves, let Altirra save the changed cartridge image when it asks.

Cartridges that only emulate an AtariMax (some multi-carts, or a loader that
copies the image into RAM) can play the game but can't keep saves. Saving then
shows "Cartridge error! This cartridge can't be written."

## The title screen and main menu

Press a key or the fire button at the title screen to open the main menu. Move
with the joystick and pick with fire or Return:

- **New Game** — start on Mars with four Keens.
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
| Return | Status screen: score, Keens, charges, keycards, ship parts (any key to go back) |
| S | Save the game (on the world map only) |
| Q | Sound on or off |
| Esc | Quit to the title screen (asks first; your score can still reach the high scores) |

## Playing

The **world map** shows the Martian landscape. Walk Keen to a city and press
fire (or the pogo button) to go in. Cities you have finished are marked done,
and the teleporters move you across the map.

In a level, find the **exit sign** and walk through the door beside it. Along
the way:

- **Points:** lollipops, soda, pizza, books and teddy bears. An extra Keen
  every 20,000 points.
- **Raygun charges:** five shots each.
- **Keycards** (yellow, red, green, blue) open the doors of the same colour.
- **The pogo stick** is in one of the cities. Once you have it, it reaches
  ledges you can't jump to.
- **Ship parts:** one each in four cities. If Keen dies in a level, he loses
  the part found there and has to get it again.
- **Yorp statues** send you a message when you walk past them.

Vorticons, Gargs, Tank Robot shots, fire and spikes cost a Keen, and so does
falling off the bottom of a level. Yorps and Butler Robots don't hurt you, but
they push you around, sometimes into trouble. Ice balls freeze Keen for a
moment. When you run out of Keens, the game is over, and a good score gets your
name in the high scores.

Finish the city with the fourth ship part and Keen flies home: the ending.

## Saving

Press **S** on the world map, then a number from 1 to 9. A used slot asks
before it is overwritten. **Continue Game** in the main menu loads a slot. High
scores are saved automatically.

The disk version saves onto `KEEN1.ATR`, so the image must be writable. The
cartridge version saves into the cartridge's flash.

## Credits

- **Commander Keen** © 1990 id Software, published by Apogee Software. This
  version runs the levels, graphics, text and sounds of the Episode One
  shareware release (v1.31).
- **Reconstructed Keen 1-3 source code** © 2021–2026 K1n9_Duk3, GPL v2. The
  game logic of this port follows it closely.
- **Atari port** by Atari8guy, with the code written by Claude (Anthropic): AI-coded.
- The port's own code is free software under the GNU General Public License
  version 2 or later; see `COPYING` in the main folder.

Commander Keen is a trademark of id Software. This is an unofficial fan port,
not made or endorsed by id Software or Apogee.
