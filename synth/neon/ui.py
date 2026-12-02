"""NX-9 NEONCORE front panel (cyberpunk theme)."""
import math
import random
import tkinter as tk
import tkinter.font as tkfont
from tkinter import messagebox, simpledialog

import numpy as np

from .. import widgets as W
from ..keymap import KEY_LABELS, N_KEYS
from ..widgets import S
from .engine import NeonEngine
from .params import PARAM_MAP, N_STEPS, STEP_STATES
from . import presets as PR

# ---- neon palette ----
BG = "#07060c"
PANEL = "#0d0b17"
EDGE = "#241e3a"
TEXT = "#d6d0f0"
DIM = "#6c6590"
CYAN = "#00e5ff"
MAGENTA = "#ff2bd6"
YELLOW = "#f5f53b"
LIME = "#39ff88"
ORANGE = "#ff7a1a"
VIOLET = "#a66bff"

CAT_COLORS = {"LEAD": CYAN, "BASS": MAGENTA, "PAD": VIOLET, "PLUCK": LIME, "ARP": YELLOW,
              "KEYS": ORANGE, "STAB": MAGENTA, "BELL": CYAN, "FX": LIME, "ATMOS": VIOLET,
              "USER": YELLOW}

_FAMILY = None


def family():
    global _FAMILY
    if _FAMILY is None:
        fams = set(tkfont.families())
        _FAMILY = next((f for f in ("Bahnschrift", "Segoe UI") if f in fams), "TkDefaultFont")
    return _FAMILY


def nfont(size, weight="bold"):
    return (family(), -S(size), weight)


def mono(size, weight="normal"):
    return ("Consolas", -S(size), weight)


def blend(c1, c2, t):
    """Mix two #rrggbb colours: t=0 -> c1, t=1 -> c2."""
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{int(x + (y - x) * t):02x}" for x, y in zip(a, b))


# --------------------------------------------------------------------------- #
#  Widgets
# --------------------------------------------------------------------------- #
class NeonKnob(W.Knob):
    W, H, R, CY = 60, 76, 16, 38
    BG = PANEL

    def __init__(self, master, param, value, on_change, accent=CYAN):
        self.accent = accent
        super().__init__(master, param, value, on_change)

    def _draw_static(self):
        cx, cy, r = self.cx, self.cy, self.r
        self.create_text(cx, S(7), text=self.p.label, fill=TEXT, font=nfont(9))
        rr = r + S(3)
        box = (cx - rr, cy - rr, cx + rr, cy + rr)
        self.create_arc(*box, style="arc", outline="#211c35", width=S(4), start=-45, extent=270)
        self.arc = self.create_arc(*box, style="arc", outline=self.accent, width=S(4),
                                   start=0, extent=0)
        ri = r - S(3)
        self.create_oval(cx - ri, cy - ri, cx + ri, cy + ri, fill="#120f20",
                         outline=blend(self.accent, PANEL, 0.6), width=S(1))
        self.pointer = self.create_line(0, 0, 0, 0, fill=self.accent, width=S(2), capstyle="round")
        d = S(3)
        self.dot = self.create_oval(0, 0, d, d, fill="#ffffff", outline="")
        self.text = self.create_text(cx, S(self.H - 9), text="", fill=self.accent, font=mono(9.5))

    def update_view(self):
        super().update_view()
        a = self._ang(self.norm)
        x0, y0 = self._pt(a, self.r * 0.15)
        x1, y1 = self._pt(a, self.r * 0.75)
        self.coords(self.pointer, x0, y0, x1, y1)
        x, y = self._pt(a, self.r + S(3))
        d = S(2.6)
        self.coords(self.dot, x - d, y - d, x + d, y + d)


class NeonButton(tk.Label):
    def __init__(self, master, text, command, accent=CYAN, width=None, **kw):
        super().__init__(master, text=text, bg="#141126", fg=accent, font=nfont(10.5),
                         padx=S(9), pady=S(3), cursor="hand2", highlightthickness=1,
                         highlightbackground=blend(accent, BG, 0.55), **kw)
        if width:
            self.configure(width=width)
        self.accent = accent
        self.command = command
        self.bind("<Button-1>", lambda e: self.command())
        self.bind("<Enter>", lambda e: self.configure(bg=blend(accent, BG, 0.75)))
        self.bind("<Leave>", lambda e: self.configure(bg="#141126"))


class StepGrid(tk.Canvas):
    """16-step arp pattern. Click cycles OFF > ON > ACCENT > +OCT; right-click clears."""
    CELL, GAP = 30, 5
    COLORS = {0: None, 1: CYAN, 2: MAGENTA, 3: YELLOW}

    def __init__(self, master, values, on_change):
        w = N_STEPS * (S(self.CELL) + S(self.GAP))
        super().__init__(master, width=w, height=S(self.CELL) + S(22), bg=PANEL,
                         highlightthickness=0, cursor="hand2")
        self.values = values
        self.on_change = on_change
        self.cells, self.marks = [], []
        self.playing = -1
        c, g = S(self.CELL), S(self.GAP)
        for i in range(N_STEPS):
            x = i * (c + g) + g // 2
            self.create_text(x + c / 2, S(7), text=str(i + 1),
                             fill=TEXT if i % 4 == 0 else DIM, font=mono(8.5))
            self.cells.append(self.create_rectangle(x, S(16), x + c, S(16) + c, width=S(1.5)))
            self.marks.append(self.create_text(x + c / 2, S(16) + c / 2, text="",
                                               font=nfont(10), fill=BG))
        self.bind("<Button-1>", lambda e: self._click(e, +1))
        self.bind("<Button-3>", lambda e: self._click(e, None))
        self.refresh()

    def _idx(self, x):
        i = int(x // (S(self.CELL) + S(self.GAP)))
        return i if 0 <= i < N_STEPS else None

    def _click(self, e, d):
        i = self._idx(e.x)
        if i is None:
            return
        key = f"st{i}"
        v = 0 if d is None else (int(self.values[key]) + 1) % len(STEP_STATES)
        self.on_change(key, float(v))
        self.refresh()

    def refresh(self, playing=None):
        if playing is not None:
            self.playing = playing
        length = int(self.values["arp_len"])
        for i in range(N_STEPS):
            st = int(self.values[f"st{i}"])
            col = self.COLORS[st]
            inside = i < length
            if col is None:
                fill, outline = "#100d1c", ("#3a3358" if inside else "#1a1628")
            else:
                fill = col if inside else blend(col, BG, 0.8)
                outline = col if inside else blend(col, BG, 0.6)
            if i == self.playing:
                outline = "#ffffff"
                if col is None:
                    fill = "#2a2545"
            self.itemconfigure(self.cells[i], fill=fill, outline=outline,
                               width=S(3) if i == self.playing else S(1.5))
            self.itemconfigure(self.marks[i], text={2: "!", 3: "+"}.get(st, ""))


class Visor(tk.Canvas):
    """Spectrum analyser bars + waveform, neon style."""
    BARS = 44

    def __init__(self, master, w=330, h=128):
        super().__init__(master, width=S(w), height=S(h), bg="#05040a", highlightthickness=1,
                         highlightbackground=EDGE)
        self.w, self.h = S(w), S(h)
        for i in range(1, 6):
            y = self.h * i / 6
            self.create_line(0, y, self.w, y, fill="#120f22")
        bw = self.w / self.BARS
        self.bars = []
        for i in range(self.BARS):
            col = blend(MAGENTA, CYAN, i / (self.BARS - 1))
            self.bars.append(self.create_rectangle(i * bw + 1, self.h, (i + 1) * bw - 1, self.h,
                                                   fill=col, outline=""))
        self.glow = self.create_line(0, 0, 0, 0, fill=blend(CYAN, BG, 0.6), width=S(4))
        self.wave = self.create_line(0, 0, 0, 0, fill="#e8fdff", width=S(1.3))
        self.create_text(S(6), S(6), text="VISOR // FFT", anchor="nw", fill=DIM, font=mono(8.5))
        self.levels = np.zeros(self.BARS)
        self.win = np.hanning(2048)
        self.sr = None

    def draw(self, buf, sr):
        if sr != self.sr:
            self.sr = sr
            freqs = np.fft.rfftfreq(2048, 1 / sr)
            edges = np.geomspace(35, min(18000, sr / 2), self.BARS + 1)
            self.bins = [(np.searchsorted(freqs, a), max(np.searchsorted(freqs, b),
                                                         np.searchsorted(freqs, a) + 1))
                         for a, b in zip(edges[:-1], edges[1:])]
        seg = buf[-2048:]
        spec = np.abs(np.fft.rfft(seg * self.win)) / 300.0
        mags = np.array([spec[a:b].max() for a, b in self.bins])
        db = 20 * np.log10(mags + 1e-6)
        lvl = np.clip((db + 60) / 60, 0, 1)
        self.levels = np.maximum(lvl, self.levels * 0.86)
        for i, it in enumerate(self.bars):
            x0, _, x1, _ = self.coords(it)
            self.coords(it, x0, self.h - self.levels[i] * (self.h - S(16)), x1, self.h)
        # waveform (trigger on rising zero crossing)
        win = 900
        search = buf[-(win + 1200):-win]
        idx = np.nonzero((search[:-1] < 0) & (search[1:] >= 0))[0]
        start = len(buf) - (win + 1200) + (int(idx[0]) if len(idx) else 0)
        w = buf[start:start + win]
        pk = max(0.2, float(np.abs(w).max()))
        pts = self.w // 3
        w = w[np.linspace(0, len(w) - 1, pts).astype(int)]
        xs = np.linspace(0, self.w, pts)
        ys = self.h * 0.42 - w / pk * self.h * 0.3
        flat = np.column_stack([xs, ys]).ravel()
        self.coords(self.wave, *flat)
        self.coords(self.glow, *flat)


class GlitchTitle(tk.Canvas):
    def __init__(self, master):
        super().__init__(master, width=S(420), height=S(62), bg=BG, highlightthickness=0)
        f = (family(), -S(44), "bold")
        self.layers = [self.create_text(0, 0, text="NX-9", fill=MAGENTA, font=f, anchor="w"),
                       self.create_text(0, 0, text="NX-9", fill=CYAN, font=f, anchor="w"),
                       self.create_text(0, 0, text="NX-9", fill="#f4f1ff", font=f, anchor="w")]
        self.create_text(S(140), S(22), text="NEONCORE", anchor="w", fill=TEXT, font=nfont(18))
        self.create_text(S(141), S(44), text="HYBRID POLY SYNTH  //  ARP  //  FX", anchor="w",
                         fill=DIM, font=mono(10))
        self._place(0)

    def _place(self, jitter):
        y = S(31)
        ox = S(4) + jitter
        self.coords(self.layers[0], S(6) - S(2) - ox / 2, y)
        self.coords(self.layers[1], S(6) + S(2) + ox / 2, y + (S(1) if jitter else 0))
        self.coords(self.layers[2], S(6), y)

    def tick(self):
        self._place(random.choice([-S(9), S(7), S(12)]) if random.random() < 0.04 else 0)


def neon_section(master, title, accent, idx):
    f = tk.Frame(master, bg=PANEL, highlightthickness=1,
                 highlightbackground=blend(accent, PANEL, 0.7), padx=S(6), pady=S(3))
    head = tk.Frame(f, bg=PANEL)
    head.pack(fill="x")
    tk.Label(head, text="▌" + title, bg=PANEL, fg=accent, font=nfont(11.5)).pack(side="left")
    tk.Label(head, text=f"//{idx:02d}", bg=PANEL, fg=DIM, font=mono(8.5)).pack(side="right")
    body = tk.Frame(f, bg=PANEL)
    body.pack(anchor="w")
    return f, body


# --------------------------------------------------------------------------- #
#  Panel
# --------------------------------------------------------------------------- #
LAYOUT = [
    [("OSC A", CYAN, ["a_wave", "a_oct", "a_semi", "a_uni", "a_det", "a_level"]),
     ("OSC B", MAGENTA, ["b_wave", "b_oct", "b_semi", "b_fine", "b_uni", "b_det", "b_level"]),
     ("MIX // MOD", VIOLET, ["fm", "ring", "sub", "noise", "spread"])],
    [("FILTER", YELLOW, ["f_type", "cutoff", "res", "f_env", "f_key", "f_drive"]),
     ("AMP ENV", LIME, ["amp_a", "amp_d", "amp_s", "amp_r"]),
     ("MOD ENV", ORANGE, ["mod_a", "mod_d", "mod_s", "mod_r", "pitch_env"]),
     "VISOR"],
    [("LFO", CYAN, ["lfo_wave", "lfo_sync", "lfo_rate", "lfo_cut", "lfo_pitch", "lfo_morph",
                    "lfo_amp"]),
     ("FX RACK", VIOLET, ["dirt", "crush", "chorus", "dly_div", "dly_fb", "dly_mix",
                          "rev_size", "rev_mix", "pump"]),
     ("MASTER", YELLOW, ["bpm", "glide", "voice_mode", "volume"])],
    [("ARPEGGIATOR", MAGENTA, ["arp_on", "arp_mode", "arp_rate", "arp_oct", "arp_gate",
                               "arp_swing", "arp_len", "arp_latch"]),
     "STEPS"],
]


class NeonPanel(tk.Frame):
    title = "NX-9 NEONCORE"
    accent = MAGENTA

    def __init__(self, master, app):
        super().__init__(master, bg=BG)
        self.app = app
        self.engine = NeonEngine()
        self.knobs = {}
        self.cat = "LEAD"
        self.name = None
        self.modified = False
        self._build()
        self.load(self.cat, PR.names_in(self.cat)[0])

    # ------------------------------------------------------------ build
    def _build(self):
        head = tk.Frame(self, bg=BG, padx=S(12), pady=S(6))
        head.pack(fill="x")
        self.title_canvas = GlitchTitle(head)
        self.title_canvas.pack(side="left")
        browser = tk.Frame(head, bg=BG)
        browser.pack(side="right")
        chips = tk.Frame(browser, bg=BG)
        chips.pack(anchor="e")
        self.chips = {}
        for cat in PR.CATEGORIES:
            col = CAT_COLORS[cat]
            lb = tk.Label(chips, text=cat, bg=BG, fg=col, font=nfont(9.5), padx=S(6),
                          pady=S(1), cursor="hand2", highlightthickness=1,
                          highlightbackground=blend(col, BG, 0.65))
            lb.pack(side="left", padx=S(2))
            lb.bind("<Button-1>", lambda e, c=cat: self.pick_category(c))
            self.chips[cat] = lb
        row = tk.Frame(browser, bg=BG)
        row.pack(anchor="e", pady=(S(6), 0))
        NeonButton(row, "◀", lambda: self.step(-1)).pack(side="left")
        self.name_var = tk.StringVar()
        self.name_lbl = tk.Label(row, textvariable=self.name_var, width=30, bg="#05040a", fg=CYAN,
                                 font=mono(14, "bold"), padx=S(8), pady=S(3), anchor="w")
        self.name_lbl.pack(side="left", padx=S(3))
        NeonButton(row, "▶", lambda: self.step(1)).pack(side="left")
        self.list_btn = tk.Menubutton(row, text="LIST ▾", bg="#141126", fg=CYAN,
                                      activebackground=blend(CYAN, BG, 0.6), relief="flat",
                                      font=nfont(10.5), padx=S(9), pady=S(3), takefocus=0,
                                      cursor="hand2", highlightthickness=1)
        self.list_menu = tk.Menu(self.list_btn, tearoff=0, bg="#100d1c", fg=TEXT,
                                 activebackground=MAGENTA, activeforeground="#000",
                                 font=nfont(10, "normal"))
        self.list_btn["menu"] = self.list_menu
        self.list_btn.pack(side="left", padx=(S(8), S(2)))
        NeonButton(row, "SAVE", self.save, YELLOW).pack(side="left", padx=S(2))
        NeonButton(row, "RND", self.randomize, LIME).pack(side="left", padx=S(2))
        NeonButton(row, "MUTATE", self.mutate, VIOLET).pack(side="left", padx=S(2))
        NeonButton(row, "PANIC", self.app.panic, MAGENTA).pack(side="left", padx=(S(8), 0))

        face = tk.Frame(self, bg=BG, padx=S(10))
        face.pack(fill="x")
        idx = 1
        for row_spec in LAYOUT:
            rowf = tk.Frame(face, bg=BG)
            rowf.pack(fill="x", pady=S(3), anchor="w")
            for item in row_spec:
                if item == "VISOR":
                    sec, body = neon_section(rowf, "VISOR", CYAN, idx)
                    self.visor = Visor(body, 330, 100)
                    self.visor.pack(pady=(S(2), S(2)))
                elif item == "STEPS":
                    sec, body = neon_section(rowf, "STEP PATTERN   click: ON › ACCENT › +OCT   "
                                                   "right-click: off", MAGENTA, idx)
                    self.grid = StepGrid(body, self.engine.values, self.on_param)
                    self.grid.pack(pady=(S(4), S(2)))
                    tools = tk.Frame(body, bg=PANEL)
                    tools.pack(anchor="w", pady=(S(2), S(2)))
                    for label, fn in (("CLEAR", self._pat_clear), ("ALL ON", self._pat_all),
                                      ("RANDOM", self._pat_rand), ("SHIFT ›", self._pat_shift)):
                        NeonButton(tools, label, fn, MAGENTA).pack(side="left", padx=(0, S(4)))
                else:
                    title, accent, keys = item
                    sec, body = neon_section(rowf, title, accent, idx)
                    for k in keys:
                        p = PARAM_MAP[k]
                        kn = NeonKnob(body, p, p.default, self.on_param, accent)
                        kn.pack(side="left")
                        self.knobs[k] = kn
                sec.pack(side="left", padx=S(3), anchor="n", fill="y")
                idx += 1

        bed = tk.Frame(self, bg="#050409", padx=S(12), pady=S(10))
        bed.pack(fill="x", pady=(S(8), 0))
        ctrl = tk.Frame(bed, bg="#050409")
        ctrl.pack(side="left", padx=(0, S(14)), anchor="n")
        tk.Label(ctrl, text="OCTAVE", bg="#050409", fg=TEXT, font=nfont(10.5)).pack()
        orow = tk.Frame(ctrl, bg="#050409")
        orow.pack(pady=S(4))
        NeonButton(orow, "◀", lambda: self.app.shift_octave(-1)).pack(side="left")
        self.oct_var = tk.StringVar()
        tk.Label(orow, textvariable=self.oct_var, width=3, bg="#000", fg=MAGENTA,
                 font=mono(16, "bold")).pack(side="left", padx=S(4))
        NeonButton(orow, "▶", lambda: self.app.shift_octave(1)).pack(side="left")
        tk.Label(ctrl, text="← / → keys\nEsc = panic", bg="#050409", fg=DIM,
                 font=mono(9)).pack(pady=(S(6), 0))

        theme = dict(white="#15122a", black="#07060d", outline="#2e2850", black_outline="#3a3360",
                     white_label=CYAN, black_label=MAGENTA, oct_label=DIM, hi=MAGENTA,
                     bg="#050409")
        self.keyboard = W.Keyboard(bed, N_KEYS, KEY_LABELS, self.app.on_screen_key, theme=theme)
        self.keyboard.pack(side="left")

    # ------------------------------------------------------------ presets
    def _refresh_chips(self):
        for cat, lb in self.chips.items():
            col = CAT_COLORS[cat]
            on = cat == self.cat
            lb.configure(bg=col if on else BG, fg=BG if on else col)

    def _refresh_list(self):
        self.list_menu.delete(0, "end")
        names = PR.names_in(self.cat)
        if not names:
            self.list_menu.add_command(label="(no presets yet — press SAVE)", state="disabled")
        for n in names:
            self.list_menu.add_command(label=n, command=lambda n=n: self.load(self.cat, n))

    def _show_name(self):
        col = CAT_COLORS[self.cat]
        name = self.name or "—"
        self.name_var.set(f"{self.cat} // {name.upper()}" + (" *" if self.modified else ""))
        self.name_lbl.configure(fg=col)

    def apply_values(self, values):
        for k, v in values.items():
            self.engine.set(k, v)
            if k in self.knobs:
                self.knobs[k].set_value(v)
        self.grid.refresh()

    def load(self, cat, name):
        try:
            values = PR.load(cat, name)
        except Exception as e:
            messagebox.showerror("Preset", f"Could not load '{name}': {e}")
            return
        self.app.panic()
        values["volume"] = self.engine.values["volume"]   # master volume stays where you set it
        self.cat, self.name, self.modified = cat, name, False
        self.apply_values(values)
        self._refresh_chips()
        self._refresh_list()
        self._show_name()

    def pick_category(self, cat):
        names = PR.names_in(cat)
        if names:
            self.load(cat, names[0])
        else:
            self.cat = cat
            self._refresh_chips()
            self._refresh_list()
            self._show_name()

    def step(self, d):
        names = PR.names_in(self.cat)
        if not names:
            return
        i = names.index(self.name) if self.name in names else -d
        self.load(self.cat, names[(i + d) % len(names)])

    def save(self):
        self.app.panic()
        name = simpledialog.askstring("Save NX-9 preset", "Preset name:",
                                      initialvalue=self.name or "My Patch", parent=self)
        if not name:
            return
        saved = PR.save(name, self.engine.values)
        self.cat, self.name, self.modified = PR.USER_CAT, saved, False
        self._refresh_chips()
        self._refresh_list()
        self._show_name()

    def randomize(self):
        self.app.panic()
        self.apply_values(PR.randomize(self.engine.values))
        self.name, self.modified = "random patch", True
        self._show_name()

    def mutate(self):
        self.apply_values(PR.mutate(self.engine.values))
        self.modified = True
        self._show_name()

    # ------------------------------------------------------------ pattern tools
    def _set_steps(self, states):
        for i, s in enumerate(states):
            self.on_param(f"st{i}", float(s))
        self.grid.refresh()

    def _pat_clear(self):
        self._set_steps([0] * N_STEPS)

    def _pat_all(self):
        self._set_steps([1] * N_STEPS)

    def _pat_rand(self):
        self._set_steps([random.choice([0, 1, 1, 1, 2, 3]) for _ in range(N_STEPS)])

    def _pat_shift(self):
        n = int(self.engine.values["arp_len"])
        cur = [int(self.engine.values[f"st{i}"]) for i in range(N_STEPS)]
        self._set_steps(cur[n - 1:n] + cur[:n - 1] + cur[n:])

    # ------------------------------------------------------------ app hooks
    def on_param(self, key, value):
        self.engine.set(key, value)
        if key == "arp_len":
            self.grid.refresh()
        if not self.modified:
            self.modified = True
            self._show_name()

    def set_octave(self, octave):
        self.oct_var.set(str(octave))
        self.keyboard.set_octave_labels(octave)

    def tick(self, sr):
        self.visor.draw(self.engine.get_scope(), sr)
        self.title_canvas.tick()
        on = self.engine.values["arp_on"] >= 0.5
        playing = self.engine.arp_ui_step if on else -1
        if playing != self.grid.playing:
            self.grid.refresh(playing)
