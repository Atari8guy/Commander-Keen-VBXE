#!/usr/bin/env python3
"""
test_sound.py <Keen 4 folder> <build folder> atr|car|car127 <part...>

What POKEY gets from the real image in the simulator, next to the player's own AUDIO.CK4.
Parts: effects (all 52: each tone and when it comes), a number 0-18 (that level's song),
wonder (the song for the messages), play (music, effects and the timer together).
"""
import os
import sys

ARGS, PARTS = sys.argv[1:4], sys.argv[4:]
sys.argv = ['test_levels.py'] + ARGS + ['1', '1', '1']
import sound                                        # noqa: E402
import test_levels as t                             # noqa: E402

lab, bad = t.lab, 0
HZ = 1773447                                        # the simulator's clock (PAL)
AUDIO = sound.Audio(t.ck.read_keen4(ARGS[0]), t.K.exe)


def check(what, ok):
    global bad
    bad += not ok
    print('%-46s %s' % (what, 'ok' if ok else 'WRONG'), flush=True)


def spin(g, frames):
    """the game stands still, only the interrupts run"""
    g.run_frames(frames)


def still(g):
    g.ram[0x0600:0x0603] = bytes([0x4C, 0, 6])      # JMP *
    g.mpu.pc = 0x0600


def effects(g):
    g.call(lab['muoff'])
    still(g)
    worst = 0
    for n, name in enumerate(sound.NAMES):
        pri, steps = AUDIO.effect(n)
        spin(g, 2)
        g.pokey_log.clear()
        g.ram[lab['sreq']] = n + 1
        g.ram[lab['curpri']] = pri
        frames = 0
        while (g.b('fxon') or g.b('frun') or g.b('sreq')) and frames < 200:
            spin(g, 1)
            frames += 1
        f, tones = 0, []                            # (when, AUDF3; 0: silence)
        for when, a, v in g.pokey_log:
            if a == 0xD204:
                f = v
            elif a == 0xD205:
                v = f if v else 0
                if (tones[-1][1] if tones else 0) != v:
                    tones.append((when, v))
        want, was = [], 0
        for i, v in enumerate(list(steps) + [0]):
            v = min(255, round(sound.CLOCK * 60 * v / 1193182 / 2) - 1) if v else 0
            if v != was:
                want.append((i, v))
                was = v
        ok = [v for _, v in tones] == [v for _, v in want] and frames < 200
        late = 0
        if ok and tones:
            late = max(abs((b - tones[0][0]) * 140 / HZ - (i - want[0][0])) for (b, _), (i, _) in zip(tones, want))
            single = len(set(steps)) == 1 and len(steps) < 10
            ok = late < (2.5 if single else 1 + len(steps) * .01)
            worst = max(worst, 0 if single else late)
        if not ok:
            print('  ', tones, want, frames, len(steps))
        check('%s: %d tones, %.1f steps off' % (name, len(tones), late), ok)
    print('  at most %.2f steps of 1/140 s off' % worst)


def music(g, song, what):
    """tic by tic: the three voices as voice() gives them, the drums"""
    notes, end = AUDIO.song(song)
    end = round(end / 8)
    *parts, drums = sound.PARTS[song]
    low = min(x[2] for ch in parts[2][0] for x in notes[ch]) < 47.5
    starts = [{s: x for s, *x in sound.voice(notes, *p) if s < end} for p in parts]
    hits = {}
    for ch, snd in drums.items():
        for s, *_ in notes[ch]:
            hits.setdefault(round(s / 8), snd)
    wrong, count, now = 0, 0, [(0, 0)] * 3
    g.ram[0x222] = g.ram[0x223] = 0                 # (no VBI: mtic is a part of it)
    for tic in range(end + 200):                    # (and from the start again)
        before = wrong
        g.call(lab['mtic'])
        k = tic % end
        for v in range(3):
            if k in starts[v]:
                x = starts[v][k]
                count += 1
                if x[0] is None:
                    wrong += g.b('mvv', v) != 0
                    now[v] = None
                else:
                    p = sound.tone(x[0], v if v < 2 or low else 1)
                    have = g.b('mvf', v) | (g.b('m_hi') << 8 if v == 0 else 0)
                    wrong += (have, g.b('mvv', v)) != (p, x[1])
                    now[v] = tic, x[1], sound.FADE[x[2]]
            elif now[v] and now[v][1]:              # it fades
                s, vol, d = now[v]
                wrong += g.b('mvv', v) != (max(0, vol - (tic - s) // d) if d else vol)
        if k in hits:
            count += 1
            f, c = hits[k]
            wrong += (g.b('mpf'), g.b('mpc') | g.b('mpv')) != (f, c)
        if wrong > before and wrong < 9:
            print('   tic', tic, now, [s.get(k) for s in starts], [g.b('mvf', i) for i in range(3)], [g.b('mvv', i) for i in range(3)], hits.get(k), g.b('mpv'))
    check('%s: song %d, %d tics, %d notes' % (what, song, end, count), not wrong)
    if wrong:
        print('   %d wrong' % wrong)


def together(g):
    """the real thing: what the voices should be is in POKEY after each frame, an effect takes two channels and gives them back"""
    still(g)
    wrong, seen = 0, set()
    for f in range(300):
        if f % 50 == 20:
            g.ram[lab['sreq']], g.ram[lab['curpri']] = 1 + (0, 2, 7, 12, 45, 1)[f // 50], 99
        spin(g, 1)
        for _ in range(4000):                       # (the VBI is over)
            g.step()
            if g.mpu.pc == 0x0600:
                break
        p = [g.ram[0xD200 + i] for i in range(9)]
        vol = lambda v: 0xA0 | g.b('mvv', v) if g.b('mvv', v) else 0
        fx, one = g.b('fxon'), g.b('frun')
        wrong += p[8] != 0x50 or p[1] or (p[0], p[2], p[3]) != (g.b('mvf'), g.b('m_hi'), vol(0))
        if not fx and not one:
            wrong += (p[4], p[5]) != (g.b('mvf', 1), vol(1)) or bool(g.ram[0x10] & 4)
        if fx == 1:
            wrong += p[6] != 226 or p[7] or not g.ram[0x10] & 4
        seen.add((bool(fx), bool(one)))
    check('music and effects together', not wrong and len(seen) == 3)
    t0 = g.cycles
    n = [0, 0]
    for _ in range(400000):                         # how long the interrupts take
        before, pc = g.cycles, g.mpu.pc
        g.step()
        n[pc != 0x0600] += g.cycles - before
        if g.cycles - t0 > HZ:
            break
    print('  the interrupts take %.1f %% of the time' % (100 * n[1] / sum(n)))


for part in PARTS:
    g = t.Game(int(part) if part.isdigit() else 2)
    if part == 'effects':
        effects(g)
    elif part == 'play':
        together(g)
    else:
        g.call(lab['muoff'])
        if part == 'wonder':
            g.ram[0x0600:0x0609] = bytes([0xA9, lab['wondlo'], 0xA2, lab['wondhi'], 0xA0, lab['wondbk'], 0x4C, lab['mustart'] & 255, lab['mustart'] >> 8])
            g.call(0x0600)
            music(g, sound.WONDER, 'messages')
        else:
            g.call(lab['mulevel'])
            music(g, sound.level_songs(t.K.exe)[int(part)], 'level ' + part)
print('%d wrong' % bad)
sys.exit(bad > 0)
