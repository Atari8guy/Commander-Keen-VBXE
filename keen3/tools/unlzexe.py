"""unlzexe.py - decompress an LZEXE 0.91 ("LZ91") executable's load image.

Only the load image is rebuilt (the bytes the original EXE would have had
after its header); relocations are not needed to read data tables from it.
"""
import struct


def unlz91(exe: bytes) -> bytes:
    assert exe[0x1C:0x20] == b'LZ91', 'not an LZEXE 0.91 file'
    hdr_paras = struct.unpack_from('<H', exe, 8)[0]
    pos = hdr_paras * 16
    out = bytearray()
    bitbuf = 0
    bits = 0

    def word():
        nonlocal pos
        w = struct.unpack_from('<H', exe, pos)[0]
        pos += 2
        return w

    def byte():
        nonlocal pos
        b = exe[pos]
        pos += 1
        return b

    bitbuf = word()
    bits = 16

    def bit():
        nonlocal bitbuf, bits
        b = bitbuf & 1
        bitbuf >>= 1
        bits -= 1
        if bits == 0:
            bitbuf = word()
            bits = 16
        return b

    while True:
        if bit():
            out.append(byte())
            continue
        if not bit():
            length = (bit() << 1 | bit()) + 2
            span = byte() - 0x100
        else:
            lo = byte()
            hi = byte()
            span = lo | ((hi & 0xF8) << 5) | 0xE000
            span -= 0x10000
            length = hi & 7
            if length == 0:
                length = byte()
                if length == 0:
                    break
                if length == 1:
                    continue
                length += 1
            else:
                length += 2
        for _ in range(length):
            out.append(out[span])
    return bytes(out)


if __name__ == '__main__':
    import sys
    img = unlz91(open(sys.argv[1], 'rb').read())
    open(sys.argv[2], 'wb').write(img)
    print('%d bytes' % len(img))
