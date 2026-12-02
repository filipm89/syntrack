"""DUSTWAVE C-60 front panel — cassette deck theme."""
import math
import tkinter as tk
import tkinter.font as tkfont

import numpy as np

from .. import widgets as W
from ..panel_base import PresetPanel, blend
from ..widgets import S
from .engine import TapeEngine
from .params import PARAM_MAP
from .presets import LIB

BG = "#d6c8ad"
PANEL = "#efe4cd"
TEXT = "#3b2f25"
DIM = "#8a7a66"
ORANGE = "#d9662f"
TEAL = "#2c8580"
MUSTARD = "#c9951a"
RED = "#b8413a"
BROWN = "#6e4426"


def tfont(size, weight="bold"):
    return ("Segoe UI", -S(size), weight)


def script_font(size):
    fams = set(tkfont.families())
    fam = next((f for f in ("Segoe Script", "Ink Free", "Georgia") if f in fams), "TkDefaultFont")
    return (fam, -S(size), "bold")


class TapeKnob(W.Knob):
    W, H, R, CY = 60, 78, 16, 39
    BG = PANEL

    def __init__(self, master, param, value, on_change, accent=ORANGE):
        self.accent = accent
        super().__init__(master, param, value, on_change)

    def _draw_static(self):
        cx, cy, r = self.cx, self.cy, self.r
        self.create_text(cx, S(7), text=self.p.label, fill=TEXT, font=tfont(9))
        steps = self.p.steps()
        ticks = steps if 1 < steps <= 12 else 11
        for i in range(ticks):
            a = self._ang(i / (ticks - 1))
            x0, y0 = self._pt(a, r + S(4))
            x1, y1 = self._pt(a, r + S(7))
            self.create_line(x0, y0, x1, y1, fill=DIM, width=max(1, S(1.3)))
        self.arc = self.create_arc(cx - r - S(2), cy - r - S(2), cx + r + S(2), cy + r + S(2),
                                   style="arc", outline=self.accent, width=S(2.5), start=0,
                                   extent=0)
        self.create_oval(cx - r, cy - r, cx + r, cy + r, fill="#c8b998", outline="#9c8c6c",
                         width=S(1))                                     # chrome-ish skirt
        rc = r * 0.74
        self.create_oval(cx - rc, cy - rc, cx + rc, cy + rc, fill="#2b2420", outline="#120e0c")
        self.pointer = self.create_line(0, 0, 0, 0, fill="#f4ead4", width=S(2.4),
                                        capstyle="round")
        self.text = self.create_text(cx, S(self.H - 9), text="", fill=self.accent,
                                     font=("Consolas", -S(9.5), "bold"))

    def update_view(self):
        super().update_view()
        a = self._ang(self.norm)
        x0, y0 = self._pt(a, self.r * 0.15)
        x1, y1 = self._pt(a, self.r * 0.7)
        self.coords(self.pointer, x0, y0, x1, y1)


class Cassette(tk.Canvas):
    def __init__(self, master, w=380, h=150):
        super().__init__(master, width=S(w), height=S(h), bg=PANEL, highlightthickness=0)
        self.w, self.h = S(w), S(h)
        W_, H_ = self.w, self.h
        m = S(6)
        self._rrect(m, m, W_ - m, H_ - m, S(12), fill="#2a2522", outline="#151210")
        # label
        lx0, ly0, lx1, ly1 = S(22), S(14), W_ - S(22), H_ - S(42)
        self._rrect(lx0, ly0, lx1, ly1, S(6), fill="#f3e8cf", outline="")
        for i, col in enumerate((ORANGE, MUSTARD, RED)):
            y = ly0 + S(8) + i * S(6)
            self.create_rectangle(lx0, y, lx1, y + S(4), fill=col, outline="")
        self.create_text(lx0 + S(10), ly0 + S(36), text="dustwave", anchor="w", fill=TEXT,
                         font=script_font(16))
        self.create_text(lx1 - S(10), ly0 + S(36), text="C-60  side A", anchor="e", fill=DIM,
                         font=tfont(9, "normal"))
        # tape window with reels
        wx0, wy0, wx1, wy1 = W_ * 0.27, ly1 - S(36), W_ * 0.73, ly1 - S(4)
        self.create_rectangle(wx0, wy0, wx1, wy1, fill="#17120f", outline="#5a4e44")
        self.reels = []
        cy = (wy0 + wy1) / 2
        for i, cx in enumerate((W_ * 0.34, W_ * 0.66)):
            pack = S(17) if i == 0 else S(11)
            self.create_oval(cx - pack, cy - pack, cx + pack, cy + pack, fill="#4b3326",
                             outline="")
            rr = S(10)
            self.create_oval(cx - rr, cy - rr, cx + rr, cy + rr, fill="#e9e1d1", outline="#888")
            spokes = [self.create_line(0, 0, 0, 0, fill="#555", width=S(2)) for _ in range(3)]
            self.reels.append((cx, cy, rr, spokes))
        self.create_line(W_ * 0.34, wy1 - S(2), W_ * 0.66, wy1 - S(2), fill="#4b3326", width=S(2))
        # bottom trapezoid + screws
        self.create_polygon(W_ * 0.2, H_ - m, W_ * 0.26, H_ - S(34), W_ * 0.74, H_ - S(34),
                            W_ * 0.8, H_ - m, fill="#3a3330", outline="#151210")
        for x, y in ((S(16), S(16)), (W_ - S(16), S(16)), (S(16), H_ - S(16)),
                     (W_ - S(16), H_ - S(16)), (W_ / 2, H_ - S(16))):
            self.create_oval(x - S(3), y - S(3), x + S(3), y + S(3), fill="#8a8178", outline="")
        self.angle = 0.0
        self.tick(0.0, 0.0)

    def _rrect(self, x0, y0, x1, y1, r, **kw):
        pts = [x0 + r, y0, x1 - r, y0, x1, y0, x1, y0 + r, x1, y1 - r, x1, y1, x1 - r, y1,
               x0 + r, y1, x0, y1, x0, y1 - r, x0, y0 + r, x0, y0]
        return self.create_polygon(pts, smooth=True, **kw)

    def tick(self, wow_now, wow_amt):
        self.angle += 0.11 * (1.0 + wow_amt * 0.6 * wow_now)
        for k, (cx, cy, rr, spokes) in enumerate(self.reels):
            speed = 1.0 if k == 0 else 1.45            # smaller pack spins faster
            for j, ln in enumerate(spokes):
                a = self.angle * speed + j * 2 * math.pi / 3
                self.coords(ln, cx + 3 * math.cos(a), cy + 3 * math.sin(a),
                            cx + rr * 0.9 * math.cos(a), cy + rr * 0.9 * math.sin(a))


class VUMeter(tk.Canvas):
    def __init__(self, master, w=190, h=150):
        super().__init__(master, width=S(w), height=S(h), bg=PANEL, highlightthickness=0)
        self.w, self.h = S(w), S(h)
        m = S(6)
        self.create_rectangle(m, m, self.w - m, self.h - m, fill="#f6edcf", outline="#7a6a50",
                              width=S(2))
        self.cx, self.cy, self.r = self.w / 2, self.h * 0.88, min(self.w * 0.36, self.h * 0.58)
        for db in (-20, -10, -7, -5, -3, -2, -1, 0, 1, 2, 3):
            a = self._ang(db)
            x0, y0 = self._pt(a, self.r)
            x1, y1 = self._pt(a, self.r - S(8))
            self.create_line(x0, y0, x1, y1, fill=RED if db > 0 else TEXT, width=S(1.5))
            if db in (-20, -10, -5, 0, 3):
                x, y = self._pt(a, self.r + S(9))
                self.create_text(x, y, text=str(db) if db <= 0 else f"+{db}",
                                 fill=RED if db > 0 else TEXT, font=tfont(8, "normal"))
        a0, a1 = self._ang(0), self._ang(3)
        self.create_arc(self.cx - self.r, self.cy - self.r, self.cx + self.r, self.cy + self.r,
                        start=90 - a1, extent=a1 - a0, style="arc", outline=RED, width=S(4))
        self.create_text(self.cx, self.cy - self.r * 0.42, text="VU", fill=TEXT, font=tfont(14))
        self.needle = self.create_line(0, 0, 0, 0, fill="#1b1512", width=S(2))
        self.create_oval(self.cx - S(5), self.cy - S(5), self.cx + S(5), self.cy + S(5),
                         fill="#2a2420", outline="")
        self.val = -20.0
        self.draw(0.0)

    def _ang(self, db):
        return -50 + 100 * (min(max(db, -20), 3) + 20) / 23

    def _pt(self, deg, r):
        t = math.radians(deg)
        return self.cx + r * math.sin(t), self.cy - r * math.cos(t)

    def draw(self, rms):
        db = 20 * math.log10(rms + 1e-5) + 12        # ~0 VU around -12 dBFS RMS
        self.val += (db - self.val) * (0.35 if db > self.val else 0.12)
        x, y = self._pt(self._ang(self.val), self.r - S(4))
        self.coords(self.needle, self.cx, self.cy, x, y)


class TapePanel(PresetPanel):
    title = "DUSTWAVE C-60"
    accent = ORANGE
    PR = LIB
    PARAM_MAP = PARAM_MAP
    knob_class = TapeKnob
    theme = dict(
        bg=BG, panel=PANEL, text=TEXT, dim=DIM, accent="#c4561f", btn_bg=PANEL, name_bg="#2a2420",
        name_font=("Consolas", -S(14), "bold"), btn_font=tfont(10.5), chip_font=tfont(9.5),
        section_font=tfont(11.5), border=1, edge_mix=0.4, keybed="#3a2a1f",
        keybed_text="#efe4cd",
        cat_colors={"KEYS": ORANGE, "CHORDS": MUSTARD, "PADS": TEAL, "MUSICBOX": RED,
                    "ORGAN": BROWN, "WORN OUT": "#7b6a8f", "USER": TEAL},
        keys=dict(white="#f6efe0", black="#2a221c", outline="#a89a80", black_outline="#000",
                  white_label=BROWN, black_label="#d8c9a8", oct_label=DIM, hi=ORANGE,
                  bg="#3a2a1f"),
    )
    LAYOUT = [
        [("SOURCE", ORANGE, ["source", "oct", "bright", "detune", "tone"]),
         ("ENVELOPE", TEAL, ["amp_a", "amp_d", "amp_s", "amp_r"]),
         "DECK"],
        [("TAPE MACHINE", RED, ["wow", "flutter", "drive", "age", "hiss", "crackle", "dropout",
                                "sampler"]),
         ("CHORD MEMORY", MUSTARD, ["chord", "strum", "human"]),
         ("ROOM", TEAL, ["room", "room_size", "volume"])],
    ]

    def make_engine(self):
        return TapeEngine()

    def build_title(self, head):
        c = tk.Canvas(head, width=S(430), height=S(62), bg=BG, highlightthickness=0)
        c.pack(side="left")
        for i, col in enumerate((ORANGE, MUSTARD, RED, TEAL)):
            c.create_rectangle(S(4), S(10) + i * S(11), S(30), S(17) + i * S(11), fill=col,
                               outline="")
        c.create_text(S(40), S(26), text="dustwave", anchor="w", fill=TEXT,
                      font=script_font(30))
        c.create_text(S(246), S(28), text="C-60", anchor="w", fill=ORANGE, font=tfont(22))
        c.create_text(S(42), S(52), text="LO-FI TAPE KEYS  ·  CHORD MEMORY  ·  HISS & CRACKLE",
                      anchor="w", fill=DIM, font=tfont(9.5, "normal"))

    def special(self, name, parent):
        sec, body = self.section(parent, "DECK", BROWN)
        self.cassette = Cassette(body)
        self.cassette.pack(side="left")
        self.vu = VUMeter(body)
        self.vu.pack(side="left", padx=(S(8), 0))
        return sec

    def tick(self, sr):
        e = self.engine
        self.cassette.tick(e.wow_now, e.values["wow"])
        self.vu.draw(e.level)
