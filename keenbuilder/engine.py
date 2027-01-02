"""engine.py - what KeenBuilder does, without the window: finds the Commander
Keen episodes in a folder or zip, and builds the Atari images of each with that
episode's own converter (keen1/tools/build.py and so on).

    python keenbuilder/engine.py <Keen folder or zip> <output folder> [--test]

The converters are separate programs that share module names (build,
mkimage, unlzexe, ...), so only one set is loaded at a time, always from its
own folder.
"""
import importlib
import os
import shutil
import sys
import tempfile

BUNDLE = getattr(sys, '_MEIPASS', None)          # the .exe's unpacked files
ROOT = BUNDLE or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True


class Episode:
    def __init__(self, number, title, folder, hint, version='v1.31'):
        self.number, self.title, self.folder, self.hint = number, title, folder, hint
        self.version = version                      # the one the port is made from
        self.name = 'Commander Keen %d' % number

    def path(self, root=ROOT):
        return os.path.join(root, self.folder)


EPISODES = [
    Episode(1, 'Marooned on Mars', 'keen1', 'the shareware episode, or the GOG edition'),
    Episode(2, 'The Earth Explodes', 'keen2', 'sold, never shareware: the GOG edition works'),
    Episode(3, 'Keen Must Die!', 'keen3', 'sold, never shareware: the GOG edition works'),
    Episode(4, 'Secret of the Oracle', 'keen4', 'v1.4 EGA: the GOG edition works', 'v1.4'),
]


class BuildError(Exception):
    pass


def converter(ep, root=ROOT):
    """the episode's build module, freshly loaded from its tools folder"""
    dirs = [os.path.normcase(os.path.abspath(os.path.join(e.path(r), 'tools')))
            for e in EPISODES for r in {ROOT, root, *_roots}]
    _roots.add(root)
    names = set()
    for e in EPISODES:
        names |= {f[:-3] for f in os.listdir(os.path.join(e.path(ROOT), 'tools')) if f.endswith('.py')}
    for n in names:
        sys.modules.pop(n, None)
    sys.path[:] = [p for p in sys.path if os.path.normcase(os.path.abspath(p or '.')) not in dirs]
    sys.path.insert(0, os.path.join(ep.path(root), 'tools'))
    importlib.invalidate_caches()
    return importlib.import_module('build')


_roots = set()


def find_mads():
    return converter(EPISODES[0]).find_mads(ROOT)


def check(ep, src):
    """(state, text): 'ok', 'wrong' (another version) or 'missing'"""
    kb = converter(ep)
    try:
        found, bad = kb.check_keen(src)
    except kb.BuildError:
        return 'missing', 'not found here'
    except Exception as e:                       # (a damaged zip, no permission...)
        return 'missing', 'cannot be read: %s' % e
    if bad:
        return 'wrong', 'not %s: %d file(s) differ (%s)' % (ep.version, len(bad), ', '.join(bad[:3]))
    return 'ok', '%s, all %d files check out' % (ep.version, len(found))


def build(ep, src, out, test=False, mads=None, log=print):
    """build one episode into out; returns [(file name, size)]"""
    with tempfile.TemporaryDirectory() as work:
        # the sources and tools go to a scratch folder: the build writes beside them
        for d in ('src', 'tools'):
            shutil.copytree(os.path.join(ep.path(), d), os.path.join(ep.path(work), d),
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc', 'mads.exe'))
        kb = converter(ep, work)
        names = [(f, '%sT%s' % os.path.splitext(f) if test else f) for f in kb.OUTPUTS]
        os.makedirs(os.path.join(work, 'out'))
        for f, dst in names:                     # what is there already: Episode 4's build keeps the saved games on it
            if os.path.exists(os.path.join(out, dst)):
                shutil.copyfile(os.path.join(out, dst), os.path.join(work, 'out', f))
        try:
            res = kb.build(src, out=os.path.join(work, 'out'), test=test, mads=mads or kb.find_mads(ROOT),
                           root=ep.path(work), log=log)
        except kb.BuildError as e:
            raise BuildError(str(e))
        os.makedirs(out, exist_ok=True)
        for f, dst in names:
            shutil.copyfile(os.path.join(res, f), os.path.join(out, dst))
    return [(dst, os.path.getsize(os.path.join(out, dst))) for _, dst in names]


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 2:
        print(__doc__)
        return 2
    done = 0
    for ep in EPISODES:
        state, text = check(ep, args[0])
        print('%s: %s' % (ep.name, text))
        if state == 'ok':
            try:
                for name, size in build(ep, args[0], args[1], '--test' in sys.argv):
                    print('  %s  %d bytes' % (name, size))
            except BuildError as e:
                print('ERROR: %s' % e)
                return 1
            done += 1
    return 0 if done else 1


if __name__ == '__main__':
    sys.exit(main())
