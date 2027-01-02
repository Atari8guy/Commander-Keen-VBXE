"""KeenBuilder - build Commander Keen 1 to 4 VBXE for the Atari with a few clicks.

Pick the folder or zip with your Commander Keen files. KeenBuilder finds
Episodes 1 to 3 (v1.31) and 4 (v1.4) in it, in any subfolder, and builds the ones that are ticked. The work is done by engine.py with each episode's converter.
As KeenBuilder.exe (see keenbuilder.spec) it carries Python and MADS.
"""
import os
import queue
import subprocess
import sys
import threading
import traceback
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import engine                                       # noqa: E402

TITLE = 'KeenBuilder - Commander Keen VBXE'
VERSION = '4.0'
GREEN, RED, GREY = '#070', '#b00', '#555'


def default_out():
    docs = os.path.join(os.path.expanduser('~'), 'Documents')
    return os.path.join(docs if os.path.isdir(docs) else os.path.expanduser('~'), 'Keen-VBXE')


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
        self.minsize(660, 560)
        self.msgs = queue.Queue()
        self.src = tk.StringVar()
        self.out = tk.StringVar(value=default_out())
        self.test = tk.BooleanVar(value=False)
        self.mads = engine.find_mads()
        self.checked = None                         # the source the ticks belong to
        self.result = None
        self.busy = False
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
        f = ttk.Frame(self, padding=12)
        f.pack(fill='both', expand=True)
        f.columnconfigure(1, weight=1)

        ttk.Label(f, text='Commander Keen VBXE - KeenBuilder v%s' % VERSION, font=('Segoe UI', 14, 'bold')).grid(
            row=0, column=0, columnspan=4, sticky='w')
        ttk.Label(f, text='Builds the Atari disk (ATR) and AtariMax cartridge (CAR, BIN) images from your '
                          'own Commander Keen files: v1.31 of Episodes 1 to 3, v1.4 of Episode 4. Pick a folder or '
                          'zip that holds one or more of them; subfolders are searched too.', wraplength=620).grid(
            row=1, column=0, columnspan=4, sticky='w', pady=(2, 10))

        ttk.Label(f, text='1. Keen files:').grid(row=2, column=0, sticky='w')
        e = ttk.Entry(f, textvariable=self.src)
        e.grid(row=2, column=1, sticky='ew', padx=10, pady=4)
        e.bind('<Return>', lambda _: self._set_src(self.src.get().strip()))
        self.pick_btns = [ttk.Button(f, text='Folder...', command=self.pick_dir),
                          ttk.Button(f, text='Zip file...', command=self.pick_zip)]
        self.pick_btns[0].grid(row=2, column=2)
        self.pick_btns[1].grid(row=2, column=3, padx=(4, 0))

        box = ttk.Frame(f)
        box.grid(row=3, column=1, columnspan=3, sticky='w', padx=10)
        self.ticks, self.boxes, self.states = {}, {}, {}
        for i, ep in enumerate(engine.EPISODES):
            self.ticks[ep.number] = tk.BooleanVar(value=False)
            c = ttk.Checkbutton(box, text='Episode %d: %s' % (ep.number, ep.title),
                                variable=self.ticks[ep.number], state='disabled')
            c.grid(row=i, column=0, sticky='w')
            s = ttk.Label(box, text=ep.hint, foreground=GREY)
            s.grid(row=i, column=1, sticky='w', padx=(12, 0))
            self.boxes[ep.number], self.states[ep.number] = c, s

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

        self.text = tk.Text(f, height=13, wrap='word', state='disabled', font=('Consolas', 9))
        self.text.grid(row=7, column=0, columnspan=4, sticky='nsew', pady=(8, 0))
        f.rowconfigure(7, weight=1)

    def _log(self, line):
        self.text.configure(state='normal')
        self.text.insert('end', line + '\n')
        self.text.see('end')
        self.text.configure(state='disabled')

    # ---- choices ----------------------------------------------------------------
    def pick_zip(self):
        p = filedialog.askopenfilename(title='A zip with your Commander Keen files',
                                       filetypes=[('Zip files', '*.zip'), ('All files', '*.*')])
        if p:
            self._set_src(p)

    def pick_dir(self):
        p = filedialog.askdirectory(title='The folder with your Commander Keen files')
        if p:
            self._set_src(p)

    def _set_src(self, p):
        p = os.path.normpath(p)
        self.src.set(p)
        self.checked = p
        self.configure(cursor='watch')
        self.update_idletasks()
        usable = 0
        for ep in engine.EPISODES:
            state, text = engine.check(ep, p)
            ok = state == 'ok'
            usable += ok
            self.ticks[ep.number].set(ok)
            self.boxes[ep.number].configure(state='normal' if ok else 'disabled')
            self.states[ep.number].configure(text=text, foreground=GREEN if ok else RED if state == 'wrong' else GREY)
        self.configure(cursor='')
        if not usable:
            self._log('No Commander Keen 1, 2 or 3 v1.31 or 4 v1.4 in %s.\nChoose the folder (or zip) with KEEN1.EXE and the '
                      '.CK1 files, KEEN2.EXE and the .CK2 files, KEEN3.EXE and the .CK3 '
                      'files, KEEN4E.EXE and the .CK4 files, or a folder above them.' % p)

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
        if self.busy:
            return
        src, out = self.src.get().strip(), self.out.get().strip()
        if not src:
            messagebox.showinfo(TITLE, 'First choose the folder or zip with your Commander Keen files.')
            return
        if self.checked != src:                     # (typed in, not picked)
            self._set_src(src)
            src = self.src.get()
        eps = [ep for ep in engine.EPISODES if self.ticks[ep.number].get()]
        if not eps:
            messagebox.showinfo(TITLE, 'Nothing to build: no usable episode is ticked.')
            return
        if not out:
            messagebox.showinfo(TITLE, 'Choose where the Atari files should go.')
            return
        if not self.mads:
            messagebox.showwarning(TITLE, 'The MADS assembler was not found.\n\n'
                                   'Use "Find MADS..." to point to mads.exe.')
            return
        self._running(True)
        self._log('')
        threading.Thread(target=self._work, args=(eps, src, out, self.test.get()), daemon=True).start()

    def _running(self, on, done=False):
        self.busy = on
        for b in self.pick_btns + [self.build_btn]:
            b.configure(state='disabled' if on else 'normal')
        if on:
            self.open_btn.configure(state='disabled')
            self.bar.configure(mode='indeterminate', value=0)
            self.bar.start(12)
        else:
            self.bar.stop()
            self.bar.configure(mode='determinate', value=100 if done else 0)

    def _work(self, eps, src, out, test):
        say = lambda s: self.msgs.put(('log', s))
        names = []
        try:
            for ep in eps:
                say('--- Episode %d: %s' % (ep.number, ep.title))
                names += engine.build(ep, src, out, test, self.mads, say)
            self.msgs.put(('done', (out, names)))
        except engine.BuildError as e:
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
                self._running(False, kind == 'done')
                if kind == 'done':
                    out, names = data
                    self.result = out
                    self.open_btn.configure(state='normal')
                    self._log('Done. In %s:' % out)
                    for n, size in names:
                        self._log('  %s  (%s bytes)' % (n, format(size, ',')))
                    self._log('ATR: boot from drive 1 (VBXE, 128K). BIN: program an AtariMax 1 MB cart. '
                              'CAR: for emulators such as Altirra.')
                    if os.environ.get('KEENBUILDER_SHOT'):
                        self.update()
                        subprocess.run(['import', '-window', 'root', os.environ['KEENBUILDER_SHOT']])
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
