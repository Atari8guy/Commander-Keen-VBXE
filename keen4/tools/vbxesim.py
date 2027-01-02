"""vbxesim.py - test harness: 6502 (py65) + just enough Atari OS and VBXE FX
to run KEENSCRL.XEX headless and render what the XDL would show.

Not an emulator: the blitter finishes instantly, ANTIC is absent, the OS is a
few stubs. It exists to check the program's logic (VRAM loading, blitter
lists, map patching, scrolling, XDL updates) pixel by pixel against the
level renders from Milestone 0.
"""
import os
import struct
from py65.devices.mpu6502 import MPU

FRAME_CYCLES = 29868          # NTSC: 1.79 MHz / 59.92 Hz (no ANTIC DMA)
if os.environ.get('PAL') == '1':
    FRAME_CYCLES = 35568      # PAL: 312 lines x 114
if os.environ.get('REFRESH') == '1':
    FRAME_CYCLES -= FRAME_CYCLES // 114 * 9    # memory refresh: 9 cycles a line (for timing only)
LINE_CYCLES = 114

SETVBV, SYSVBV, CIOV, DSKINV, XITVBV = 0xE45C, 0xE45F, 0xE456, 0xE453, 0xE462
RET_SENTINEL = 0xFFF0


BUSLEAK = int(os.environ.get('BUSLEAK', 0))     # n: every nth such write reaches the bank
RACELOG = __import__('os').environ.get('RACELOG')


KEYS = ('lj;\x80\x80k+*o\x80pu\x9bi-=v\x80c\x80\x80bxz4\x8036\x1b521, .n\x80m/\x81r\x80ey\x7ftwq9\x8007\x7e8<>fhd\x80\x82gsa')
SHIFTED = dict(zip(';+*-=4365217089,./<>', ':\\^_|$#&%"!\'@()' + '[]?\x7d\x9d'))


class Machine:
    def __init__(self):
        self.ram = bytearray(0x10000)
        self.u1mb = os.environ.get('U1MB') == '1'
        self.xram = bytearray(0x100000 if self.u1mb else 0x10000)     # 130XE: 4 banks of 16K; U1MB: 64
        self.no128 = os.environ.get('NO128') == '1'

        self.vram = bytearray(os.urandom(0x80000)) if os.environ.get('RANDVRAM') == '1' else bytearray(0x80000)
        self.regs = bytearray(0x20)
        self.memac_ctrl = 0
        self.memac_bank = 0
        self.palette = [[(0, 0, 0)] * 256 for _ in range(4)]
        self.csel = 0
        self.psel = 0
        self.cr = self.cg = 0
        self.cycles = 0
        self.blits = 0
        self.blit_bytes = 0
        self.blit_bcbs = 0
        self.watch, self.on_watch = -1, None
        self.out = []
        self.blit_addr = None         # next BCB while the blitter runs
        self.blit_budget = 0.0
        self.instant_blit = False
        self.bank4k = os.environ.get('BANK4K') == '1'   # MEMAC-A banks in 4K steps
        self.mpu = MPU(memory=self)
        # OS stubs: RTS everywhere we intercept
        for a in (SETVBV, SYSVBV, CIOV, DSKINV, XITVBV):
            self.ram[a] = 0x60
        self.atr = None               # disk image: list of sectors
        self.car = None               # cartridge banks (8K each)
        self.pokey_irq = os.environ.get('POKEYIRQ') != '0'
        self.irq_next, self.irq_pend, self.pokey_log = 0, False, []
        self.fbusy, self.slow_flash = {}, os.environ.get('SLOWFLASH') == '1'
        self.lose_off, self.off_count, self.off_lost = int(os.environ.get('LOSEOFF', '0')), 0, 0
        self.cart_on = False
        self.cart_bank = 0
        self.basic_on = False
        self.portb = 0xFF
        self.leaks = 0                  # window writes while an extended bank is selected
        self.consol = 7                 # START, SELECT, OPTION: not pressed
        self.sio_reads = 0
        self.sio_fail = None            # (command, sector): true if the drive reports an error
        self.os_halt = None
        self.nmi_cyc = 0
        self.nmien = 0x40
        # NMIJITTER=n: each VBI lands up to n cycles late, at random (finds races)
        import os as _os, random as _r
        self.jitter = int(_os.environ.get('NMIJITTER', '0'))
        self.jit = 0
        self.jit_frame = 0
        self.cart_back, self.back_at, self.back_n = int(_os.environ.get('CARTBACK', '0')), 0, 0
        self.jrng = _r.Random(int(_os.environ.get('NMISEED', '1')))
        self.vbi_list = False         # beam-race check for lists started in the VBI
        self.race_min = 1e9           # worst margin (scanlines) seen
        self.race_bad = 0
        self.race_lists = 0
        self.race_maxbytes = 0
        self.ram[0xD014] = 0x01 if os.environ.get('PAL') == '1' else 0x0F       # NTSC / PAL
        if os.environ.get('RANDRAM'):       # power-on junk in RAM, as on the real machine
            jr = _r.Random(int(os.environ['RANDRAM']))
            fill = (lambda n: bytes([0xFF]) * n) if os.environ['RANDRAM'] == '255' else jr.randbytes
            self.ram[0x80:0x100] = fill(0x80)
            self.ram[0x480:0xC000] = fill(0xC000 - 0x480)
            self.xram[:] = fill(len(self.xram))
        for i, c in enumerate(KEYS):  # the OS's table of the keys' letters: lower case, with SHIFT
            self.ram[0xFB51 + i], self.ram[0xFB51 + 64 + i] = ord(c), ord(SHIFTED.get(c, c.upper()))
        self.ram[0x79:0x7B] = 0x51, 0xFB
        self.ram[0x278] = 15          # stick centred
        self.ram[0x284] = 1           # trigger up
        self.ram[0x2FC] = 0xFF        # no key

    # ---- memory interface used by py65 ---------------------------------
    def _win(self, a):
        if not (self.memac_ctrl & 0x08) or not (self.memac_bank & 0x80):
            return None
        base = (self.memac_ctrl & 0xF0) << 8
        size = 0x1000 << (self.memac_ctrl & 3)
        if base <= a < base + size:
            if self.bank4k:
                # bank counts 4K steps, but the window stays aligned to its
                # size: the low bank bits are ignored (seen on real hardware)
                start = ((self.memac_bank & 0x7F) << 12) & ~(size - 1)
            else:
                start = (self.memac_bank & 0x7F) * size
            return (start + (a - base)) & 0x7FFFF
        return None

    def _xb(self):
        b = self.portb
        if not self.u1mb:
            return (b >> 2) & 3
        return ((b >> 2) & 3) | (((b >> 5) & 7) << 2) | (((b >> 1) & 1) << 5)

    def __getitem__(self, a):
        if isinstance(a, slice):
            return [self[i] for i in range(*a.indices(0x10000))]
        if 0x4000 <= a < 0x8000 or 0x9000 <= a < 0xA000:
            v = self._win(a)
            if v is not None:
                return self.vram[v]
            if 0x5000 <= a < 0x5800 and self.u1mb and not self.portb & 0x80 and self.portb & 1:
                return 0x5A                  # self-test ROM
            if a < 0x8000 and not self.portb & 0x10 and not self.no128:
                return self.xram[self._xb() * 0x4000 + a - 0x4000]
        if 0xA000 <= a < 0xC000:
            if self.cart_on:
                d = self.car[self.cart_bank][a - 0xA000]
                busy = self.fbusy.get(self.cart_bank >> 6)
                if busy and self.cycles < busy[0]:      # status: DQ7 inverted, DQ6 toggles
                    self.fbusy[self.cart_bank >> 6] = (busy[0], busy[1], busy[2] ^ 0x40)
                    return (busy[1] ^ 0x80) & 0x80 | busy[2]
                return d
            if self.basic_on and self.portb & 2 == 0 and not self.u1mb:
                return 0xA5                  # BASIC ROM, not our RAM
        if a == 0xD013:
            return 1 if self.cart_on else 0
        if a == 0xD301:
            return self.portb
        if a == 0xD01F:
            return self.consol
        if 0xD500 <= a < 0xD600:
            self._cctl(a)
            return 0xFF
        if 0xD600 <= a < 0xD800:
            if 0xD640 <= a < 0xD660:
                r = a - 0xD640
                if r == 0x00:
                    return 0x10
                if r == 0x01:
                    return 0x26
                if r == 0x13:
                    return 1 if self.blit_addr is not None else 0
                if r == 0x1E:
                    return self.memac_ctrl
                if r == 0x1F:
                    return self.memac_bank
                return 0xFF
            return 0xFF
        if a == 0xD40B:
            return (self.cycles % FRAME_CYCLES) // (2 * LINE_CYCLES)
        return self.ram[a]

    def __setitem__(self, a, v):
        if a == 0xD40E:
            self.nmien = v
        if isinstance(a, slice):
            for i, x in zip(range(*a.indices(0x10000)), v):
                self[i] = x
            return
        v &= 0xFF
        if a == self.watch:             # (tests: called when the game writes here)
            self.on_watch()
        if 0x4000 <= a < 0x8000 or 0x9000 <= a < 0xA000:
            w = self._win(a)
            if w is not None:
                self.vram[w] = v
                if a < 0x8000 and not self.portb & 0x10:
                    # the VBXE window over a selected extended bank: on the real
                    # Atari with an Ultimate 1MB the bank can take the write too
                    self.leaks += 1
                    if BUSLEAK and self.leaks % BUSLEAK == 0:
                        self.xram[self._xb() * 0x4000 + a - 0x4000] = v
                return
            if 0x5000 <= a < 0x5800 and self.u1mb and not self.portb & 0x80 and self.portb & 1:
                return
            if a < 0x8000 and not self.portb & 0x10 and not self.no128:
                self.xram[self._xb() * 0x4000 + a - 0x4000] = v
                return
        if 0xD640 <= a < 0xD660:
            self._reg(a - 0xD640, v)
            return
        if 0xA000 <= a < 0xC000 and self.cart_on:
            self._flash(a, v)           # flash commands
            return
        if 0xA000 <= a < 0xC000 and self.basic_on and self.portb & 2 == 0 and not self.u1mb:
            return                      # ROM there
        if a == 0xD301:
            self.portb = v
            return
        if a in (0xD209, 0xD20F):        # STIMER, SKCTL: write-only (reads are KBCODE, SKSTAT)
            return
        if 0xD200 <= a <= 0xD208 and self.pokey_irq:
            self.pokey_log.append((self.cycles, a, v))
        if 0xD500 <= a < 0xD600:
            self._cctl(a)
            return
        if a >= 0xC000 and a not in range(0xD000, 0xD800):
            return                      # ROM
        self.ram[a] = v

    def __len__(self):
        return 0x10000

    def _flash(self, a, v):
        """AtariMax 1 MB = two Am29F040: banks 0-63 and 64-127, 64K sectors.
        Unlock $5555/$AA, $2AAA/$55 (chip addresses), then $A0 program a byte
        or $80, unlock, $30 sector erase. Operations finish at once."""
        chip = self.cart_bank >> 6
        if self.fbusy.get(chip) and self.cycles < self.fbusy[chip][0]:
            return                          # busy: commands are ignored
        ca = (self.cart_bank & 63) * 0x2000 + (a - 0xA000)
        st = self.fstate.get(chip, 0)
        cmd = ca & 0x7FFF
        if st == 'prog':
            b = self.car[self.cart_bank]
            b[a - 0xA000] &= v
            self.flash_writes += 1
            if self.slow_flash:
                self.fbusy[chip] = (self.cycles + 18, v, 0)              # 10 us
            st = 0
        elif v == 0xF0:
            st = 0
        elif st in (0, 3) and cmd == 0x5555 and v == 0xAA:
            st = st + 1
        elif st in (1, 4) and cmd == 0x2AAA and v == 0x55:
            st = st + 1
        elif st == 2 and cmd == 0x5555 and v == 0xA0:
            st = 'prog'
        elif st == 2 and cmd == 0x5555 and v == 0x80:
            st = 3
        elif st == 5 and v == 0x30:
            first = (chip << 6) | ((ca >> 16) << 3)
            for k in range(first, first + 8):
                self.car[k][:] = b'\xff' * 0x2000
            self.flash_erases += 1
            if self.slow_flash:
                self.fbusy[chip] = (self.cycles + 2700000, 0xFF, 0)      # 1.5 s
            st = 0
        else:
            st = 0
        self.fstate[chip] = st

    def _cctl(self, a):
        """AtariMax 1 MB: $D500-$D57F select a bank, $D580-$D5FF switch off"""
        if self.car is None:
            return
        if a & 0x80:
            self.off_count += 1
            if self.lose_off and self.off_count % self.lose_off == 0 and self.cart_on:
                self.off_lost += 1              # LOSEOFF=n: every nth switch-off is lost
                return
            self.cart_on = False
        else:
            self.cart_on = True
            self.cart_bank = a & 0x7F

    def _reg(self, r, v):
        self.regs[r] = v
        if r == 0x04:
            self.csel = v
        elif r == 0x05:
            self.psel = v & 3
        elif r == 0x06:
            self.cr = v
        elif r == 0x07:
            self.cg = v
        elif r == 0x08:
            self.palette[self.psel][self.csel] = (self.cr, self.cg, v)
            self.csel = (self.csel + 1) & 0xFF
        elif r == 0x13 and v & 1:
            a = self.regs[0x10] | self.regs[0x11] << 8 | self.regs[0x12] << 16
            self.blits += 1
            self.vbi_list = (self.cycles - self.nmi_cyc) < 3000 and a == 0x003300
            if self.vbi_list:
                xa = self.regs[1] | self.regs[2] << 8 | self.regs[3] << 16
                self.vl_ov = self.vram[xa + 6] | self.vram[xa + 7] << 8 | self.vram[xa + 8] << 16
                self.vl_start = (self.cycles - self.nmi_cyc) / 114.0
                self.vl_bytes = 0
                self.vl_log = []
                self.race_lists += 1
            if self.instant_blit:
                while a is not None:
                    a = self.blit_one(a)
            else:
                self.blit_addr = a
                self.blit_budget = 0.0
        elif r == 0x1E:
            self.memac_ctrl = v
        elif r == 0x1F:
            self.memac_bank = v

    # ---- blitter -----------------------------------------------------------
    # FX manual: copy 6.75 MB/s at 14.32 MHz; CPU 1.79 MHz -> 3.77 bytes per
    # CPU cycle. Each BCB also costs its 21-byte fetch.
    BYTES_PER_CYCLE = float(__import__("os").environ.get("BLITMBS", "6.75")) * 1e6 / 1.7898e6

    def blit_tick(self, cyc):
        self.blit_budget += cyc * self.BYTES_PER_CYCLE
        while self.blit_addr is not None:
            b = self.vram[self.blit_addr:self.blit_addr + 21]
            cost = ((b[12] | b[13] << 8) + 1) * (b[14] + 1) + 21
            if self.blit_budget < cost:
                return
            self.blit_budget -= cost
            self.blit_addr = self.blit_one(self.blit_addr)

    def blit_one(self, addr):
        """Run the BCB at addr; return the next BCB's address or None."""
        vr = self.vram
        if True:
            b = vr[addr:addr + 21]
            src = b[0] | b[1] << 8 | b[2] << 16
            sy = struct.unpack('<h', bytes(b[3:5]))[0]
            sx = struct.unpack('<b', bytes(b[5:6]))[0]
            dst = b[6] | b[7] << 8 | b[8] << 16
            dy = struct.unpack('<h', bytes(b[9:11]))[0]
            dx = struct.unpack('<b', bytes(b[11:12]))[0]
            w = (b[12] | b[13] << 8) + 1
            h = b[14] + 1
            andm, xorm, ctrl = b[15], b[16], b[20]
            mode = ctrl & 7
            for y in range(h):
                s = src + y * sy
                d = dst + y * dy
                if sx == 1 and dx == 1 and mode == 0 and andm == 0xFF and xorm == 0:
                    vr[d:d + w] = vr[s:s + w]
                else:
                    for x in range(w):
                        p = vr[(s + x * sx) & 0x7FFFF]
                        p = (p & andm) ^ xorm
                        if mode == 1 and p == 0:
                            continue
                        a_ = (d + x * dx) & 0x7FFFF
                        if mode == 3:
                            p |= vr[a_]
                        elif mode == 4:
                            assert p, 'AND with a zero source'
                            p &= vr[a_]
                        else:
                            assert mode in (0, 1), 'blitter mode %d' % mode
                        vr[a_] = p
            self.blit_bytes += w * h
            self.blit_bcbs += 1
            if self.vbi_list:
                # real hardware: ~4.56 MB/s (75 KB in 260 lines, measured);
                # the VBI runs at line 248, the playfield starts at line 24
                self.vl_bytes += w * h + 21
                if RACELOG:
                    self.vl_log.append((src >> 8, dst - self.vl_ov, w, h, self.vl_bytes))
                self.race_maxbytes = max(self.race_maxbytes, self.vl_bytes)
                done = self.vl_start + self.vl_bytes / 4.56e6 / 63.556e-6
                rel = dst - self.vl_ov
                y, x = rel // 336, rel % 336
                if x < 320 and y + h > 0 and y < 200:
                    deadline = (262 - 248) + 24 + max(y, 0)
                    margin = deadline - done
                    self.race_min = min(self.race_min, margin)
                    if margin < 0:
                        self.race_bad += 1
                        if RACELOG:            # what came too late: source kind, place, how late
                            kind = ('tile' if 0x10000 <= src < 0x37000 else 'sprite' if src < 0x48200
                                    else 'mask' if src < 0x49600 else 'other')
                            print('   LATE %s src %05X at %d,%d %dx%d margin %.1f after %d bytes'
                                  % (kind, src, x, y, w, h, margin, self.vl_bytes), 'list so far:',
                                  [(hex(a), d // 336, d % 336, w_, h_) for a, d, w_, h_, _ in self.vl_log])
            if not ctrl & 8:
                return None
            return addr + 21

    # ---- CPU -----------------------------------------------------------------
    def _push(self, v):
        m = self.mpu
        self.ram[0x100 + m.sp] = v & 0xFF
        m.sp = (m.sp - 1) & 0xFF

    def _pull(self):
        m = self.mpu
        m.sp = (m.sp + 1) & 0xFF
        return self.ram[0x100 + m.sp]

    def _rts(self):
        lo = self._pull()
        hi = self._pull()
        self.mpu.pc = ((hi << 8 | lo) + 1) & 0xFFFF

    def _hook(self):
        m = self.mpu
        pc = m.pc
        if pc == SETVBV:
            if m.a == 6:
                self.ram[0x222], self.ram[0x223] = m.y, m.x
            elif m.a == 7:
                self.ram[0x224], self.ram[0x225] = m.y, m.x
            self._rts()
            return True
        if pc == DSKINV:
            sec = self.ram[0x30A] | self.ram[0x30B] << 8
            buf = self.ram[0x304] | self.ram[0x305] << 8
            cmd = self.ram[0x302]
            if self.sio_fail and self.sio_fail(cmd, sec):       # no disk, write-protected, ...
                self.ram[0x303] = m.y = 138
                m.p |= 0x80
                self._rts()
                return True
            if self.atr is None:              # cartridge: a blank DD disk in drive 1
                self.atr = [bytes(128)] * 3 + [bytes(256)] * 717
            if cmd == 0x53:                   # status: double density
                self.ram[0x2EA:0x2EE] = bytes([0x20, 0xFF, 0xE0, 0])
                data = b''
            elif cmd in (0x57, 0x50):         # write
                n = len(self.atr[sec - 1])
                self.atr[sec - 1] = bytes(self.ram[buf + k] for k in range(n))
                self.sio_writes = getattr(self, 'sio_writes', 0) + 1
                data = b''
            else:
                data = self.atr[sec - 1]
            for k, b in enumerate(data):
                self[buf + k] = b
            self.sio_reads += 1
            self.cycles += 800 * len(data)        # ~19200 baud
            self.ram[0x303] = 1
            m.y = 1
            m.p &= ~0x80
            self._rts()
            return True
        if pc == XITVBV:
            m.y = self._pull()
            m.x = self._pull()
            m.a = self._pull()
            m.p = self._pull() | 0x20
            lo = self._pull()
            hi = self._pull()
            m.pc = hi << 8 | lo
            return True
        if pc == SYSVBV:
            # XL OS stage 1 halts when the cartridge seems to have gone
            if self.car is not None and self.ram[0x3FA] != (1 if self.cart_on else 0) and self.os_halt is None:
                self.os_halt = 'TRIG3 != GINTLK at cycle %d (pc $%04X)' % (self.cycles, self.ram[0x100 + ((m.sp + 5) & 0xFF)] | self.ram[0x100 + ((m.sp + 6) & 0xFF)] << 8)
            # OS stage 1: clock, then restore registers and return from NMI
            for a in (0x14, 0x13, 0x12):
                self.ram[a] = (self.ram[a] + 1) & 0xFF
                if self.ram[a]:
                    break
            m.y = self._pull()
            m.x = self._pull()
            m.a = self._pull()
            m.p = self._pull() | 0x20
            lo = self._pull()
            hi = self._pull()
            m.pc = hi << 8 | lo
            return True
        if pc == CIOV:
            ba = self.ram[0x344] | self.ram[0x345] << 8
            n = self.ram[0x348] | self.ram[0x349] << 8
            self.out.append(bytes(self.ram[ba:ba + n]))
            m.y = 1
            self._rts()
            return True
        return False

    def nmi(self):
        if not self.nmien & 0x40:         # the game switched the VBI off (NMIEN)
            return
        self.nmi_cyc = self.cycles
        if self.cart_back and self.car is not None and self.jrng.random() < 1 / self.cart_back:
            self.back_at = self.cycles + self.jrng.randrange(28000)
        m = self.mpu
        self._push(m.pc >> 8)
        self._push(m.pc & 0xFF)
        self._push(m.p & ~0x10)
        self._push(m.a)
        self._push(m.x)
        self._push(m.y)
        m.p |= 0x04
        m.pc = self.ram[0x222] | self.ram[0x223] << 8

    def step(self):
        if self._hook():
            return
        before = self.mpu.processorCycles
        frame_before = self.cycles // FRAME_CYCLES
        self.mpu.step()
        cyc = self.mpu.processorCycles - before
        if self.back_at and self.cycles >= self.back_at:
            self.back_at = 0
            if not self.cart_on:              # CARTBACK=n: about every n frames the
                self.cart_on = True           # cartridge is suddenly back (a guess at
                self.back_n += 1              # what a real one might do)
        self.cycles += cyc
        if self.blit_addr is not None:
            self.blit_tick(cyc)
        if self.jitter:
            # one VBI per frame, never a second one for the same frame
            f = (self.cycles - self.jit) // FRAME_CYCLES
            if f > self.jit_frame and (self.ram[0x222] | self.ram[0x223]):
                self.jit_frame = self.cycles // FRAME_CYCLES
                self.nmi()
                self.jit = self.jrng.randrange(self.jitter)
        elif self.cycles // FRAME_CYCLES != frame_before and (self.ram[0x222] | self.ram[0x223]):
            self.nmi()
        if self.pokey_irq:                # POKEY timer 4, 64 kHz (sound)
            if self.cycles >= self.irq_next:
                self.irq_pend = True
                self.irq_next = self.cycles + 28 * (self.ram[0xD206] + 1)
            if self.irq_pend and not (self.mpu.p & 0x04) and (self.ram[0x10] & 4):
                self.irq_pend = False
                m = self.mpu                  # like the OS: push A, JMP (VTIMR4)
                self._push(m.pc >> 8)
                self._push(m.pc & 0xFF)
                self._push(m.p & ~0x10)
                self._push(m.a)
                m.p |= 0x04
                m.pc = self.ram[0x214] | self.ram[0x215] << 8

    def call(self, addr, limit=50_000_000):
        """JSR addr and run until it returns."""
        self._push((RET_SENTINEL - 1) >> 8)
        self._push((RET_SENTINEL - 1) & 0xFF)
        self.mpu.pc = addr
        n = 0
        while self.mpu.pc != RET_SENTINEL:
            self.step()
            n += 1
            if n > limit:
                raise RuntimeError('call $%04X did not return (pc=$%04X)' % (addr, self.mpu.pc))

    def run_frames(self, frames):
        end = (self.cycles // FRAME_CYCLES + frames) * FRAME_CYCLES
        while self.cycles < end:
            self.step()

    # ---- boot ------------------------------------------------------------------
    def boot_atr(self, data):
        """Boot a double-density ATR like the OS: sectors 1-3 (128 bytes) to the
        address in the boot header, then JSR to it + 6."""
        assert data[0:2] == b'\x96\x02'
        ssz = data[4] | data[5] << 8
        body = data[16:]
        self.atr = [body[0:128], body[128:256], body[256:384]]
        self.atr += [body[i:i + ssz] for i in range(384, len(body), ssz)]
        self.basic_on = True              # OPTION not held
        self.portb = 0xFD                 # BASIC on (bit 1 = 0), OS ROM on
        boot = b''.join(self.atr[0:3])
        load = boot[2] | boot[3] << 8
        for k, b in enumerate(boot):
            self[load + k] = b
        self.ram[0x222], self.ram[0x223] = SYSVBV & 255, SYSVBV >> 8
        self._push((RET_SENTINEL - 1) >> 8)
        self._push((RET_SENTINEL - 1) & 0xFF)
        self.mpu.pc = load + 6

    def boot_car(self, data, start_bank=0):
        """Insert an AtariMax 1 MB CAR and start it like the OS: JSR (CARTAD),
        then JMP (CARTCS). start_bank 0 (new) or 127 (old cartridges)."""
        assert data[0:4] == b'CART'
        rom = data[16:]
        self.car = [bytearray(rom[i:i + 0x2000]) for i in range(0, len(rom), 0x2000)]
        self.fstate, self.flash_writes, self.flash_erases = {}, 0, 0
        self.cart_on = True
        self.cart_bank = start_bank
        self.ram[0x3FA] = 1               # GINTLK: cartridge present at power-up
        self.portb = 0xFF
        self.ram[0x222], self.ram[0x223] = SYSVBV & 255, SYSVBV >> 8
        b = self.car[start_bank]
        self.call(b[0x1FFE] | b[0x1FFF] << 8)
        self._push((RET_SENTINEL - 1) >> 8)
        self._push((RET_SENTINEL - 1) & 0xFF)
        self.mpu.pc = b[0x1FFA] | b[0x1FFB] << 8

    # ---- XEX ----------------------------------------------------------------
    def load_xex(self, data):
        i = 0
        run = None
        while i < len(data):
            start, end = struct.unpack_from('<HH', data, i)
            if start == 0xFFFF:
                i += 2
                continue
            i += 4
            n = end - start + 1
            self.ram[0x2E2] = self.ram[0x2E3] = 0
            for k in range(n):
                a = start + k
                if a in (0x2E0, 0x2E1, 0x2E2, 0x2E3):
                    self.ram[a] = data[i + k]
                else:
                    self[a] = data[i + k]
            i += n
            init = self.ram[0x2E2] | self.ram[0x2E3] << 8
            if start <= 0x2E2 <= end and init:
                self.call(init)
            if start <= 0x2E0 <= end:
                run = self.ram[0x2E0] | self.ram[0x2E1] << 8
        return run

    # ---- display -------------------------------------------------------------
    def render(self):
        """Return (width, lines, rgb bytes) of the overlay as the XDL shows it."""
        xa = self.regs[1] | self.regs[2] << 8 | self.regs[3] << 16
        vr = self.vram
        rows = []
        ov_on = False
        addr = step = 0
        pal = self.palette[1]
        while True:
            c = vr[xa] | vr[xa + 1] << 8
            xa += 2
            rep = 1
            if c & 0x0020:
                rep = vr[xa] + 1
                xa += 1
            if c & 0x0040:
                addr = vr[xa] | vr[xa + 1] << 8 | vr[xa + 2] << 16
                step = vr[xa + 3] | vr[xa + 4] << 8
                xa += 5
            if c & 0x0080:
                xa += 2
            if c & 0x0100:
                xa += 1
            if c & 0x0200:
                xa += 5
            if c & 0x0400:
                xa += 4
            if c & 0x0800:
                xa += 2
            if c & 0x0004:
                ov_on = False
            if c & 0x0002:
                ov_on = True
            for _ in range(rep):
                if ov_on:
                    rows.append(bytes(vr[addr:addr + 320]))
                    addr += step
                else:
                    rows.append(bytes(320))
            if c & 0x8000:
                break
        rgb = bytearray()
        for r in rows:
            for p in r:
                rgb += bytes(pal[p])
        return 320, len(rows), bytes(rgb)
