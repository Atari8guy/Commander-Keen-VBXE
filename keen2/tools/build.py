#!/usr/bin/env python3
"""Commander Keen 2 VBXE - build the Atari disk and cartridge images.

    python tools/build.py <Keen 2 folder or .zip> [--test] [--force]

<Keen 2 folder or .zip> is the Commander Keen 2 v1.31 episode,
either unpacked or as a zip (the files may sit in a subfolder,
in any letter case). The result, in build/ (build_t/ with --test):

    KEEN2.ATR   self-booting disk (VBXE, 128K)
    KEEN2.CAR   AtariMax 1 MB cartridge image, for emulators
    KEEN2.BIN   the same cartridge as a raw image, for programming a real cart

--test   adds the developer keys (level select, warps) used by tools/test_*.py
--force  builds from files that don't match v1.31 (not supported)

Needs Python 3 and the MADS assembler (mads on the PATH, in tools/, or
MADS=<path>). On Windows, KeenBuilder (../keenbuilder) does the same with a
window, for Episodes 1 and 2.
"""
import io, os, shutil, subprocess, sys, tempfile
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

sys.path.insert(0, os.path.join(ROOT, 'tools'))
import ck2data                                      # noqa: E402

OUTPUTS = ('KEEN2.ATR', 'KEEN2.CAR', 'KEEN2.BIN')


class BuildError(Exception):
    pass


def check_keen(src):
    """(files, names that don't match v1.31)."""
    try:
        found = ck2data.read_keen2(src)
    except ck2data.DataError as e:
        raise BuildError(str(e))
    return found, ck2data.bad_files(found)


def find_mads(root=ROOT):
    """The MADS assembler: $MADS, next to the program (Windows app), tools/, then the PATH."""
    exe = 'mads.exe' if os.name == 'nt' else 'mads'
    cands = [os.environ.get('MADS')]
    if getattr(sys, 'frozen', False):
        cands.append(os.path.join(getattr(sys, '_MEIPASS', ''), exe))
        cands.append(os.path.join(os.path.dirname(sys.executable), exe))
    cands += [os.path.join(root, 'tools', exe), os.path.join(os.path.dirname(root), 'tools', exe), shutil.which('mads'), shutil.which('mads.exe')]
    for c in cands:
        if c and os.path.isfile(c):
            return c
    return None


def run_mads(mads, args, cwd):
    flags = 0x08000000 if os.name == 'nt' else 0          # CREATE_NO_WINDOW
    r = subprocess.run([mads] + args, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       text=True, creationflags=flags)
    if r.returncode:
        raise BuildError('MADS could not assemble %s:\n%s' % (args[0], r.stdout[-2000:]))


def build(src, out=None, test=False, nocache=False, force=False, mads=None, root=ROOT, log=print):
    """Build KEEN2.ATR, .CAR and .BIN from the Keen files at src into out. Returns out."""
    mads = mads or find_mads(root)
    if not mads:
        raise BuildError('The MADS assembler was not found. Install it '
                         '(https://github.com/tebe6502/Mad-Assembler) and put mads on the PATH, '
                         'or set MADS=<path to mads>.')
    found, bad = check_keen(src)
    if bad:
        msg = ('These files are not the Commander Keen 2 v1.31:\n  %s\n'
               'The port is made for v1.31; the GOG edition is that version.' % ' '.join(bad))
        if not force:
            raise BuildError(msg)
        log('WARNING: ' + msg)
    else:
        log('Commander Keen 2 v1.31: all %d files check out.' % len(ck2data.V131))

    if out is None:
        out = os.path.join(root, 'build_t' if test else 'build_nc' if nocache else 'build')
    inc = os.path.join(root, 'build')              # the sources include ../build/*.inc
    os.makedirs(out, exist_ok=True)
    os.makedirs(inc, exist_ok=True)
    tools = os.path.join(root, 'tools')
    if tools not in sys.path:
        sys.path.insert(0, tools)
    import mkimage

    with tempfile.TemporaryDirectory() as keen:
        for name, data in found.items():
            open(os.path.join(keen, name), 'wb').write(data)
        log('Converting the graphics, levels, text and sounds...')
        buf = io.StringIO()
        with redirect_stdout(buf):
            a = mkimage.assets(keen)
            mkimage.write_incs(a, inc)
        log('Assembling the game (MADS)...')
        s = os.path.join(root, 'src')
        opt = (['-d:TESTKEYS=1'] if test else []) + (['-d:NOCACHE=1'] if nocache else [])
        run_mads(mads, ['keen.asm', '-o:' + os.path.join(out, 'keen.bin'), '-l:' + os.path.join(out, 'keen.lst'),
                        '-t:' + os.path.join(out, 'keen.lab')] + opt, s)
        run_mads(mads, ['boot.asm', '-o:' + os.path.join(out, 'boot.bin')], s)
        run_mads(mads, ['cart.asm', '-o:' + os.path.join(out, 'cart.bin')], s)
        log('Writing the disk and cartridge images...')
        with redirect_stdout(buf):
            mkimage.pack(a, out)
    car = open(os.path.join(out, 'KEEN2.CAR'), 'rb').read()
    open(os.path.join(out, 'KEEN2.BIN'), 'wb').write(car[16:])
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    flags = {a for a in sys.argv[1:] if a.startswith('--')}
    if len(args) != 1 or flags - {'--test', '--force', '--nocache'}:
        print(__doc__)
        sys.exit(2)
    try:
        out = build(args[0], test='--test' in flags, nocache='--nocache' in flags, force='--force' in flags)
    except BuildError as e:
        print('\nERROR: %s' % e)
        sys.exit(1)
    print('\nDone%s: %s' % (' (test build)' if '--test' in flags else '', out))
    for f in OUTPUTS:
        print('  %-10s %8d bytes' % (f, os.path.getsize(os.path.join(out, f))))


if __name__ == '__main__':
    main()
