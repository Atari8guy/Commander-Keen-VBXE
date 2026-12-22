"""KeenBuilder - build Commander Keen 1 VBXE for the Atari with a few clicks.

Pick the Commander Keen 1 v1.31 shareware episode (its zip or its folder),
pick where the Atari files should go, press Build. Uses tools/build.py.
As KeenBuilder.exe (see tools/keenbuilder.spec) it carries Python and MADS.
"""
import os, queue, shutil, subprocess, sys, tempfile, threading, traceback
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

HERE = os.path.dirname(os.path.abspath(__file__))
BUNDLE = getattr(sys, '_MEIPASS', None)          # the .exe's unpacked files
ROOT = BUNDLE or os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import build as kb                                  # noqa: E402

TITLE = 'Commander Keen 1 VBXE - Builder'
VERSION = '1.0'


def default_out():
    docs = os.path.join(os.path.expanduser('~'), 'Documents')
    return os.path.join(docs if os.path.isdir(docs) else os.path.expanduser('~'), 'Keen1-VBXE')


def open_folder(path):
    if os.name == 'nt':
        os.startfile(path)                          # noqa: (Windows only)
    elif sys.platform == 'darwin':
        subprocess.run(['open', path])
    else:
        subprocess.run(['xdg-open', path])


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(TITLE)
        self.minsize(620, 470)
        self.msgs = queue.Queue()
        self.src = tk.StringVar()
        self.out = tk.StringVar(value=default_out())
        self.state = tk.StringVar(value='Choose the Keen 1 shareware zip or folder.')
        self.test = tk.BooleanVar(value=False)
        self.mads = kb.find_mads(ROOT)
        self.result = None
        self._layout()
        self.after(100, self._poll)
        if not self.mads:
            self._log('The MADS assembler was not found. Use "Find MADS..." to point to mads.exe.')
        auto = os.environ.get('KEENBUILDER_AUTO')       # testing: "<keen zip or folder>|<out folder>"
        if auto:
            a_src, a_out = auto.split('|')
            self.out.set(a_out)
            self._set_src(a_src)
            self.after(500, self.start)

    # ---- window -----------------------------------------------------------------
    def _layout(self):
        pad = {'padx': 10, 'pady': 4}
        f = ttk.Frame(self, padding=12)
        f.pack(fill='both', expand=True)
        f.columnconfigure(1, weight=1)

        ttk.Label(f, text='Commander Keen 1 VBXE  v%s' % VERSION, font=('Segoe UI', 14, 'bold')).grid(
            row=0, column=0, columnspan=4, sticky='w')
        ttk.Label(f, text='Builds the Atari disk (ATR) and AtariMax cartridge (CAR, BIN) images from '
                          'the Commander Keen 1 v1.31 shareware files.', wraplength=580).grid(
            row=1, column=0, columnspan=4, sticky='w', pady=(2, 10))

        ttk.Label(f, text='1. Keen 1 files:').grid(row=2, column=0, sticky='w')
        ttk.Entry(f, textvariable=self.src).grid(row=2, column=1, sticky='ew', **pad)
        ttk.Button(f, text='Zip file...', command=self.pick_zip).grid(row=2, column=2)
        ttk.Button(f, text='Folder...', command=self.pick_dir).grid(row=2, column=3, padx=(4, 0))
        self.state_lbl = ttk.Label(f, textvariable=self.state, foreground='#555')
        self.state_lbl.grid(row=3, column=1, columnspan=3, sticky='w', padx=10)

        ttk.Label(f, text='2. Save to:').grid(row=4, column=0, sticky='w', pady=(10, 0))
        ttk.Entry(f, textvariable=self.out).grid(row=4, column=1, sticky='ew', padx=10, pady=(10, 0))
        ttk.Button(f, text='Browse...', command=self.pick_out).grid(row=4, column=2, pady=(10, 0))

        b = ttk.Frame(f)
        b.grid(row=5, column=0, columnspan=4, sticky='ew', pady=(14, 6))
        self.build_btn = ttk.Button(b, text='3. Build', command=self.start)
        self.build_btn.pack(side='left')
        self.open_btn = ttk.Button(b, text='Open folder', command=self.open_out, state='disabled')
        self.open_btn.pack(side='left', padx=8)
        ttk.Checkbutton(b, text='Developer test build', variable=self.test).pack(side='left', padx=8)
        ttk.Button(b, text='Find MADS...', command=self.pick_mads).pack(side='right')
        self.bar = ttk.Progressbar(f, mode='indeterminate')
        self.bar.grid(row=6, column=0, columnspan=4, sticky='ew')

        self.text = tk.Text(f, height=12, wrap='word', state='disabled', font=('Consolas', 9))
        self.text.grid(row=7, column=0, columnspan=4, sticky='nsew', pady=(8, 0))
        f.rowconfigure(7, weight=1)

    def _log(self, line):
        self.text.configure(state='normal')
        self.text.insert('end', line + '\n')
        self.text.see('end')
        self.text.configure(state='disabled')

    # ---- choices ----------------------------------------------------------------
    def pick_zip(self):
        p = filedialog.askopenfilename(title='The Commander Keen 1 shareware zip',
                                       filetypes=[('Zip files', '*.zip'), ('All files', '*.*')])
        if p:
            self._set_src(p)

    def pick_dir(self):
        p = filedialog.askdirectory(title='The folder with KEEN1.EXE and the .CK1 files')
        if p:
            self._set_src(p)

    def _set_src(self, p):
        self.src.set(os.path.normpath(p))
        try:
            _, bad = kb.check_keen(p)
        except kb.BuildError as e:
            self.state.set('Not usable - see below.')
            self.state_lbl.configure(foreground='#b00')
            self._log(str(e))
            return
        if bad:
            self.state.set('Not v1.31: %d file(s) differ (%s).' % (len(bad), ', '.join(bad[:3])))
            self.state_lbl.configure(foreground='#b00')
        else:
            self.state.set('Commander Keen 1 v1.31 shareware - all %d files check out.' % len(kb.V131))
            self.state_lbl.configure(foreground='#070')

    def pick_out(self):
        p = filedialog.askdirectory(title='Where the Atari files should go')
        if p:
            self.out.set(os.path.normpath(p))

    def pick_mads(self):
        p = filedialog.askopenfilename(title='The MADS assembler',
                                       filetypes=[('mads', 'mads.exe mads'), ('All files', '*.*')])
        if p:
            self.mads = p
            self._log('MADS: %s' % p)

    def open_out(self):
        if self.result:
            open_folder(self.result)

    # ---- the build --------------------------------------------------------------
    def start(self):
        src, out = self.src.get().strip(), self.out.get().strip()
        if not src:
            messagebox.showinfo(TITLE, 'First choose the Commander Keen 1 shareware zip or folder.')
            return
        if not out:
            messagebox.showinfo(TITLE, 'Choose where the Atari files should go.')
            return
        if not self.mads:
            messagebox.showwarning(TITLE, 'The MADS assembler was not found.\n\n'
                                   'Use "Find MADS..." to point to mads.exe.')
            return
        self.build_btn.configure(state='disabled')
        self.open_btn.configure(state='disabled')
        self.bar.configure(mode='indeterminate', value=0)
        self.bar.start(12)
        self._log('')
        threading.Thread(target=self._work, args=(src, out, self.test.get()), daemon=True).start()

    def _work(self, src, out, test):
        say = lambda s: self.msgs.put(('log', s))
        try:
            with tempfile.TemporaryDirectory() as work:
                # the sources and tools go to a scratch folder: the build writes beside them
                for d in ('src', 'tools'):
                    shutil.copytree(os.path.join(ROOT, d), os.path.join(work, d),
                                    ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
                res = kb.build(src, out=os.path.join(work, 'out'), test=test, mads=self.mads,
                               root=work, log=say)
                os.makedirs(out, exist_ok=True)
                names = []
                for f in kb.OUTPUTS:
                    dst = f.replace('KEEN1', 'KEEN1T') if test else f
                    shutil.copyfile(os.path.join(res, f), os.path.join(out, dst))
                    names.append('%s  (%s bytes)' % (dst, format(os.path.getsize(os.path.join(out, dst)), ',')))
            self.msgs.put(('done', (out, names)))
        except kb.BuildError as e:
            self.msgs.put(('fail', str(e)))
        except Exception:
            self.msgs.put(('fail', 'Something went wrong:\n' + traceback.format_exc()))

    def _poll(self):
        try:
            while True:
                kind, data = self.msgs.get_nowait()
                if kind == 'log':
                    self._log(data)
                    continue
                self.bar.stop()
                self.bar.configure(mode='determinate', value=100 if kind == 'done' else 0)
                self.build_btn.configure(state='normal')
                if kind == 'done':
                    out, names = data
                    self.result = out
                    self.open_btn.configure(state='normal')
                    self._log('Done. In %s:' % out)
                    for n in names:
                        self._log('  ' + n)
                    self._log('KEEN1.ATR: boot from drive 1 (VBXE, 128K). KEEN1.BIN: program an AtariMax '
                              '1 MB cart. KEEN1.CAR: for emulators such as Altirra.')
                    if os.environ.get('KEENBUILDER_AUTO'):
                        self.after(500, self.destroy)
                else:
                    self._log('ERROR: ' + data)
                    messagebox.showerror(TITLE, data.split('\n\n')[0][:600])
        except queue.Empty:
            pass
        self.after(100, self._poll)


if __name__ == '__main__':
    App().mainloop()
