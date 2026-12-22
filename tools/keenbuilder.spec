# PyInstaller spec for KeenBuilder.exe (run on Windows from the repository root):
#     pip install pyinstaller
#     pyinstaller tools/keenbuilder.spec
# -> dist/KeenBuilder.exe: one file with Python, the converter, the game source
#    and MADS (tools/mads.exe, MIT licence) inside.
import os
root = os.path.abspath('.')
datas = [(os.path.join(root, 'src'), 'src'),
         (os.path.join(root, 'tools'), 'tools')]
a = Analysis([os.path.join(root, 'tools', 'keenbuilder.pyw')],
             pathex=[os.path.join(root, 'tools')],
             datas=datas,
             binaries=[(os.path.join(root, 'tools', 'mads.exe'), '.')] if os.path.exists(os.path.join(root, 'tools', 'mads.exe')) else [],
             hiddenimports=['build', 'mkimage', 'ck1data', 'ck1vbxe', 'keenref', 'unlzexe'],
             excludes=['PIL', 'py65', 'numpy'])
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, a.binaries, a.datas, [],
          name='KeenBuilder', console=False, upx=False,
          icon=None)
