# PyInstaller spec for KeenBuilder.exe (run on Windows from the repository root):
#     pip install pyinstaller
#     pyinstaller keenbuilder/keenbuilder.spec
# -> dist/KeenBuilder.exe: one file with Python, the converters and source of all four
#    games and MADS (tools/mads.exe, MIT licence) inside.
#
# The converters go in as plain .py files, not as frozen modules: the
# episodes use the same module names (engine.py loads one set at a time). So
# PyInstaller doesn't see what they import; the standard modules among that are
# collected here.
import ast
import os
import sys

root = os.path.abspath('.')
datas, std = [], set()
for ep in ('keen1', 'keen2', 'keen3', 'keen4'):
    for d in ('src', 'tools'):
        folder = os.path.join(root, ep, d)
        for f in sorted(os.listdir(folder)):
            p = os.path.join(folder, f)
            if os.path.isfile(p) and not f.endswith('.pyc'):
                datas.append((p, os.path.join(ep, d)))
    for f in ('build', 'mkimage', 'ck1data', 'ck1vbxe', 'ck2data', 'ck3data', 'ck4data', 'keenref', 'keen2ref', 'keen3ref',
              'unlzexe', 'genobj', 'creatures', 'sound', 'story', 'textpages'):
        p = os.path.join(root, ep, 'tools', f + '.py')
        if os.path.exists(p):
            for node in ast.walk(ast.parse(open(p, encoding='utf-8').read())):
                mods = ([a.name for a in node.names] if isinstance(node, ast.Import)
                        else [node.module] if isinstance(node, ast.ImportFrom) and node.module else [])
                std |= {m for m in mods if m.split('.')[0] in sys.stdlib_module_names}
mads = os.path.join(root, 'tools', 'mads.exe')
a = Analysis([os.path.join(root, 'keenbuilder', 'keenbuilder.pyw')],
             pathex=[os.path.join(root, 'keenbuilder')],
             datas=datas,
             binaries=[(mads, '.')] if os.path.exists(mads) else [],
             hiddenimports=['engine'] + sorted(std),
             excludes=['PIL', 'py65', 'numpy'])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [],
          name='KeenBuilder', console=False, upx=False,
          icon=None)
