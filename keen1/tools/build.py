#!/usr/bin/env python3
"""Commander Keen 1 VBXE - build the Atari disk and cartridge images.

    python tools/build.py <Keen 1 folder or .zip> [--test] [--force]

<Keen 1 folder or .zip> is the Commander Keen 1 v1.31 shareware episode,
either unpacked or as the zip it comes in (the files may sit in a subfolder,
in any letter case). The result, in build3/ (build3t/ with --test):

    KEEN1.ATR   self-booting disk (VBXE, 128K)
    KEEN1.CAR   AtariMax 1 MB cartridge image, for emulators
    KEEN1.BIN   the same cartridge as a raw image, for programming a real cart

--test   adds the developer keys (level select, warps) used by tools/test_*.py
--force  builds from files that don't match v1.31 (not supported)

Needs Python 3 and the MADS assembler (mads on the PATH, in tools/, or
MADS=<path>). On Windows, KeenBuilder (tools/keenbuilder.pyw) does the same
with a window.
"""
import hashlib, io, os, shutil, subprocess, sys, tempfile, zipfile
from contextlib import redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Keen 1 v1.31 shareware: the files the converter reads, with their MD5
V131 = {
    'KEEN1.EXE':    '8b2b1f335bb49e0b81ad66af582de2ef',
    'EGAHEAD.CK1':  'b1e632ee0483b66c2f1dff487547753b',
    'EGALATCH.CK1': '80a5870d9b48970333837fa0293561ed',
    'EGASPRIT.CK1': 'ed9a0d1736034c155555543263939fe7',
    'ENDTEXT.CK1':  '3d9b5805e21a7cc7b248664b0b8f6494',
    'FINALE.CK1':   'a44bcb798f931dc392903dcc5446c068',
    'SOUNDS.CK1':   'c726f4948d49c5b212cc6f6bc8a72247',
    'STORYTXT.CK1': '0f6e2c7fc0ec2df428757386b072b071',
    'LEVEL01.CK1':  '075a98e05b6d5bbed80ec21420577582',
    'LEVEL02.CK1':  '2d6b634fbce4aa357375d62300fb3e07',
    'LEVEL03.CK1':  '956f2bbf2ad4fe7c52ad90962bd92166',
    'LEVEL04.CK1':  '57b24d48be8748362a0c5e2277d2d859',
    'LEVEL05.CK1':  '1b6cd04bffb03fe26b722260da3316f9',
    'LEVEL06.CK1':  '7859497ced955aa87b4a935b43ae15b8',
    'LEVEL07.CK1':  '337259268ca2338ee4d16818cbcd59d4',
    'LEVEL08.CK1':  '51b099927527e88f8450163d05c2ca39',
    'LEVEL09.CK1':  'de0e0de6b46474e2f4f06fc9abfd3e61',
    'LEVEL10.CK1':  '0bb9ac865cdcbd46bdcacd493669d499',
    'LEVEL11.CK1':  'b341dd49e84d7580a9eb4280827a7251',
    'LEVEL12.CK1':  'edf1eb3db5a424360996e82ecf1dba93',
    'LEVEL13.CK1':  '0cb4b321cdbb2d69682c258788ce8e4b',
    'LEVEL14.CK1':  '5d6d6814d7e7bf91dde2ec1792d45976',
    'LEVEL15.CK1':  '09b0dc88bdb234d6b2efd5b8ac973dc0',
    'LEVEL16.CK1':  '6ee167a36e7517320ff7ae6138f22e9d',
    'LEVEL80.CK1':  'bfe6781e44056cbc248701ae192122ac',
    'LEVEL81.CK1':  'b86086e33b4fb169f96abdf002fd64e3',
    'LEVEL90.CK1':  'dd1a09d6e332e0ae13c78670763ed891',
}
OUTPUTS = ('KEEN1.ATR', 'KEEN1.CAR', 'KEEN1.BIN')


class BuildError(Exception):
    pass


def read_keen(src):
    """The needed Keen files from a folder or zip: {NAME: bytes}."""
    found = {}
    if os.path.isfile(src) and zipfile.is_zipfile(src):
        with zipfile.ZipFile(src) as z:
            for info in z.infolist():
                name = os.path.basename(info.filename).upper()
                if name in V131 and name not in found:
                    found[name] = z.read(info)
    elif os.path.isdir(src):
        for base, _, files in os.walk(src):
            for f in files:
                name = f.upper()
                if name in V131 and name not in found:
                    found[name] = open(os.path.join(base, f), 'rb').read()
    else:
        raise BuildError('%s is not a folder or a zip file.' % src)
    missing = sorted(set(V131) - set(found))
    if missing:
        raise BuildError('These Commander Keen 1 files are missing from %s:\n  %s\n'
                         'Choose the folder (or zip) of the Keen 1 shareware episode.'
                         % (src, ' '.join(missing)))
    return found


def check_keen(src):
    """(files, names that don't match v1.31)."""
    found = read_keen(src)
    bad = sorted(n for n in V131 if hashlib.md5(found[n]).hexdigest() != V131[n])
    return found, bad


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
    """Build KEEN1.ATR, .CAR and .BIN from the Keen files at src into out. Returns out."""
    mads = mads or find_mads(root)
    if not mads:
        raise BuildError('The MADS assembler was not found. Install it '
                         '(https://github.com/tebe6502/Mad-Assembler) and put mads on the PATH, '
                         'or set MADS=<path to mads>.')
    found, bad = check_keen(src)
    if bad:
        msg = ('These files are not the Commander Keen 1 v1.31 shareware release:\n  %s\n'
               'The port is made for v1.31 (the title screen says 1.31).' % ' '.join(bad))
        if not force:
            raise BuildError(msg)
        log('WARNING: ' + msg)
    else:
        log('Commander Keen 1 v1.31 shareware: all %d files check out.' % len(V131))

    if out is None:
        out = os.path.join(root, 'build3t' if test else 'build3nc' if nocache else 'build3')
    inc = os.path.join(root, 'build3')              # the sources include ../build3/*.inc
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
    car = open(os.path.join(out, 'KEEN1.CAR'), 'rb').read()
    open(os.path.join(out, 'KEEN1.BIN'), 'wb').write(car[16:])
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
