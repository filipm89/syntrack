"""PXL-8 front panel — 8-bit console theme with drawable macro grids."""
import tkinter as tk

import numpy as np

from .. import widgets as W
from ..panel_base import PresetPanel, blend
from ..widgets import S
from .engine import ChipEngine
from .params import PARAM_MAP, N_MAC, ARP_RANGE
from .presets import LIB

BG = "#1b1a2a"
PANEL = "#24223a"
TEXT = "#e9e6ff"
DIM = "#7d79a8"
LCD0, LCD1, LCD2, LCD3 = "#0f380f", "#306230", "#8bac0f", "#9bbc0f"
GREEN = "#8bd450"
RED = "#ff4f69"
YELLOW = "#ffd23f"
BLUE = "#3fa7ff"
PURPLE = "#b07cff"


def pfont(size, weight="bold"):
    return ("Consolas", -S(size), weight)


class PixelKnob(W.Knob):
    """Knob with a ring of square 'LED' segments."""
    W, H, R, CY = 60, 76, 15, 38
    BG = PANEL
    LEDS = 13

    def __init__(self, master, param, value, on_change, accent=GREEN):
        self.accent = accent
        super().__init__(master, param, value, on_change)

    def _draw_static(self):
        cx, cy, r = self.cx, self.cy, self.r
        self.create_text(cx, S(7), text=self.p.label, fill=TEXT, font=pfont(9.5))
        self.leds = []
        d = S(2.4)
        for i in range(self.LEDS):
            x, y = self._pt(self._ang(i / (self.LEDS - 1)), r + S(5))
            self.leds.append(self.create_rectangle(x - d, y - d, x + d, y + d, outline=""))
        k = r * 0.78
        pts = []
        for j in range(8):
            a = np.pi / 8 + j * np.pi / 4
            pts += [cx + k * np.cos(a), cy + k * np.sin(a)]
        self.create_polygon(pts, fill="#34314f", outline="#4a4670", width=S(1.5))
        self.pointer = self.create_rectangle(0, 0, 0, 0, fill=self.accent, outline="")
        self.text = self.create_text(cx, S(self.H - 9), text="", fill=self.accent, font=pfont(9.5))

    def update_view(self):
        n = self.norm
        if self.bipolar:
            lo, hi = sorted((0.5, n))
        else:
            lo, hi = 0.0, n
        for i, it in enumerate(self.leds):
            pos = i / (self.LEDS - 1)
            on = lo - 1e-6 <= pos <= hi + 1e-6 and not (self.bipolar and abs(n - 0.5) < 0.02
                                                         and pos != 0.5)
            self.itemconfigure(it, fill=self.accent if on else "#3a3758")
        x, y = self._pt(self._ang(n), self.r * 0.5)
        d = S(2.8)
        self.coords(self.pointer, x - d, y - d, x + d, y + d)
        self.itemconfigure(self.text, text=self.p.text(self.value))


class MacroGrid(tk.Canvas):
    """Draw a 16-step macro with the mouse. Left-drag sets values, right-click resets."""

    def __init__(self, master, values, prefix, lo, hi, reset, on_change, height=112,
                 labels=None):
        self.cw = S(17)
        super().__init__(master, width=self.cw * N_MAC + S(26), height=S(height), bg=LCD0,
                         highlightthickness=S(2), highlightbackground="#4a4670",
                         cursor="pencil")
        self.values, self.prefix, self.lo, self.hi = values, prefix, lo, hi
        self.reset, self.on_change = reset, on_change
        self.h = S(height)
        self.x0 = S(24)
        self.rows = hi - lo + 1
        self.ch = (self.h - S(6)) / self.rows
        self.len = N_MAC
        self.play = -1
        self.zero_y = self._y(0) if lo < 0 else self.h - S(3)
        for i in range(N_MAC):            # column guides
            x = self.x0 + i * self.cw
            self.create_line(x, 0, x, self.h, fill="#164716" if i % 4 else "#1f5a1f")
        if lo < 0:
            self.create_line(self.x0, self.zero_y, self.x0 + N_MAC * self.cw, self.zero_y,
                             fill=LCD1, width=S(1.5))
        for v, txt in (labels or []):
            self.create_text(S(12), self._y(v) + self.ch / 2, text=txt, fill=LCD2,
                             font=pfont(8.5))
        self.bars = [self.create_rectangle(0, 0, 0, 0, outline="") for _ in range(N_MAC)]
        self.head = self.create_rectangle(0, 0, 0, 0, outline=LCD3, width=S(2))
        self.bind("<Button-1>", self._draw_at)
        self.bind("<B1-Motion>", self._draw_at)
        self.bind("<Button-3>", self._reset_at)
        self.refresh()

    def _y(self, v):
        return S(3) + (self.hi - v) * self.ch

    def _col_val(self, e):
        col = int((e.x - self.x0) // self.cw)
        val = self.hi - int((e.y - S(3)) // self.ch)
        return col, min(max(val, self.lo), self.hi)

    def _draw_at(self, e):
        col, val = self._col_val(e)
        if 0 <= col < N_MAC and self.values[f"{self.prefix}{col}"] != val:
            self.on_change(f"{self.prefix}{col}", float(val))
            self.refresh()

    def _reset_at(self, e):
        col, _ = self._col_val(e)
        if 0 <= col < N_MAC:
            self.on_change(f"{self.prefix}{col}", float(self.reset))
            self.refresh()

    def refresh(self, length=None, play=None):
        if length is not None:
            self.len = length
        if play is not None:
            self.play = play
        for i, it in enumerate(self.bars):
            v = self.values[f"{self.prefix}{i}"]
            x = self.x0 + i * self.cw + S(2)
            if self.lo < 0:
                y0, y1 = sorted((self.zero_y, self._y(v) + (self.ch if v < 0 else 0)))
                if v == 0:
                    y0, y1 = self.zero_y - S(1), self.zero_y + S(1)
            else:
                y0, y1 = self._y(v), self.h - S(3)
            col = (LCD3 if i == self.play else LCD2) if i < self.len else LCD1
            self.coords(it, x, y0, x + self.cw - S(4), y1)
            self.itemconfigure(it, fill=col)
        if 0 <= self.play < self.len:
            x = self.x0 + self.play * self.cw
            self.coords(self.head, x, S(1), x + self.cw, self.h - S(1))
            self.itemconfigure(self.head, state="normal")
        else:
            self.itemconfigure(self.head, state="hidden")


GLYPHS = {
    "P": ["11110", "10001", "10001", "11110", "10000", "10000", "10000"],
    "X": ["10001", "10001", "01010", "00100", "01010", "10001", "10001"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "-": ["00000", "00000", "00000", "11111", "00000", "00000", "00000"],
    "8": ["01110", "10001", "10001", "01110", "10001", "10001", "01110"],
}


class PixelTitle(tk.Canvas):
    def __init__(self, master, text="PXL-8"):
        px = S(6)
        w = len(text) * 6 * px + S(260)
        super().__init__(master, width=w, height=S(62), bg=BG, highlightthickness=0)
        for layer, (dx, col) in enumerate(((S(3), PURPLE), (0, GREEN))):
            for ci, ch in enumerate(text):
                for ry, row in enumerate(GLYPHS[ch]):
                    for rx, bit in enumerate(row):
                        if bit == "1":
                            x = S(4) + dx + (ci * 6 + rx) * px
                            y = S(6) + dx + ry * px
                            self.create_rectangle(x, y, x + px - 1, y + px - 1, fill=col,
                                                  outline="")
        x = S(4) + len(text) * 6 * px + S(14)
        self.create_text(x, S(22), text="CHIP CONSOLE", anchor="w", fill=TEXT, font=pfont(17))
        self.create_text(x, S(44), text="PULSE · TRI · NOISE · WAVE · MACROS", anchor="w",
                         fill=DIM, font=pfont(10, "normal"))


class LCDScreen(tk.Canvas):
    def __init__(self, master, w=300, h=112):
        super().__init__(master, width=S(w), height=S(h), bg=LCD3, highlightthickness=S(3),
                         highlightbackground="#4a4670")
        self.w, self.h = S(w), S(h)
        self.px = S(4)
        self.create_text(S(6), S(4), text="SOUND SCREEN", anchor="nw", fill=LCD1, font=pfont(9))
        self.trace = self.create_line(0, 0, 0, 0, fill=LCD0, width=self.px)

    def draw(self, buf):
        win = 700
        search = buf[-(win + 1200):-win]
        idx = np.nonzero((search[:-1] < 0) & (search[1:] >= 0))[0]
        start = len(buf) - (win + 1200) + (int(idx[0]) if len(idx) else 0)
        seg = buf[start:start + win]
        pk = max(0.15, float(np.abs(seg).max()))
        cols = self.w // self.px
        seg = seg[np.linspace(0, len(seg) - 1, cols).astype(int)]
        ys = np.round((self.h / 2 - seg / pk * self.h * 0.36) / self.px) * self.px
        xs = np.arange(cols) * self.px
        pts = np.column_stack([np.repeat(xs, 2)[1:], np.repeat(ys, 2)[:-1]]).ravel()  # stepped
        self.coords(self.trace, *pts)


class ChipPanel(PresetPanel):
    title = "PXL-8 CHIP"
    accent = GREEN
    PR = LIB
    PARAM_MAP = PARAM_MAP
    knob_class = PixelKnob
    theme = dict(
        bg=BG, panel=PANEL, text=TEXT, dim=DIM, accent=GREEN, btn_bg="#2c2a45", name_bg=LCD0,
        name_font=pfont(14), btn_font=pfont(10.5), chip_font=pfont(10), section_font=pfont(11.5),
        title_prefix="■ ", border=2, edge_mix=0.6, keybed="#121120", keybed_text=TEXT,
        cat_colors={"LEAD": GREEN, "BASS": RED, "ARP": YELLOW, "DRUMS": BLUE, "SFX": PURPLE,
                    "ATMOS": "#5ee7d0", "USER": YELLOW},
        keys=dict(white="#c9d3ae", black="#2b2a3f", outline="#5a6440", black_outline="#000",
                  white_label=LCD0, black_label=LCD2, oct_label="#5a6440", hi=RED, bg="#121120"),
    )
    LAYOUT = [
        [("SOURCE", GREEN, ["wave", "table", "noise_mode", "oct", "fine"]),
         ("MACRO CLOCK", YELLOW, ["tick", "vol_len", "vol_loop", "arp_len", "arp_spd",
                                  "duty_len", "release"]),
         "SCREEN"],
        ["MACROS"],
        [("PITCH FX", PURPLE, ["sweep", "vib_depth", "vib_speed", "vib_delay", "glide"]),
         ("CONSOLE", BLUE, ["channels", "stereo", "lorate", "tone"]),
         ("ECHO", RED, ["echo_time", "echo_fb", "echo_mix", "volume"])],
    ]

    def make_engine(self):
        return ChipEngine()

    def build_title(self, head):
        PixelTitle(head).pack(side="left")

    def special(self, name, parent):
        if name == "SCREEN":
            sec, body = self.section(parent, "SCREEN", GREEN)
            self.screen = LCDScreen(body)
            self.screen.pack(pady=S(2))
            return sec
        sec, body = self.section(parent, "MACROS   draw with the mouse · right-click resets "
                                         "a step · LEN knobs set loop length", YELLOW)
        v = self.engine.values
        self.grids = {}
        specs = [("vm", "VOLUME  (0-15)", 0, 15, 15, [(15, "15"), (8, "8"), (0, "0")]),
                 ("am", "ARPEGGIO  (semitones)", ARP_RANGE[0], ARP_RANGE[1], 0,
                  [(12, "+12"), (7, "+7"), (0, "0"), (-12, "-12")]),
                 ("dm", "DUTY  (pulse width)", 0, 3, 2,
                  [(3, "75"), (2, "50"), (1, "25"), (0, "12")])]
        for prefix, label, lo, hi, reset, labels in specs:
            col = tk.Frame(body, bg=PANEL)
            col.pack(side="left", padx=(0, S(14)), pady=S(2))
            tk.Label(col, text=label, bg=PANEL, fg=TEXT, font=pfont(10)).pack(anchor="w")
            g = MacroGrid(col, v, prefix, lo, hi, reset, self.on_param, labels=labels)
            g.pack()
            self.grids[prefix] = g
        tools = tk.Frame(body, bg=PANEL)
        tools.pack(side="left", anchor="n", pady=(S(22), 0))
        tk.Label(tools, text="QUICK SHAPES", bg=PANEL, fg=DIM, font=pfont(9)).pack(anchor="w")
        for label, fn in (("PLUCK", self._vol_pluck), ("SWELL", self._vol_swell),
                          ("STACCATO", self._vol_stac), ("MAJ ARP", lambda: self._arp([0, 4, 7])),
                          ("MIN ARP", lambda: self._arp([0, 3, 7])),
                          ("OCT ARP", lambda: self._arp([0, 12])),
                          ("NO ARP", lambda: self._arp([0]))):
            b = tk.Label(tools, text=label, bg="#2c2a45", fg=YELLOW, font=pfont(9.5), padx=S(6),
                         pady=S(1), cursor="hand2", width=9)
            b.pack(anchor="w", pady=S(1))
            b.bind("<Button-1>", lambda e, fn=fn: fn())
        return sec

    # quick macro shapes
    def _set_macro(self, prefix, vals, len_key):
        for i in range(N_MAC):
            self.on_param(f"{prefix}{i}", float(vals[min(i, len(vals) - 1)]))
        self.on_param(len_key, float(len(vals)))
        self.knobs[len_key].set_value(len(vals))
        self.after_values()

    def _vol_pluck(self):
        self._set_macro("vm", [15, 12, 10, 8, 7, 6, 5, 4, 3, 2, 1, 0], "vol_len")

    def _vol_swell(self):
        self._set_macro("vm", [2, 4, 6, 8, 10, 11, 12, 13, 14, 14], "vol_len")

    def _vol_stac(self):
        self._set_macro("vm", [15, 13, 0], "vol_len")

    def _arp(self, notes):
        self._set_macro("am", notes, "arp_len")

    # hooks
    def after_values(self):
        if hasattr(self, "grids"):
            self._grid_refresh(force=True)

    def on_param(self, key, value):
        super().on_param(key, value)
        if key in ("vol_len", "arp_len", "duty_len", "vol_loop", "arp_spd"):
            self._grid_refresh(force=True)

    def _grid_refresh(self, force=False):
        v = self.engine.values
        t = self.engine.ui_tick
        vl, al, dl = int(v["vol_len"]), int(v["arp_len"]), int(v["duty_len"])
        if t < 0:
            pos = (-1, -1, -1)
        else:
            pos = (t % vl if v["vol_loop"] >= 0.5 else min(t, vl - 1),
                   (t // int(v["arp_spd"])) % al, t % dl)
        if force or pos != getattr(self, "_last_pos", None):
            self._last_pos = pos
            self.grids["vm"].refresh(vl, pos[0])
            self.grids["am"].refresh(al, pos[1])
            self.grids["dm"].refresh(dl, pos[2])

    def tick(self, sr):
        self.screen.draw(self.engine.get_scope())
        self._grid_refresh()
