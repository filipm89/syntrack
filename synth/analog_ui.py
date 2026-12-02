"""OHMWERK Model 1 front panel (vintage analog theme)."""
import tkinter as tk
from tkinter import messagebox, simpledialog

from . import widgets as W
from .engine import SynthEngine
from .keymap import KEY_LABELS, N_KEYS
from .params import PARAM_MAP
from .presets import list_presets, load_preset, save_preset

LAYOUT = [
    [("OSCILLATOR 1", ["osc1_wave", "osc1_oct", "osc1_level"]),
     ("OSCILLATOR 2", ["osc2_wave", "osc2_oct", "osc2_semi", "osc2_fine", "osc2_level"]),
     ("SOURCE", ["pw", "noise_level"]),
     ("MODULATION  LFO", ["lfo_rate", "lfo_wave", "lfo_pitch", "lfo_filter", "lfo_amp"])],
    [("FILTER", ["cutoff", "res", "env_amt", "keytrack", "drive", "filter_mode"]),
     ("FILTER CONTOUR", ["fenv_a", "fenv_d", "fenv_s", "fenv_r"]),
     ("LOUDNESS CONTOUR", ["aenv_a", "aenv_d", "aenv_s", "aenv_r"])],
    [("ECHO", ["delay_time", "delay_fb", "delay_mix"]),
     ("OUTPUT", ["glide", "voice_mode", "volume"])],
]


class AnalogPanel(tk.Frame):
    title = "OHMWERK M1"
    accent = W.AMBER

    def __init__(self, master, app):
        super().__init__(master, bg=W.WOOD)
        self.app = app
        self.engine = SynthEngine()
        self.knobs = {}
        self.presets = list_presets()
        self.preset_idx = 0
        self.modified = False
        self._build()
        self.load_preset_index(0)

    # ------------------------------------------------------------------ UI
    def _button(self, master, text, cmd):
        return tk.Button(master, text=text, command=cmd, takefocus=0, relief="flat",
                         bg="#2a2a2a", fg=W.CREAM, activebackground=W.AMBER,
                         activeforeground="#000", font=W.font(10), padx=W.S(8), pady=W.S(2),
                         bd=0, cursor="hand2")

    def _section(self, master, title):
        f = tk.Frame(master, bg=W.PANEL, highlightthickness=1,
                     highlightbackground=W.PANEL_EDGE, padx=W.S(6), pady=W.S(4))
        tk.Label(f, text=title, bg=W.PANEL, fg=W.CREAM, font=W.font(11)).pack(anchor="w")
        tk.Frame(f, bg=W.CREAM_DIM, height=1).pack(fill="x", pady=(0, W.S(4)))
        body = tk.Frame(f, bg=W.PANEL)
        body.pack()
        return f, body

    def _build(self):
        W.WoodCheek(self, 30).pack(side="left", fill="y")
        W.WoodCheek(self, 30).pack(side="right", fill="y")
        main = tk.Frame(self, bg=W.PANEL)
        main.pack(side="left", fill="both")

        head = tk.Frame(main, bg=W.PANEL, padx=W.S(12), pady=W.S(8))
        head.pack(fill="x")
        tk.Label(head, text="OHMWERK", bg=W.PANEL, fg=W.CREAM,
                 font=("Georgia", -W.S(26), "bold italic")).pack(side="left")
        tk.Label(head, text="  model 1  ·  analog-style synthesizer", bg=W.PANEL,
                 fg=W.CREAM_DIM, font=W.font(11, "normal")).pack(side="left", pady=(W.S(8), 0))

        right = tk.Frame(head, bg=W.PANEL)
        right.pack(side="right")
        self._button(right, "PANIC", self.app.panic).pack(side="right", padx=(W.S(10), 0))
        self._button(right, "SAVE", self.save_current).pack(side="right", padx=W.S(2))
        self.preset_menu_btn = tk.Menubutton(
            right, text="PRESETS ▾", bg="#2a2a2a", fg=W.CREAM, activebackground=W.AMBER,
            relief="flat", font=W.font(10), takefocus=0, padx=W.S(8), pady=W.S(3), cursor="hand2")
        self.preset_menu = tk.Menu(self.preset_menu_btn, tearoff=0, bg="#1e1e1e", fg=W.CREAM,
                                   activebackground=W.AMBER, activeforeground="#000",
                                   font=W.font(10, "normal"))
        self.preset_menu_btn["menu"] = self.preset_menu
        self.preset_menu_btn.pack(side="right", padx=W.S(2))
        self._button(right, "▶", lambda: self.step_preset(1)).pack(side="right")
        self.preset_var = tk.StringVar()
        tk.Label(right, textvariable=self.preset_var, width=18, bg="#0a0a0a", fg=W.AMBER,
                 font=W.font(13, "bold", "Consolas"), padx=W.S(6), pady=W.S(2)
                 ).pack(side="right", padx=W.S(2))
        self._button(right, "◀", lambda: self.step_preset(-1)).pack(side="right")
        self._rebuild_preset_menu()

        face = tk.Frame(main, bg=W.PANEL, padx=W.S(10))
        face.pack(fill="x")
        for r, row in enumerate(LAYOUT):
            rowf = tk.Frame(face, bg=W.PANEL)
            rowf.pack(fill="x", pady=W.S(3), anchor="w")
            for title, keys in row:
                sec, body = self._section(rowf, title)
                sec.pack(side="left", padx=W.S(3), anchor="n")
                for k in keys:
                    p = PARAM_MAP[k]
                    kn = W.Knob(body, p, p.default, self.on_param)
                    kn.pack(side="left", padx=W.S(1))
                    self.knobs[k] = kn
            if r == len(LAYOUT) - 1:
                self._build_scope_and_help(rowf)

        bed = tk.Frame(main, bg="#0b0b0b", padx=W.S(12), pady=W.S(10))
        bed.pack(fill="x", pady=(W.S(8), 0))
        ctrl = tk.Frame(bed, bg="#0b0b0b")
        ctrl.pack(side="left", padx=(0, W.S(12)), anchor="n")
        tk.Label(ctrl, text="OCTAVE", bg="#0b0b0b", fg=W.CREAM, font=W.font(10)).pack()
        orow = tk.Frame(ctrl, bg="#0b0b0b")
        orow.pack(pady=W.S(4))
        self._button(orow, "◀", lambda: self.app.shift_octave(-1)).pack(side="left")
        self.oct_var = tk.StringVar()
        tk.Label(orow, textvariable=self.oct_var, width=3, bg="#000", fg=W.AMBER,
                 font=W.font(14, "bold", "Consolas")).pack(side="left", padx=W.S(4))
        self._button(orow, "▶", lambda: self.app.shift_octave(1)).pack(side="left")
        tk.Label(ctrl, text="← / → keys", bg="#0b0b0b", fg=W.CREAM_DIM,
                 font=W.font(9, "normal")).pack()

        self.keyboard = W.Keyboard(bed, N_KEYS, KEY_LABELS, self.app.on_screen_key)
        self.keyboard.pack(side="left")

    def _build_scope_and_help(self, rowf):
        sec, body = self._section(rowf, "SCOPE")
        sec.pack(side="left", padx=W.S(3), anchor="n")
        self.scope = W.Scope(body, 300, 84)
        self.scope.pack()
        sec2, body2 = self._section(rowf, "HOW TO PLAY")
        sec2.pack(side="left", padx=W.S(3), anchor="n", fill="y")
        help_txt = ("Q W E R T Y U I O P [ ]  white keys\n"
                    "2 3   5 6 7   9 0   =   black keys\n"
                    "Z X C … /  +  S D G H J L ;   octave below\n"
                    "Knobs: drag ↕ (Shift = fine), wheel,\n"
                    "double-click = reset.   Esc = all notes off")
        tk.Label(body2, text=help_txt, bg=W.PANEL, fg=W.CREAM_DIM, justify="left",
                 font=W.font(9.5, "normal", "Consolas")).pack(anchor="w")

    # ------------------------------------------------------------- presets
    def _rebuild_preset_menu(self):
        self.preset_menu.delete(0, "end")
        user_started = False
        for i, (name, is_user) in enumerate(self.presets):
            if is_user and not user_started:
                self.preset_menu.add_separator()
                user_started = True
            self.preset_menu.add_command(label=("★ " if is_user else "") + name,
                                         command=lambda i=i: self.load_preset_index(i))

    def load_preset_index(self, i):
        self.preset_idx = i % len(self.presets)
        name, is_user = self.presets[self.preset_idx]
        try:
            values = load_preset(name, is_user)
        except Exception as e:
            messagebox.showerror("Preset", f"Could not load '{name}': {e}")
            return
        values["volume"] = self.engine.values["volume"]   # master volume stays where you set it
        for k, v in values.items():
            self.engine.set(k, v)
            self.knobs[k].set_value(v)
        self.modified = False
        self._show_preset_name()

    def step_preset(self, d):
        self.load_preset_index(self.preset_idx + d)

    def _show_preset_name(self):
        name = self.presets[self.preset_idx][0]
        self.preset_var.set(name + (" *" if self.modified else ""))

    def save_current(self):
        self.app.panic()
        default = self.presets[self.preset_idx][0]
        name = simpledialog.askstring("Save preset", "Preset name:", initialvalue=default,
                                      parent=self)
        if not name:
            return
        saved = save_preset(name, self.engine.values)
        self.presets = list_presets()
        self._rebuild_preset_menu()
        self.preset_idx = self.presets.index((saved, True))
        self.modified = False
        self._show_preset_name()

    def on_param(self, key, value):
        self.engine.set(key, value)
        if not self.modified:
            self.modified = True
            self._show_preset_name()

    # ------------------------------------------------------------ app hooks
    def set_octave(self, octave):
        self.oct_var.set(str(octave))
        self.keyboard.set_octave_labels(octave)

    def tick(self, sr):
        self.scope.draw(self.engine.get_scope())
