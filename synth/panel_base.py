"""Generic synth panel: preset browser (categories, list, save, random), knob sections
from a layout, and a themed playable keyboard. Subclasses supply the engine, theme,
title widget, knob class and any special sections."""
import tkinter as tk
from tkinter import messagebox, simpledialog

from . import widgets as W
from .keymap import KEY_LABELS, N_KEYS
from .widgets import S


def blend(c1, c2, t):
    a = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{int(x + (y - x) * t):02x}" for x, y in zip(a, b))


class FlatButton(tk.Label):
    def __init__(self, master, text, command, theme, accent=None):
        t = theme
        acc = accent or t["accent"]
        super().__init__(master, text=text, bg=t["btn_bg"], fg=acc, font=t["btn_font"],
                         padx=S(9), pady=S(3), cursor="hand2", highlightthickness=1,
                         highlightbackground=blend(acc, t["bg"], 0.5))
        self.bind("<Button-1>", lambda e: command())
        self.bind("<Enter>", lambda e: self.configure(bg=blend(acc, t["btn_bg"], 0.75)))
        self.bind("<Leave>", lambda e: self.configure(bg=t["btn_bg"]))


class PresetPanel(tk.Frame):
    """Subclass must set: title, accent, theme (dict), PR (presets module), LAYOUT,
    knob_class, make_engine(), build_title(parent); may override special(name, parent)."""

    title = "SYNTH"
    accent = "#ffffff"
    theme = {}
    PR = None
    LAYOUT = []
    knob_class = W.Knob

    def __init__(self, master, app):
        self.t = self.theme
        super().__init__(master, bg=self.t["bg"])
        self.app = app
        self.engine = self.make_engine()
        self.knobs = {}
        self.cat = self.PR.CATEGORIES[0]
        self.name = None
        self.modified = False
        self._build()
        self.load(self.cat, self.PR.names_in(self.cat)[0])

    # ---------------------------------------------------------------- build
    def section(self, parent, title, accent):
        t = self.t
        f = tk.Frame(parent, bg=t["panel"], highlightthickness=t.get("border", 1),
                     highlightbackground=blend(accent, t["panel"], t.get("edge_mix", 0.55)),
                     padx=S(6), pady=S(3))
        tk.Label(f, text=t.get("title_prefix", "") + title, bg=t["panel"], fg=accent,
                 font=t["section_font"]).pack(anchor="w")
        body = tk.Frame(f, bg=t["panel"])
        body.pack(anchor="w")
        return f, body

    def special(self, name, parent):
        raise NotImplementedError(name)

    def _build(self):
        t = self.t
        head = tk.Frame(self, bg=t["bg"], padx=S(12), pady=S(6))
        head.pack(fill="x")
        self.build_title(head)
        browser = tk.Frame(head, bg=t["bg"])
        browser.pack(side="right")
        chips = tk.Frame(browser, bg=t["bg"])
        chips.pack(anchor="e")
        self.chips = {}
        for cat in self.PR.CATEGORIES:
            col = t["cat_colors"].get(cat, t["accent"])
            lb = tk.Label(chips, text=cat, bg=t["bg"], fg=col, font=t["chip_font"], padx=S(6),
                          pady=S(1), cursor="hand2", highlightthickness=1,
                          highlightbackground=blend(col, t["bg"], 0.5))
            lb.pack(side="left", padx=S(2))
            lb.bind("<Button-1>", lambda e, c=cat: self.pick_category(c))
            self.chips[cat] = lb
        row = tk.Frame(browser, bg=t["bg"])
        row.pack(anchor="e", pady=(S(6), 0))
        FlatButton(row, "◀", lambda: self.step(-1), t).pack(side="left")
        self.name_var = tk.StringVar()
        self.name_lbl = tk.Label(row, textvariable=self.name_var, width=28, bg=t["name_bg"],
                                 fg=t["accent"], font=t["name_font"], padx=S(8), pady=S(3),
                                 anchor="w")
        self.name_lbl.pack(side="left", padx=S(3))
        FlatButton(row, "▶", lambda: self.step(1), t).pack(side="left")
        self.list_btn = tk.Menubutton(row, text="LIST ▾", bg=t["btn_bg"], fg=t["accent"],
                                      activebackground=t["accent"], relief="flat",
                                      font=t["btn_font"], padx=S(9), pady=S(3), takefocus=0,
                                      cursor="hand2")
        self.list_menu = tk.Menu(self.list_btn, tearoff=0, bg=t["btn_bg"], fg=t["text"],
                                 activebackground=t["accent"], activeforeground=t["bg"],
                                 font=t["btn_font"])
        self.list_btn["menu"] = self.list_menu
        self.list_btn.pack(side="left", padx=(S(8), S(2)))
        FlatButton(row, "SAVE", self.save, t).pack(side="left", padx=S(2))
        FlatButton(row, "RND", self.randomize, t).pack(side="left", padx=S(2))
        FlatButton(row, "PANIC", self.app.panic, t).pack(side="left", padx=(S(8), 0))

        face = tk.Frame(self, bg=t["bg"], padx=S(10))
        face.pack(fill="x")
        for row_spec in self.LAYOUT:
            rowf = tk.Frame(face, bg=t["bg"])
            rowf.pack(fill="x", pady=S(3), anchor="w")
            for item in row_spec:
                if isinstance(item, str):
                    sec = self.special(item, rowf)
                else:
                    title, accent, keys = item
                    sec, body = self.section(rowf, title, accent)
                    for k in keys:
                        p = self.PARAM_MAP[k]
                        kn = self.knob_class(body, p, p.default, self.on_param, accent)
                        kn.pack(side="left")
                        self.knobs[k] = kn
                sec.pack(side="left", padx=S(3), anchor="n", fill="y")

        bed = tk.Frame(self, bg=t["keybed"], padx=S(12), pady=S(10))
        bed.pack(fill="x", pady=(S(8), 0))
        ctrl = tk.Frame(bed, bg=t["keybed"])
        ctrl.pack(side="left", padx=(0, S(14)), anchor="n")
        tk.Label(ctrl, text="OCTAVE", bg=t["keybed"], fg=t["keybed_text"],
                 font=t["btn_font"]).pack()
        orow = tk.Frame(ctrl, bg=t["keybed"])
        orow.pack(pady=S(4))
        FlatButton(orow, "◀", lambda: self.app.shift_octave(-1), t).pack(side="left")
        self.oct_var = tk.StringVar()
        tk.Label(orow, textvariable=self.oct_var, width=3, bg=t["name_bg"], fg=t["accent"],
                 font=t["name_font"]).pack(side="left", padx=S(4))
        FlatButton(orow, "▶", lambda: self.app.shift_octave(1), t).pack(side="left")
        tk.Label(ctrl, text="← / → keys\nEsc = panic", bg=t["keybed"], fg=t["dim"],
                 font=("Consolas", -S(9))).pack(pady=(S(6), 0))
        self.keyboard = W.Keyboard(bed, N_KEYS, KEY_LABELS, self.app.on_screen_key,
                                   theme=t["keys"])
        self.keyboard.pack(side="left")

    # -------------------------------------------------------------- presets
    def _refresh(self):
        for cat, lb in self.chips.items():
            col = self.t["cat_colors"].get(cat, self.t["accent"])
            on = cat == self.cat
            lb.configure(bg=col if on else self.t["bg"], fg=self.t["bg"] if on else col)
        self.list_menu.delete(0, "end")
        names = self.PR.names_in(self.cat)
        if not names:
            self.list_menu.add_command(label="(empty — press SAVE)", state="disabled")
        for n in names:
            self.list_menu.add_command(label=n, command=lambda n=n: self.load(self.cat, n))
        col = self.t["cat_colors"].get(self.cat, self.t["accent"])
        self.name_var.set(f"{self.cat} // {(self.name or '—').upper()}"
                          + (" *" if self.modified else ""))
        self.name_lbl.configure(fg=col)

    def apply_values(self, values):
        for k, v in values.items():
            self.engine.set(k, v)
            if k in self.knobs:
                self.knobs[k].set_value(v)
        self.after_values()

    def after_values(self):
        """Hook: refresh non-knob editors after values change."""

    def load(self, cat, name):
        try:
            values = self.PR.load(cat, name)
        except Exception as e:
            messagebox.showerror("Preset", f"Could not load '{name}': {e}")
            return
        self.app.panic()
        values["volume"] = self.engine.values["volume"]   # volume stays where you set it
        self.cat, self.name, self.modified = cat, name, False
        self.apply_values(values)
        self._refresh()

    def pick_category(self, cat):
        names = self.PR.names_in(cat)
        if names:
            self.load(cat, names[0])
        else:
            self.cat = cat
            self._refresh()

    def step(self, d):
        names = self.PR.names_in(self.cat)
        if names:
            i = names.index(self.name) if self.name in names else -d
            self.load(self.cat, names[(i + d) % len(names)])

    def save(self):
        self.app.panic()
        name = simpledialog.askstring(f"Save {self.title} preset", "Preset name:",
                                      initialvalue=self.name or "My Patch", parent=self)
        if name:
            self.name = self.PR.save(name, self.engine.values)
            self.cat, self.modified = self.PR.USER_CAT, False
            self._refresh()

    def randomize(self):
        self.app.panic()
        self.apply_values(self.PR.randomize(self.engine.values))
        self.name, self.modified = "random patch", True
        self._refresh()

    def on_param(self, key, value):
        self.engine.set(key, value)
        if not self.modified:
            self.modified = True
            self._refresh()

    # ------------------------------------------------------------ app hooks
    def set_octave(self, octave):
        self.oct_var.set(str(octave))
        self.keyboard.set_octave_labels(octave)

    def tick(self, sr):
        pass
