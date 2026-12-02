"""PXL-8 — 8-bit console style chip synth.

Each channel is one raw oscillator (band-limited pulse with 4 duty cycles, 4-bit stepped
triangle / saw, LFSR noise, or a 32-step 4-bit wavetable). Volume, arpeggio and duty
are driven by tracker-style *macros* that step at a fixed tick rate (50/60/120/240 Hz),
with 4-bit volume quantisation. Output goes through a console-style DC blocker + tone
filter, optional sample-rate reduction and an echo.
"""
import threading
from collections import deque

import numpy as np

from ..engine import _polyblep, note_to_hz
from ..fx import PingPong, StereoFilter, biquad, frac, CHUNK
from .params import (PARAMS, TICK_HZ, LORATE_HZ, DUTIES, N_MAC)

N_VOICES = 8
VOICE_GAIN = 0.28


def _lfsr(short):
    """NES-style 15-bit LFSR noise sequence as +-1 values."""
    reg, out = 1, []
    tap = 6 if short else 1
    for _ in range(93 if short else 32767):
        bit = (reg ^ (reg >> tap)) & 1
        reg = (reg >> 1) | (bit << 14)
        out.append(1.0 if reg & 1 else -1.0)
    return np.array(out)


def _tables():
    x = np.arange(32) / 32 * 2 * np.pi
    raw = {
        "SOFT": np.sin(x),
        "BUZZ": np.linspace(-1, 1, 32) * (np.arange(32) % 8 < 6),
        "ORGAN": np.sin(x) + 0.5 * np.sin(2 * x) + 0.33 * np.sin(3 * x) + 0.2 * np.sin(4 * x),
        "BELL": np.sin(x) + 0.5 * np.sin(5 * x) + 0.3 * np.sin(9 * x),
        "VOX": np.sign(np.sin(x)) * np.abs(np.sin(x)) ** 3 + 0.4 * np.sin(3 * x),
        "SQUISH": np.sign(np.sin(x)) * 0.7 + 0.3 * np.sin(7 * x),
        "STAIRS": np.floor(np.arange(32) / 8) - 1.5,
        "ALIEN": np.random.default_rng(1337).uniform(-1, 1, 32),
    }
    out = []
    for v in raw.values():
        v = v - v.mean()
        v = np.round((v / np.abs(v).max()) * 7.5 + 7.5)      # 4-bit: 0..15
        out.append((v - 7.5) / 7.5)
    return np.array(out)


TABLES = _tables()
TRI32 = (np.array(list(range(15, -1, -1)) + list(range(16))) - 7.5) / 7.5
NOISE = [_lfsr(False), _lfsr(True)]


class CVoice:
    def __init__(self):
        self.note, self.gate, self.age, self.done = -1, False, 0, True
        self.pitch = self.target = 60.0
        self.phase = 0.0
        self.npos = 0.0
        self.spos = 0.0          # samples since note start
        self.rel_tick = None
        self.pan = 0.0

    @property
    def active(self):
        return not self.done

    def start(self, note, from_pitch, age, retrigger=True):
        self.note, self.age, self.gate, self.done = note, age, True, False
        self.target = float(note)
        self.pitch = float(from_pitch) if from_pitch is not None else float(note)
        if retrigger:
            self.spos = 0.0
            self.rel_tick = None
            self.phase = 0.0

    def release(self, tick_len):
        if self.gate:
            self.gate = False
            self.rel_tick = int(self.spos // tick_len)

    def render(self, n, P, mac, sr):
        tick_len = sr / TICK_HZ[int(P["tick"])]
        t = ((self.spos + np.arange(n)) // tick_len).astype(int)
        self.spos += n

        # ---- volume macro (4-bit) ----
        vl = int(P["vol_len"])
        loop = P["vol_loop"] >= 0.5
        vol = mac["vol"][t % vl if loop else np.minimum(t, vl - 1)]
        if self.rel_tick is not None:
            rt = int(P["release"])
            if rt <= 0:
                mult = (t <= self.rel_tick).astype(float)
                end = self.rel_tick + 1
            else:
                mult = np.clip(1.0 - (t - self.rel_tick) / rt, 0.0, 1.0)
                end = self.rel_tick + rt
            vol = np.floor(vol * mult + 0.5)
            if t[-1] >= end:
                self.done = True
        elif not loop and t[-1] >= vl - 1 and mac["vol"][vl - 1] == 0:
            self.done = True              # one-shot volume macro finished

        # ---- pitch: glide + arp macro + sweep + vibrato ----
        if P["glide"] > 0.0005 and abs(self.pitch - self.target) > 1e-4:
            g = np.exp(-4.0 / (P["glide"] * sr))
            pitch = self.target + (self.pitch - self.target) * g ** np.arange(1, n + 1)
        else:
            pitch = np.full(n, self.target)
        self.pitch = float(pitch[-1])
        al = int(P["arp_len"])
        pitch = pitch + mac["arp"][(t // int(P["arp_spd"])) % al]
        if P["sweep"] != 0:
            pitch = pitch + np.clip(P["sweep"] * t, -60, 60)
        if P["vib_depth"] > 0:
            tt = t - int(P["vib_delay"])
            vs = int(P["vib_speed"])
            ph = (np.maximum(tt, 0) % vs) / vs
            pitch = pitch + (tt >= 0) * P["vib_depth"] * (1.0 - 4.0 * np.abs(ph - 0.5))
        pitch = pitch + 12.0 * P["oct"] + P["fine"] / 100.0
        f = note_to_hz(pitch)

        # ---- oscillator ----
        w = int(P["wave"])
        if w == 3:                                         # LFSR noise
            seq = NOISE[int(P["noise_mode"])]
            pos = self.npos + np.cumsum(f * (16.0 / sr))
            self.npos = float(pos[-1] % len(seq))
            out = seq[np.floor(pos).astype(int) % len(seq)]
        else:
            dt = np.minimum(f / sr, 0.45)
            ph = frac(self.phase + np.cumsum(dt))
            self.phase = float(ph[-1])
            if w == 0:                                     # pulse with duty macro
                duty = np.asarray(DUTIES)[mac["duty"][t % int(P["duty_len"])]]
                out = 1.0 - 2.0 * (ph >= duty)
                out += _polyblep(ph, dt)
                out -= _polyblep(frac(ph + 1.0 - duty), dt)
            elif w == 1:
                out = TRI32[(ph * 32).astype(int) & 31]
            elif w == 2:
                out = (np.floor(ph * 16) - 7.5) / 7.5
            else:
                out = TABLES[int(P["table"])][(ph * 32).astype(int) & 31]
        return out * (vol / 15.0) * VOICE_GAIN, t[-1]


class ChipEngine:
    def __init__(self):
        self.values = {p.key: float(p.default) for p in PARAMS}
        self.events = deque()
        self.voices = [CVoice() for _ in range(N_VOICES)]
        for i, v in enumerate(self.voices):
            v.pan = (-1) ** i * (0.4 + 0.15 * (i // 2))
        self.counter = 0
        self.last_pitch = None
        self.mono_stack = []
        self.scope = np.zeros(4096)
        self.scope_lock = threading.Lock()
        self.ui_tick = -1               # tick position of the newest sounding voice
        self.ui_voice = None
        self.set_rate(48000)

    # public API
    def note_on(self, note):
        self.events.append(("on", note))

    def note_off(self, note):
        self.events.append(("off", note))

    def all_notes_off(self):
        self.events.append(("panic", 0))

    def set(self, key, value):
        self.values[key] = float(value)

    def get_scope(self):
        with self.scope_lock:
            return self.scope.copy()

    def set_rate(self, sr):
        self.sr = sr
        self.echo = PingPong(sr, 1.2)
        self.filt = StereoFilter()
        self.hold = np.zeros(2)
        self.hold_phase = 0.0

    # voices
    def _tick_len(self):
        return self.sr / TICK_HZ[int(self.values["tick"])]

    def _pool(self):
        return self.voices[:max(1, int(self.values["channels"]))]

    def _alloc(self):
        pool = self._pool()
        for v in pool:
            if not v.active:
                return v
        rel = [v for v in pool if not v.gate]
        return min(rel or pool, key=lambda v: v.age)

    def _handle_events(self):
        P = self.values
        mono = int(P["channels"]) == 1
        glide_on = P["glide"] > 0.0005
        tl = self._tick_len()
        while self.events:
            kind, note = self.events.popleft()
            self.counter += 1
            if kind == "panic":
                self.mono_stack.clear()
                for v in self.voices:
                    v.release(tl)
                continue
            if not mono:
                if kind == "on":
                    v = self._alloc()
                    v.start(note, self.last_pitch if glide_on else None, self.counter)
                    self.last_pitch = note
                    self.ui_voice = v
                else:
                    for v in self.voices:
                        if v.gate and v.note == note:
                            v.release(tl)
                continue
            v = self.voices[0]
            if kind == "on":
                legato = bool(self.mono_stack) and v.gate
                if note in self.mono_stack:
                    self.mono_stack.remove(note)
                self.mono_stack.append(note)
                v.start(note, v.pitch if (glide_on and v.active) else None, self.counter,
                        retrigger=not legato)
                self.ui_voice = v
            elif note in self.mono_stack:
                top = self.mono_stack[-1] == note
                self.mono_stack.remove(note)
                if self.mono_stack and top:
                    v.start(self.mono_stack[-1], v.pitch if glide_on else None, self.counter,
                            retrigger=False)
                elif not self.mono_stack:
                    v.release(tl)
        # voices beyond the channel count are cut
        for v in self.voices[max(1, int(P["channels"])):]:
            if v.active and v.gate:
                v.release(tl)

    def _macros(self):
        P = self.values
        return {
            "vol": np.array([int(P[f"vm{i}"]) for i in range(N_MAC)], dtype=float),
            "arp": np.array([P[f"am{i}"] for i in range(N_MAC)]),
            "duty": np.array([int(P[f"dm{i}"]) for i in range(N_MAC)]),
        }

    def process(self, outdata, frames):
        for s in range(0, frames, CHUNK):
            m = min(CHUNK, frames - s)
            outdata[s:s + m] = self._render(m).T

    def _render(self, n):
        self._handle_events()
        P, sr = self.values, self.sr
        mac = self._macros()
        x = np.zeros((2, n))
        spread = P["stereo"]
        for v in self.voices:
            if v.active:
                y, tick = v.render(n, P, mac, sr)
                pl = min(1.0, 1.0 - spread * v.pan)
                pr = min(1.0, 1.0 + spread * v.pan)
                x[0] += y * pl
                x[1] += y * pr
                if v is self.ui_voice:
                    self.ui_tick = tick
        if self.ui_voice is None or not self.ui_voice.active:
            self.ui_tick = -1
        # console output stage: DC blocker + tone low-pass
        x = self.filt.process(x, [biquad("hp", 35.0, 0.707, sr), biquad("lp", P["tone"], 0.707, sr)])
        rate = LORATE_HZ[int(P["lorate"])]
        if rate:                                     # sample & hold decimation
            step = sr / rate
            ph = self.hold_phase + np.arange(n)
            idx = np.floor(ph / step) * step - self.hold_phase
            idx = np.clip(idx.astype(int), -1, n - 1)
            held = np.where(idx[None, :] >= 0, x[:, np.maximum(idx, 0)], self.hold[:, None])
            self.hold = held[:, -1].copy()
            self.hold_phase = (self.hold_phase + n) % step
            x = held
        if P["echo_mix"] > 0.0005 or P["echo_fb"] > 0:
            x = self.echo.process(x, P["echo_time"], P["echo_fb"], P["echo_mix"], damp=0.35)
        with self.scope_lock:
            self.scope = np.roll(self.scope, -n)
            self.scope[-n:] = 0.5 * (x[0] + x[1])
        return np.tanh(x * P["volume"] * 1.6)
