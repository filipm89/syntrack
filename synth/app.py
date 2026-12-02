"""Main window: tabbed synth rack. Each tab is a synth panel with its own engine;
one shared audio stream renders whichever tab is active, and the computer keyboard
plays it."""
import ctypes
import sys
import tkinter as tk
from tkinter import messagebox

from . import widgets as W
from .audio import AudioHost
from .sidebar import Sidebar
from .keymap import key_id_and_offset, N_KEYS

IS_WIN = sys.platform == "win32"


class App:
    def __init__(self, start_tab=0):
        if IS_WIN:
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)   # crisp on HiDPI screens
            except Exception:
                pass
        self.root = tk.Tk()
        W.UI_SCALE = max(1.0, self.root.winfo_fpixels("1i") / 96.0)
        self.root.title("Synth Rack — OHMWERK M1 · NX-9 NEONCORE · PXL-8 · DUSTWAVE C-60")
        self.root.configure(bg="#000")
        self.root.resizable(False, False)

        self.host = AudioHost()
        self.octave = 3                 # lower row Z = C3, upper row Q = C4
        self.held = {}                  # key id -> midi note
        self.note_refs = {}             # midi note -> count of things holding it
        self.active = None              # the visible synth panel
        self.locked = False             # BABY LOCK: no tab switching, no closing

        # panels are imported here so widgets.UI_SCALE is set before they build
        from .analog_ui import AnalogPanel
        from .neon.ui import NeonPanel
        from .chip.ui import ChipPanel
        from .tape.ui import TapePanel

        self.container = tk.Frame(self.root, bg="#000")
        self.panels = [cls(self.container, self)
                       for cls in (AnalogPanel, NeonPanel, ChipPanel, TapePanel)]
        self.tabbar = Sidebar(self.root, self.panels, self.select)
        self.status = self.tabbar.status
        self.tabbar.pack(side="left", fill="y")
        self.container.pack(side="left", fill="both")

        self.active = None
        self.select(start_tab)
        self._bind_keys()

        try:
            self.host.start([p.engine for p in self.panels])
            self.host.engine = self.active.engine
            name = self.host.device_name
            self.status.set("♪ " + (name if len(name) <= 30 else name[:28] + "…"))
        except Exception as e:
            self.status.set("NO AUDIO")
            messagebox.showerror("Audio", str(e))

        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self._tick()

    # ------------------------------------------------------------- tabs
    def select(self, i):
        new = self.panels[i]
        if new is self.active or self.locked:
            return
        if self.active is not None:
            self.panic()
            self.active.pack_forget()
        self.active = new
        new.pack(fill="both")
        new.set_octave(self.octave)
        self.host.engine = new.engine
        self.tabbar.select(i)
        self.root.focus_set()

    # ---------------------------------------------------------- playing
    def _bind_keys(self):
        self.root.bind("<KeyPress>", self._key_down)
        self.root.bind("<KeyRelease>", self._key_up)
        self.root.bind("<Control-Tab>", lambda e: self.select(
            (self.panels.index(self.active) + 1) % len(self.panels)))
        self.root.bind("<FocusOut>", lambda e: self.root.after(60, self._check_focus))
        self.root.focus_set()

    def _key_down(self, e):
        hook = getattr(self.active, "key_event", None)     # panels that want every key
        if hook is not None and hook(e, True):
            return
        if e.keysym in ("Left", "Right"):
            self.shift_octave(-1 if e.keysym == "Left" else 1)
            return
        if e.keysym == "Escape":
            self.panic()
            return
        if e.state & 0x0004:          # ignore Ctrl+key combos
            return
        kid, off = key_id_and_offset(e)
        if kid is None or kid in self.held:   # unknown key or auto-repeat
            return
        note = self._base_note() + off
        self.held[kid] = note
        self._press(note)

    def _key_up(self, e):
        hook = getattr(self.active, "key_event", None)
        if hook is not None and hook(e, False):
            return
        kid, _ = key_id_and_offset(e)
        if kid is not None and kid in self.held:
            self._release(self.held.pop(kid))

    def on_screen_key(self, offset, on):
        note = self._base_note() + offset
        if on:
            self.held[("mouse",)] = note
            self._press(note, self.active.keyboard.last_vel)
        else:
            self._release(self.held.pop(("mouse",), note))

    def _base_note(self):
        return 12 * (self.octave + 1)

    def _press(self, note, vel=None):
        if not 0 <= note <= 127:
            return
        c = self.note_refs.get(note, 0)
        self.note_refs[note] = c + 1
        if c == 0:
            eng = self.active.engine
            if vel is not None and getattr(eng, "velocity_sensitive", False):
                eng.note_on(note, vel)
            else:
                eng.note_on(note)
            self.active.keyboard.highlight(note - self._base_note(), True)

    def _release(self, note):
        c = self.note_refs.get(note, 0)
        if c <= 1:
            self.note_refs.pop(note, None)
            if c == 1:
                self.active.engine.note_off(note)
                self.active.keyboard.highlight(note - self._base_note(), False)
        else:
            self.note_refs[note] = c - 1

    def panic(self):
        self.held.clear()
        self.note_refs.clear()
        if self.active is not None:
            self.active.engine.all_notes_off()
            for i in range(N_KEYS):
                self.active.keyboard.highlight(i, False)

    def _check_focus(self):
        if self.root.focus_get() is None:
            self.panic()

    def shift_octave(self, d):
        new = min(max(self.octave + d, 0), 7)
        if new != self.octave:
            self.panic()
            self.octave = new
            self.active.set_octave(new)

    # ------------------------------------------------------------- loop
    def _tick(self):
        try:
            self.active.tick(self.host.sr)
        except Exception:
            pass
        if self.host.error and not self.status.get().startswith("ENGINE"):
            self.status.set("ENGINE ERROR — see console")
        self.root.after(33, self._tick)

    def quit(self):
        if self.locked:                 # babies find Alt+F4 too
            return
        self.host.stop()
        self.root.destroy()

    def run(self):
        self.root.mainloop()
