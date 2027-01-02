"""sound.py - Keen 4's sounds and music for POKEY, from the player's own AUDIO.CK4 and KEEN4E.EXE.

Effects: those for the PC speaker, 140 steps a second. They are played on channel 3 (8 bits at 64 kHz)
with the timer of channel 4.

Music: the original plays nine AdLib channels, POKEY has four. PARTS says which of them make the
melody (channels 1 + 2 joined: 16 bits, in tune), the second voice (channel 3) and the bass (channel 4,
with the drums). The first channel in a list that sounds is the one to be heard. Times are
rounded to 1/70 s, the loudness of a note and how fast it fades come from its instrument.

VRAM, from SNDVP on: a page with 4 bytes for each effect (window address, window bank, 0 or how many
frames it lasts when it is a single tone), the effects, the song for messages; then the level's song.
Effect: value for AUDF3 (0: silence), times 1/280 s; 0 times: the end.
Song: events. Bits 0-3: melody, second voice, bass, drum follow; bits 4-7 tics to the next one (0: in
the next byte). Melody: AUDF1, AUDF2, envelope; the others: AUDF, envelope. Envelope: volume
in bits 4-7, bit 3 the buzzing bass, bits 0-2 how fast it fades (FADE). Drum: AUDF4, AUDC4.
Event 0: from the start.
"""
import math
import struct

import ck4data as ck

X_HEAD, X_DICT = 0x20DF0, 0x354F6     # in KEEN4E.EXE: where the sounds are, their Huffman tree
NSOUND, SPEAKER, MUSIC, NSONG = 52, 0, 156, 6
# the effects, as the 6502 code calls them: SN_...
NAMES = ('WALK0 WALK1 JUMP LAND SHOOT BITE BUMP POGO ITEM STUNNER CENTILIFE S11 ENTER LVLDONE NEEDCARD CEILING LEAP EXTRA GEMDOOR GEM FALL NOAMMO SQUISH DIE S24 HIT '
         'SWIMHI SWIMLO HOP STEAL TELE COUNCIL LICK THROW STATDOWN STATUP BUBBLE EXPLODE SPRITESHOT BOLT FIREBALL DART BURP FLIP FLAG FOOT SLIME PADDLE WALL CPADDLE CSCORE KSCORE').split()
WONDER = 5                                          # the song of the council members' messages
CLOCK = 63921                                       # Hz
OPS = (0, 1, 2, 8, 9, 10, 16, 17, 18)               # the AdLib's first operator of each channel; the other: + 3
FADE = (0, 1, 2, 3, 5, 8, 14, 24)                   # tics for each step down; 0: never
KICK, SNARE, HAT, TOM = (230, 0x8C), (60, 0x8A), (4, 0x84), (130, 0xAA)
# song: melody, second voice, bass: (channels, volume, octaves up); drums: {channel: sound}
PARTS = [
    (((6, 2, 5), 9, 0), ((3, 4), 6, 0), ((1,), 7, 0), {7: TOM, 8: HAT}),
    (((5, 4, 3), 9, 0), ((2,), 6, 0), ((1,), 6, 0), {6: KICK, 7: SNARE, 8: HAT}),
    (((4,), 9, 0), ((5, 2), 6, 0), ((3, 2), 7, 0), {7: TOM, 8: HAT, 1: KICK}),
    (((4, 2), 9, 0), ((3,), 6, 0), ((1,), 6, 0), {6: KICK, 7: HAT}),
    (((1,), 9, 0), ((6, 5), 7, 0), ((4,), 7, 0), {3: KICK, 2: SNARE}),
    (((1, 5), 9, 0), ((2, 3), 6, 0), ((4,), 6, 0), {6: KICK}),
]


class Audio:
    def __init__(self, files, exe):
        self.data, self.exe = files['AUDIO.CK4'], exe
        self.at = struct.unpack_from('<%dI' % (MUSIC + NSONG + 1), exe, X_HEAD)
        self.tree = list(struct.iter_unpack('<2H', exe[X_DICT:X_DICT + 1020]))

    def chunk(self, n):
        b = self.data[self.at[n]:self.at[n + 1]]
        return ck.huff(b[4:], struct.unpack_from('<I', b)[0], self.tree)

    def effect(self, n):
        """(priority, steps: the PC's divisor / 60, 0: silence)"""
        c = self.chunk(SPEAKER + n)
        size, pri = struct.unpack_from('<IH', c)
        return pri, c[6:6 + size]

    def song(self, n):
        """({channel: [(start, length, MIDI note, attenuation, fading: dB a second)]}, length), in 1/560 s"""
        c = self.chunk(MUSIC + n)
        size, = struct.unpack_from('<H', c)
        t, reg, on, notes = 0, [0] * 256, {}, {ch: [] for ch in range(9)}

        def off(ch):
            s, *x = on.pop(ch)
            notes[ch].append((s, t - s, *x))
        for r, v, d in struct.iter_unpack('<BBH', c[2:2 + size // 4 * 4]):
            if 0xB0 <= r <= 0xB8:
                ch = r - 0xB0
                if ch in on and v != reg[r]:
                    off(ch)
                if v & 32 and ch not in on:
                    o = OPS[ch] + 3
                    hz = (reg[0xA0 + ch] | (v & 3) << 8) * 49716 / 2 ** (20 - (v >> 2 & 7)) * (reg[0x20 + o] & 15 or .5)
                    d1, s1, r1 = reg[0x60 + o] & 15, reg[0x80 + o] >> 4, reg[0x80 + o] & 15
                    rate = 0 if s1 == 0 and reg[0x20 + o] & 32 else d1 if s1 >= 4 or reg[0x20 + o] & 32 else r1
                    if hz:
                        on[ch] = (t, 69 + 12 * math.log2(hz / 440), reg[0x40 + o] & 63, 1.222 * 2 ** rate if rate else 0)
            reg[r] = v
            t += d
        for ch in list(on):
            off(ch)
        return notes, t


def tone(midi, kind):
    """POKEY's value for a note; kind 0: 16 bits at 1.79 MHz, 1: 8 bits at 64 kHz, 2: the buzzing bass"""
    hz = 440 * 2 ** ((midi - 69) / 12)
    if kind == 0:
        return min(65535, round(1789773 / 2 / hz - 7))
    if kind == 1:
        while CLOCK / 2 / hz > 256:
            hz *= 2
        return round(CLOCK / 2 / hz) - 1
    n = CLOCK / 15 / hz
    return min((q for q in range(1, 257) if q % 3 and q % 5), key=lambda q: abs(math.log(q / n))) - 1


def voice(notes, channels, volume, up):
    """[(tic, note, volume, fading) or (tic, None)]: what is heard of these channels"""
    lines = []
    for ch in channels:
        base = sorted(x[3] for x in notes[ch])[len(notes[ch]) // 2]
        line = []
        for s, d, midi, att, rate in notes[ch]:
            vol = max(1, min(12, round(volume * 10 ** ((base - att) * .75 / 40))))
            step = 20 * math.log10(max(vol, 2)) / rate * 70 / vol if rate else 0     # tics until it is down by one
            fade = min(range(1, 8), key=lambda i: abs(math.log(FADE[i] / max(step, .5)))) if 0 < step < 40 else 0
            a, b = round(s / 8), max(round(s / 8) + 1, round((s + d) / 8))
            if fade:
                b = min(b, a + FADE[fade] * vol)
            line.append((a, b, midi + 12 * up, vol, fade))
        lines.append(line)
    cuts = sorted({t for line in lines for n in line for t in n[:2]})
    out, was = [], None
    for t in cuts:
        now = next((n for line in lines for n in line if n[0] <= t < n[1]), None)
        if now != was:
            if now is None:
                out.append((t, None))
            else:
                vol = now[3] - (t - now[0]) // FADE[now[4]] if now[4] else now[3]
                out.append((t, now[2], max(1, vol), now[4]))
            was = now
    return out


def song(audio, n):
    """its bytes"""
    if n >= NSONG:                                      # (the room with the high scores has none)
        return b'\xf0\0'
    notes, end = audio.song(n)
    end = round(end / 8)
    *parts, drums = PARTS[n]
    ev = {}
    low = min(x[2] for ch in parts[2][0] for x in notes[ch]) < 47.5
    for v, part in enumerate(parts):
        kind = v if v < 2 or low else 1
        for t, *x in voice(notes, *part):
            if x[0] is None:
                b = b'\0' * (3 - (v > 0))
            else:
                env = x[1] << 4 | x[2] | (8 if kind == 2 else 0)
                p = tone(x[0], kind)
                b = bytes([p & 255, p >> 8, env] if v == 0 else [p, env])
            ev.setdefault(t, {})[v] = b
    for ch, sound in drums.items():                     # (the first of them in the list is the most important)
        for s, *_ in notes[ch]:
            ev.setdefault(round(s / 8), {}).setdefault(3, bytes(sound))
    ev = {t: x for t, x in ev.items() if t < end}
    ev.setdefault(0, {})
    out, times = bytearray(), sorted(ev) + [end]
    for t, u in zip(times, times[1:]):
        flags, data, w = sum(1 << v for v in ev[t]), b''.join(ev[t][v] for v in sorted(ev[t])), u - t
        out.append(flags | min(w, 15) << 4 if w < 16 or not flags else flags)
        if w >= 16 and flags:
            out.append(min(w, 255))
        w -= min(w, 255) if w >= 16 and flags else min(w, 15)
        out += data
        while w:
            out.append(min(w, 15) << 4)
            w -= min(w, 15)
    return bytes(out) + b'\0'


def effect(audio, n):
    """(priority, frames if it is a single tone, its bytes)"""
    pri, steps = audio.effect(n)
    runs = []
    for v in steps:
        v = min(255, max(1, round(CLOCK * 60 * v / 1193182 / 2) - 1)) if v else 0
        if runs and runs[-1][0] == v and runs[-1][1] < 126:
            runs[-1][1] += 1 * 2
        else:
            runs.append([v, 2])
    if len(runs) == 1 and len(steps) < 10:
        return pri, max(1, math.ceil(len(steps) * 50 / 140)), bytes(runs[0])
    return pri, 0, b''.join(map(bytes, runs)) + b'\0\0'


def level_songs(exe):
    """the song of each level, from the program's table"""
    at = exe.find(struct.pack('<12H', 0, 4, 3, 3, 2, 2, 4, 3, 1, 1, 1, 2))
    assert at > 0
    return struct.unpack_from('<20H', exe, at)


def block(audio, vram):
    """(what every level has at VRAM address vram, priorities, where in it the song for messages is)"""
    fx = [effect(audio, n) for n in range(NSOUND)]
    head, data = bytearray(256), bytearray()
    for n, (_, frames, b) in enumerate(fx):
        at = vram + 256 + len(data)
        head[4 * n:4 * n + 4] = bytes([at & 255, 0x90 | at >> 8 & 15, 0x80 | at >> 12, frames])
        data += b
    at = 256 + len(data)
    return bytes(head + data) + song(audio, WONDER), [x[0] for x in fx], at
