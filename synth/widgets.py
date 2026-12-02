"""Custom Tk canvas widgets: rotary knob, piano keyboard, oscilloscope, wood cheek."""
import math
import random
import tkinter as tk

import numpy as np

# ---- palette (vintage analog synth) ----
WOOD = "#6b3d22"
PANEL = "#151515"
PANEL_EDGE = "#2c2c2c"
CREAM = "#eadfc6"
CREAM_DIM = "#8f877a"
AMBER = "#ff9a2e"
KNOB = "#0e0e0e"
KNOB_EDGE = "#3d3d3d"
KNOB_CAP = "#232323"

UI_SCALE = 1.0


def S(x):
    """Scale a pixel dimension by the UI scale (DPI-aware)."""
    return int(round(x * UI_SCALE))


def font(size, weight="bold", family="Segoe UI"):
    return (family, -S(size), weight)


class Knob(tk.Canvas):
    """Vintage-style rotary knob. Drag vertically (Shift = fine), mouse wheel,
    double-click to reset to default."""

    W, H, R, CY = 66, 84, 19, 44
    BG = PANEL

    def __init__(self, master, param, value, on_change, **kw):
        super().__init__(master, width=S(self.W), height=S(self.H), bg=self.BG,
                         highlightthickness=0, cursor="sb_v_double_arrow", **kw)
        self.p = param
        self.on_change = on_change
        self.norm = param.to_norm(value)
        self.value = value
        self._drag = None
        self.cx, self.cy, self.r = S(self.W / 2), S(self.CY), S(self.R)
        self.bipolar = param.lo < 0 < param.hi and not param.options
        self._draw_static()
        self.update_view()
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._motion)
        self.bind("<ButtonRelease-1>", lambda e: setattr(self, "_drag", None))
        self.bind("<Double-Button-1>", lambda e: self.set_value(self.p.default, notify=True))
        self.bind("<MouseWheel>", self._wheel)

    # geometry helpers: angle 0 = 12 o'clock, clockwise positive
    def _pt(self, deg, r):
        t = math.radians(deg)
        return self.cx + r * math.sin(t), self.cy - r * math.cos(t)

    def _ang(self, n):
        return -135 + 270 * n

    def _draw_static(self):
        cx, cy, r = self.cx, self.cy, self.r
        self.create_text(cx, S(8), text=self.p.label, fill=CREAM, font=font(9.5))
        steps = self.p.steps()
        ticks = steps if 1 < steps <= 12 else 11
        for i in range(ticks):
            a = self._ang(i / (ticks - 1))
            x0, y0 = self._pt(a, r + S(4))
            x1, y1 = self._pt(a, r + S(7))
            self.create_line(x0, y0, x1, y1, fill=CREAM_DIM, width=max(1, S(1.2)))
        self.arc = self.create_arc(cx - r - S(3), cy - r - S(3), cx + r + S(3), cy + r + S(3),
                                   style="arc", outline=AMBER, width=S(2.5), start=0, extent=0)
        self.create_oval(cx - r, cy - r, cx + r, cy + r, fill=KNOB, outline=KNOB_EDGE, width=S(1.5))
        rc = r * 0.68
        self.create_oval(cx - rc, cy - rc, cx + rc, cy + rc, fill=KNOB_CAP, outline="#2f2f2f")
        self.pointer = self.create_line(0, 0, 0, 0, fill=CREAM, width=S(2.6), capstyle="round")
        self.text = self.create_text(cx, S(self.H - 9), text="", fill=AMBER, font=font(9, "normal", "Consolas"))

    def update_view(self):
        a = self._ang(self.norm)
        x0, y0 = self._pt(a, self.r * 0.25)
        x1, y1 = self._pt(a, self.r * 0.92)
        self.coords(self.pointer, x0, y0, x1, y1)
        start = self._ang(0.5) if self.bipolar else self._ang(0)
        lo, hi = sorted((start, a))
        if hi - lo < 0.5:
            self.itemconfigure(self.arc, state="hidden")
        else:
            self.itemconfigure(self.arc, state="normal", start=90 - hi, extent=hi - lo)
        self.itemconfigure(self.text, text=self.p.text(self.value))

    def set_value(self, value, notify=False):
        self.value = self.p.from_norm(self.p.to_norm(value))
        self.norm = self.p.to_norm(self.value)
        self.update_view()
        if notify:
            self.on_change(self.p.key, self.value)

    def _set_norm(self, n):
        n = min(max(n, 0.0), 1.0)
        v = self.p.from_norm(n)
        changed = v != self.value
        self.value = v
        self.norm = self.p.to_norm(v) if self.p.discrete else n
        self.update_view()
        if changed:
            self.on_change(self.p.key, v)

    def _press(self, e):
        self._drag = (e.y, self.norm)

    def _motion(self, e):
        if not self._drag:
            return
        y0, n0 = self._drag
        sens = S(900) if e.state & 0x0001 else S(170)      # Shift = fine
        if self.p.discrete:
            sens = S(60) * max(1, 10 / max(2, self.p.steps()))
        self._set_norm(n0 + (y0 - e.y) / sens)

    def _wheel(self, e):
        d = 1 if e.delta > 0 else -1
        if self.p.discrete:
            self._set_norm(self.norm + d / (self.p.steps() - 1))
        else:
            self._set_norm(self.norm + d * (0.004 if e.state & 0x0001 else 0.02))


class Keyboard(tk.Canvas):
    """On-screen piano. Labels show which computer key plays each note."""

    WHITE_W, WHITE_H, BLACK_W, BLACK_H = 44, 150, 28, 92
    BLACK_PCS = {1, 3, 6, 8, 10}

    THEME = dict(white="#f4efe4", black="#161616", outline="#555", black_outline="#000",
                 white_label="#6d6558", black_label="#9a9a9a", oct_label="#b0a690",
                 hi=AMBER, bg="#000")

    def __init__(self, master, n_semis, labels, on_note, theme=None, **kw):
        self.n = n_semis
        self.t = dict(self.THEME, **(theme or {}))
        whites = [i for i in range(n_semis) if i % 12 not in self.BLACK_PCS]
        super().__init__(master, width=S(self.WHITE_W) * len(whites) + 1,
                         height=S(self.WHITE_H) + 1, bg=self.t["bg"], highlightthickness=0, **kw)
        self.labels = labels       # offset -> text
        self.on_note = on_note     # (offset, is_on)
        self.items = {}
        self.base_name = "C3"
        self._mouse = None
        self.last_vel = None
        self._draw()
        self.bind("<ButtonPress-1>", self._m_press)
        self.bind("<B1-Motion>", self._m_move)
        self.bind("<ButtonRelease-1>", self._m_release)

    def _draw(self):
        ww, wh, bw, bh = S(self.WHITE_W), S(self.WHITE_H), S(self.BLACK_W), S(self.BLACK_H)
        x = 0
        self.white_x = {}
        for i in range(self.n):
            if i % 12 in self.BLACK_PCS:
                continue
            t = self.t
            r = self.create_rectangle(x, 0, x + ww, wh, fill=t["white"], outline=t["outline"])
            self.items[i] = (r, t["white"])
            self.create_text(x + ww / 2, wh - S(16), text=self.labels.get(i, ""),
                             fill=t["white_label"], font=font(10))
            if i % 12 == 0:
                self.create_text(x + ww / 2, wh - S(34), tags="octlabel", fill=t["oct_label"],
                                 font=font(8, "normal"))
            self.white_x[i] = x
            x += ww
        for i in range(self.n):
            if i % 12 not in self.BLACK_PCS:
                continue
            xl = self.white_x[i - 1] + ww - bw / 2
            r = self.create_rectangle(xl, 0, xl + bw, bh, fill=self.t["black"],
                                      outline=self.t["black_outline"])
            self.items[i] = (r, self.t["black"])
            self.create_text(xl + bw / 2, bh - S(13), text=self.labels.get(i, ""),
                             fill=self.t["black_label"], font=font(9))

    def set_octave_labels(self, base_octave):
        for k, item in enumerate(self.find_withtag("octlabel")):
            self.itemconfigure(item, text=f"C{base_octave + k}")

    def highlight(self, offset, on):
        if offset in self.items:
            r, normal = self.items[offset]
            self.itemconfigure(r, fill=self.t["hi"] if on else normal)

    def _hit(self, x, y):
        bw, bh, ww = S(self.BLACK_W), S(self.BLACK_H), S(self.WHITE_W)
        if y <= bh:
            for i in range(self.n):
                if i % 12 in self.BLACK_PCS:
                    xl = self.white_x[i - 1] + ww - bw / 2
                    if xl <= x <= xl + bw:
                        return i
        for i, xl in self.white_x.items():
            if xl <= x < xl + ww:
                return i
        return None

    def _velocity(self, key, y):
        """Click lower on a key = harder hit (0.25 .. 1.0)."""
        h = S(self.BLACK_H) if key is not None and key % 12 in self.BLACK_PCS else S(self.WHITE_H)
        return 0.25 + 0.75 * min(1.0, max(0.0, y / h))

    def _m_press(self, e):
        self._mouse = self._hit(e.x, e.y)
        self.last_vel = self._velocity(self._mouse, e.y)
        if self._mouse is not None:
            self.on_note(self._mouse, True)

    def _m_move(self, e):
        k = self._hit(e.x, e.y)
        self.last_vel = self._velocity(k, e.y)
        if k != self._mouse:
            if self._mouse is not None:
                self.on_note(self._mouse, False)
            self._mouse = k
            if k is not None:
                self.on_note(k, True)

    def _m_release(self, e):
        if self._mouse is not None:
            self.on_note(self._mouse, False)
        self._mouse = None


class Scope(tk.Canvas):
    """Green-phosphor oscilloscope showing the synth output."""

    def __init__(self, master, w=300, h=120, **kw):
        super().__init__(master, width=S(w), height=S(h), bg="#06120a",
                         highlightthickness=S(2), highlightbackground="#2a2a2a", **kw)
        self.w, self.h = S(w), S(h)
        for i in range(1, 8):
            x = self.w * i / 8
            self.create_line(x, 0, x, self.h, fill="#12301b")
        for i in range(1, 4):
            y = self.h * i / 4
            self.create_line(0, y, self.w, y, fill="#12301b")
        self.trace = self.create_line(0, self.h / 2, self.w, self.h / 2, fill="#7dff9b", width=S(1.6))

    def draw(self, buf, window=1200):
        search = buf[-(window + 1200):-window]
        idx = np.nonzero((search[:-1] < 0) & (search[1:] >= 0))[0]
        start = len(buf) - (window + 1200) + (idx[0] if len(idx) else 0)
        seg = buf[start:start + window]
        peak = max(0.15, float(np.max(np.abs(seg))) if len(seg) else 0.15)
        pts = max(2, self.w // 2)
        seg = seg[np.linspace(0, len(seg) - 1, pts).astype(int)]
        xs = np.linspace(0, self.w, pts)
        ys = self.h / 2 - seg / peak * self.h * 0.42
        self.coords(self.trace, *np.column_stack([xs, ys]).ravel())


class WoodCheek(tk.Canvas):
    def __init__(self, master, w=30, **kw):
        super().__init__(master, width=S(w), bg=WOOD, highlightthickness=0, **kw)
        self.bind("<Configure>", self._paint)

    def _paint(self, e):
        self.delete("all")
        rnd = random.Random(7)
        for _ in range(int(e.width * 1.2)):
            x = rnd.uniform(0, e.width)
            shade = rnd.choice(["#5a321b", "#7a4728", "#633820", "#82502e", "#4e2b17"])
            wob = rnd.uniform(-3, 3)
            self.create_line(x, 0, x + wob, e.height, fill=shade, width=rnd.choice([1, 1, 2]))
        self.create_line(1, 0, 1, e.height, fill="#2b170b", width=2)
        self.create_line(e.width - 1, 0, e.width - 1, e.height, fill="#2b170b", width=2)
