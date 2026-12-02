"""Vertical tab sidebar: one entry per synth, each with a flat-style coloured thumbnail."""
import tkinter as tk

from . import widgets as W

SIDE_BG = "#0a0a0a"
SEL_BG = "#1a1a1a"
HOVER_BG = "#121212"
ITEM_W, ITEM_H = 190, 64
TILE = 44            # thumbnail size (1x pixels)
TX, TY = 14, (ITEM_H - TILE) / 2


def _rrect(c, x0, y0, x1, y1, r, fill):
    """Flat rounded rectangle."""
    c.create_rectangle(x0 + r, y0, x1 - r, y1, fill=fill, outline=fill)
    c.create_rectangle(x0, y0 + r, x1, y1 - r, fill=fill, outline=fill)
    for x, y in ((x0, y0), (x1 - 2 * r, y0), (x0, y1 - 2 * r), (x1 - 2 * r, y1 - 2 * r)):
        c.create_oval(x, y, x + 2 * r, y + 2 * r, fill=fill, outline=fill)


def _rect(c, x0, y0, x1, y1, fill):
    c.create_rectangle(x0, y0, x1, y1, fill=fill, outline=fill)


def _circle(c, x, y, r, fill):
    c.create_oval(x - r, y - r, x + r, y + r, fill=fill, outline=fill)


# Each thumbnail is drawn in a TILE x TILE box whose top-left corner is (x, y).
def thumb_analog(c, x, y):
    """OHMWERK M1: wooden cheek, amber knob, cream keys."""
    _rrect(c, x, y, x + TILE, y + TILE, 8, "#6b3d22")
    _rect(c, x + 4, y + 4, x + TILE - 4, y + 24, "#151515")
    _circle(c, x + 14, y + 14, 6, "#ff9a2e")
    _circle(c, x + 30, y + 14, 6, "#eadfc6")
    _rect(c, x + 4, y + 27, x + TILE - 4, y + TILE - 4, "#eadfc6")
    for k in (14, 24, 34):
        _rect(c, x + k - 1, y + 27, x + k + 1, y + TILE - 4, "#6b3d22")
    for k in (9, 19, 29):
        _rect(c, x + k, y + 27, x + k + 5, y + 35, "#151515")


def thumb_neon(c, x, y):
    """NX-9 NEONCORE: synthwave sun over a cyan horizon."""
    _rrect(c, x, y, x + TILE, y + TILE, 8, "#1a1038")
    c.create_arc(x + 7, y + 8, x + TILE - 7, y + 38, start=0, extent=180,
                 fill="#ff2fb4", outline="#ff2fb4")
    for yy in (21, 25, 29):
        _rect(c, x + 7, y + yy, x + TILE - 7, y + yy + 1.5, "#1a1038")
    _rect(c, x + 5, y + 23, x + 8, y + 24, "#1a1038")
    _rect(c, x + 4, y + 30, x + TILE - 4, y + 32, "#27e6ff")
    for k in range(4):
        _rect(c, x + 4 + k * 10, y + 34, x + 7 + k * 10, y + 40, "#27e6ff")


def thumb_chip(c, x, y):
    """PXL-8: pixel-art invader on a purple tile."""
    _rrect(c, x, y, x + TILE, y + TILE, 8, "#2c2a45")
    rows = ["..#...#..",
            "...#.#...",
            "..#####..",
            ".##.#.##.",
            "#########",
            "#.#####.#",
            "#.#...#.#",
            "...#.#..."]
    p = 4
    ox, oy = x + (TILE - 9 * p) / 2, y + (TILE - 8 * p) / 2
    for r, row in enumerate(rows):
        for k, ch in enumerate(row):
            if ch == "#":
                _rect(c, ox + k * p, oy + r * p, ox + (k + 1) * p, oy + (r + 1) * p, "#5cf08a")
    for k, r in ((1, 3), (7, 3)):
        _rect(c, ox + k * p, oy + r * p, ox + (k + 1) * p, oy + (r + 1) * p, "#2c2a45")


def thumb_tape(c, x, y):
    """DUSTWAVE C-60: orange cassette."""
    _rrect(c, x, y, x + TILE, y + TILE, 8, "#2a2420")
    _rrect(c, x + 4, y + 8, x + TILE - 4, y + TILE - 8, 3, "#c4561f")
    _rect(c, x + 8, y + 12, x + TILE - 8, y + 26, "#eadfc6")
    _circle(c, x + 15, y + 19, 4, "#2a2420")
    _circle(c, x + TILE - 15, y + 19, 4, "#2a2420")
    _circle(c, x + 15, y + 19, 1.5, "#eadfc6")
    _circle(c, x + TILE - 15, y + 19, 1.5, "#eadfc6")
    c.create_polygon(x + 12, y + TILE - 8, x + 16, y + 29, x + TILE - 16, y + 29,
                     x + TILE - 12, y + TILE - 8, fill="#2a2420", outline="#2a2420")
    for k in (17, 22, 27):
        _rect(c, x + k, y + 32, x + k + 2, y + 35, "#c4561f")


THUMBS = {
    "OHMWERK M1": thumb_analog,
    "NX-9 NEONCORE": thumb_neon,
    "PXL-8 CHIP": thumb_chip,
    "DUSTWAVE C-60": thumb_tape,
}


class SideTab(tk.Canvas):
    def __init__(self, master, title, accent, command):
        super().__init__(master, width=W.S(ITEM_W), height=W.S(ITEM_H), bg=SIDE_BG,
                         highlightthickness=0, cursor="hand2")
        self.title, self.accent = title, accent
        self.on = False
        self.hover = False
        self.bind("<Button-1>", lambda e: command())
        self.bind("<Enter>", lambda e: self._set_hover(True))
        self.bind("<Leave>", lambda e: self._set_hover(False))
        self.redraw()

    def _set_hover(self, h):
        self.hover = h
        self.redraw()

    def set_selected(self, on):
        self.on = on
        self.redraw()

    def redraw(self):
        c, S = self, W.S
        c.delete("all")
        c.configure(bg=SEL_BG if self.on else (HOVER_BG if self.hover else SIDE_BG))
        if self.on:
            _rect(c, 0, 0, S(4), S(ITEM_H), self.accent)
        thumb = THUMBS.get(self.title)
        if thumb:
            before = set(c.find_all())
            thumb(c, TX, TY)
            k = W.UI_SCALE
            for item in set(c.find_all()) - before:     # scale 1x drawing to the UI scale
                c.scale(item, 0, 0, k, k)
        c.create_text(S(TX + TILE + 12), S(ITEM_H / 2), text=self.title, anchor="w",
                      fill=self.accent if self.on else "#a8a8a8", font=W.font(10))


class Sidebar(tk.Frame):
    def __init__(self, master, panels, on_select):
        super().__init__(master, bg=SIDE_BG)
        tk.Label(self, text="SYNTH RACK", bg=SIDE_BG, fg="#888", font=W.font(10),
                 pady=W.S(10)).pack(fill="x")
        self.tabs = []
        for i, p in enumerate(panels):
            t = SideTab(self, p.title, p.accent, lambda i=i: on_select(i))
            t.pack(fill="x", pady=(0, W.S(1)))
            self.tabs.append(t)
        tk.Label(self, text="Ctrl+Tab = next synth", bg=SIDE_BG, fg="#555",
                 font=W.font(9, "normal"), pady=W.S(10)).pack(side="bottom", fill="x")
        self.status = tk.StringVar()
        tk.Label(self, textvariable=self.status, bg=SIDE_BG, fg="#666",
                 wraplength=W.S(ITEM_W - 12), font=W.font(9, "normal")).pack(side="bottom", fill="x")

    def select(self, i):
        for j, t in enumerate(self.tabs):
            t.set_selected(j == i)
