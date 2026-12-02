"""DUSTWAVE C-60 — lo-fi keys through a worn-out cassette machine.

Voices: FM electric piano, music box (inharmonic bar partials), drawbar organ,
detuned string ensemble or a soft square — with chord memory (one key plays a
7th/9th/11th chord), strum and humanize.
Tape stage: saturation -> head-wear filtering (AGE) -> wow & flutter (modulated delay
line) -> dropouts -> hiss + vinyl crackle -> sampler crunch -> room reverb.
"""
import math
import threading
from collections import deque

import numpy as np
from scipy.signal import lfilter

from ..engine import Envelope, IDLE, _polyblep, note_to_hz
from ..fx import FDNReverb, StereoFilter, biquad, frac, CHUNK
from .params import PARAMS, CHORD_NOTES

N_VOICES = 14
VOICE_GAIN = 0.22

MB_RATIOS = np.array([1.0, 2.76, 5.40, 8.93])           # struck bar modes (music box)
MB_DECAY = np.array([1.0, 0.35, 0.16, 0.08])
ORG_RATIOS = np.array([0.5, 1.0, 1.5, 2.0, 3.0, 4.0])    # 16' 8' 5 1/3' 4' 2 2/3' 2'
ORG_LEVELS = np.array([0.55, 1.0, 0.45, 0.55, 0.3, 0.25])
STR_DETUNE = np.array([-1.0, 0.0, 1.0])


class TVoice:
    def __init__(self, rng):
        self.rng = rng
        self.key = self.note = -1
        self.vel = 0.8
        self.gate = False
        self.age = 0
        self.delay = 0           # strum delay in samples before the note starts
        self.t = 0.0             # seconds since note start
        self.ph = np.zeros(6)
        self.env = Envelope()

    @property
    def active(self):
        return self.env.stage != IDLE or self.delay > 0

    def start(self, key, note, vel, delay, age):
        self.key, self.note, self.vel, self.delay, self.age = key, note, vel, delay, age
        self.gate = True
        self.t = 0.0
        self.ph = self.rng.random(6)
        self.env.stage, self.env.level = IDLE, 0.0
        if delay <= 0:
            self.env.gate_on()

    def release(self):
        self.gate = False
        if self.delay > 0:           # released before the strum reached it
            self.delay = 0
            self.env.stage = IDLE
        else:
            self.env.gate_off()

    def render(self, n, P, sr):
        out = np.zeros(n)
        s0 = 0
        if self.delay > 0:
            s0 = min(n, self.delay)
            self.delay -= s0
            if self.delay == 0 and self.gate:
                self.env.gate_on()
            if s0 >= n:
                return out
        m = n - s0
        f = note_to_hz(self.note + 12 * P["oct"])
        tt = self.t + np.arange(m) / sr
        self.t += m / sr
        src, bright = int(P["source"]), P["bright"]
        if src == 0:      # FM electric piano: decaying modulation index = tine bark
            ph = frac(self.ph[0] + f / sr * np.arange(1, m + 1))
            self.ph[0] = ph[-1]
            idx = bright * 2.6 * np.exp(-tt / 0.35) * (0.6 + self.vel) + 0.25 * bright
            y = np.sin(2 * np.pi * ph + idx * np.sin(2 * np.pi * ph))
            ph14 = frac(self.ph[1] + 14 * f / sr * np.arange(1, m + 1))
            self.ph[1] = ph14[-1]
            y += 0.12 * bright * np.sin(2 * np.pi * ph14) * np.exp(-tt / 0.04)
        elif src == 1:    # music box
            inc = f * MB_RATIOS[:, None] / sr
            ph = frac(self.ph[:4, None] + inc * np.arange(1, m + 1)[None, :])
            self.ph[:4] = ph[:, -1]
            amp = np.array([1.0, 0.6 * bright + 0.1, 0.35 * bright, 0.2 * bright])
            dec = np.exp(-tt[None, :] / (MB_DECAY[:, None] * (0.6 + 1.6 * P["amp_d"] / 4)))
            y = (amp[:, None] * dec * np.sin(2 * np.pi * ph)).sum(axis=0) * 0.8
        elif src == 2:    # drawbar organ + percussion
            inc = f * ORG_RATIOS[:, None] / sr
            ph = frac(self.ph[:, None] + inc * np.arange(1, m + 1)[None, :])
            self.ph[:] = ph[:, -1]
            lv = ORG_LEVELS.copy()
            lv[4:] *= 0.3 + bright
            y = (lv[:, None] * np.sin(2 * np.pi * ph)).sum(axis=0) * 0.38
            y += 0.35 * bright * np.sin(4 * np.pi * ph[1]) * np.exp(-tt / 0.18)
        elif src == 3:    # string ensemble: 3 detuned saws
            ratios = 2.0 ** (STR_DETUNE * P["detune"] * 0.18 / 12)
            dt = np.minimum(f * ratios[:, None] / sr, 0.45) * np.ones((1, m))
            ph = frac(self.ph[:3, None] + np.cumsum(dt, axis=1))
            self.ph[:3] = ph[:, -1]
            y = ((2 * ph - 1) - _polyblep(ph, dt)).sum(axis=0) * 0.33
        else:             # soft square
            dt = np.full(m, min(f / sr, 0.45))
            ph = frac(self.ph[0] + np.cumsum(dt))
            self.ph[0] = ph[-1]
            y = (1.0 - 2.0 * (ph >= 0.5)) + _polyblep(ph, dt) - _polyblep(frac(ph + 0.5), dt)
            y = y * 0.5 + 0.3 * np.sin(2 * np.pi * ph)
        env = self.env.render(m, P["amp_a"], P["amp_d"], P["amp_s"], P["amp_r"], sr)
        out[s0:] = y * env * self.vel * VOICE_GAIN
        return out


class TapeEngine:
    def __init__(self):
        self.values = {p.key: float(p.default) for p in PARAMS}
        self.events = deque()
        self.rng = np.random.default_rng()
        self.voices = [TVoice(self.rng) for _ in range(N_VOICES)]
        self.counter = 0
        self.scope = np.zeros(4096)
        self.scope_lock = threading.Lock()
        self.level = 0.0            # output RMS for the VU meter
        self.wow_now = 0.0          # current wow offset (for the reel animation)
        self.set_rate(48000)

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
        self.clock = 0
        self.tone = StereoFilter()
        self.agef = StereoFilter()
        self.tbuf = np.zeros((2, 8192))
        self.tw = 0
        self.drift = 0.0
        self.drift_target = 0.0
        self.drop_gain = 1.0
        self.drop_target = 1.0
        self.drop_left = 0
        self.hiss_zi = np.zeros((2, 1))
        self.crk_zi = np.zeros((2, 1))
        self.reverb = FDNReverb(sr)
        self.hold = np.zeros(2)

    # ---------------- events ----------------
    def _alloc(self):
        for v in self.voices:
            if not v.active:
                return v
        rel = [v for v in self.voices if not v.gate]
        if rel:
            return min(rel, key=lambda v: v.env.level)
        return min(self.voices, key=lambda v: v.age)

    def _handle_events(self):
        P, sr = self.values, self.sr
        while self.events:
            kind, key = self.events.popleft()
            if kind == "panic":
                for v in self.voices:
                    v.release()
                continue
            if kind == "off":
                for v in self.voices:
                    if v.gate and v.key == key:
                        v.release()
                continue
            for v in self.voices:                        # retrigger same key
                if v.gate and v.key == key:
                    v.release()
            hum = P["human"]
            notes = [key + i for i in CHORD_NOTES[int(P["chord"])]]
            for i, note in enumerate(notes):
                if not 0 <= note <= 127:
                    continue
                self.counter += 1
                delay = P["strum"] * i + hum * self.rng.uniform(0, 0.018)
                vel = float(np.clip(0.8 - hum * self.rng.uniform(0, 0.3) - 0.04 * i, 0.3, 1.0))
                self._alloc().start(key, note, vel, int(delay * sr), self.counter)

    # ---------------- tape machine ----------------
    def _tape(self, x, n):
        P, sr = self.values, self.sr
        ar = np.arange(n)
        # saturation
        d = P["drive"]
        if d > 0.001:
            g = 1.0 + d * 6.0
            x = np.tanh(x * g) / (g ** 0.65)
        # head wear: low-pass closes and low end thins out as the tape ages
        age = P["age"]
        lp = 17000.0 * 2.0 ** (-age * 2.9)
        hp = 25.0 + age * 170.0
        x = self.agef.process(x, [biquad("hp", hp, 0.6, sr), biquad("lp", lp, 0.75, sr)])
        if age > 0:
            mid = 0.5 * (x[0] + x[1])
            x = x + (mid - x) * (age * 0.45)
        # wow & flutter via a modulated delay line
        size = self.tbuf.shape[1]
        self.tbuf[:, (self.tw + ar) % size] = x
        t = (self.clock + ar) / sr
        if self.rng.random() < 0.02:
            self.drift_target = self.rng.uniform(-1, 1)
        drift = self.drift + (self.drift_target - self.drift) * (ar / n) * 0.05
        self.drift = float(drift[-1])
        wow = P["wow"] * 0.0035 * sr * (0.7 * np.sin(2 * np.pi * 0.52 * t) + 0.45 * drift)
        self.wow_now = float(wow[-1] / (0.0035 * sr + 1e-9))
        fl = P["flutter"] * 0.00028 * sr
        y = np.empty_like(x)
        for c in (0, 1):
            flut = fl * (np.sin(2 * np.pi * 8.7 * t + c * 0.6) + 0.5 * np.sin(2 * np.pi * 13.3 * t))
            pos = self.tw + ar - (0.018 * sr + wow + flut)
            i0 = np.floor(pos).astype(int)
            fr = pos - i0
            y[c] = self.tbuf[c, i0 % size] * (1 - fr) + self.tbuf[c, (i0 + 1) % size] * fr
        self.tw = (self.tw + n) % size
        x = y
        # dropouts
        dp = P["dropout"]
        if dp > 0 and self.drop_left <= 0 and self.rng.random() < dp * 0.03:
            self.drop_target = 1.0 - self.rng.uniform(0.35, 0.85) * dp
            self.drop_left = int(self.rng.uniform(0.04, 0.25) * sr)
        if self.drop_left > 0:
            self.drop_left -= n
            if self.drop_left <= 0:
                self.drop_target = 1.0
        g = self.drop_gain + (self.drop_target - self.drop_gain) * np.minimum(1.0, (ar + 1) / (0.015 * sr))
        self.drop_gain = float(g[-1])
        x = x * g
        # hiss (pinkish) + vinyl crackle — always running, like a real deck
        hs = P["hiss"]
        if hs > 0:
            noise, self.hiss_zi = lfilter([0.3], [1.0, -0.7], self.rng.standard_normal((2, n)),
                                          axis=1, zi=self.hiss_zi)
            x = x + noise * hs * 0.025
        ck = P["crackle"]
        if ck > 0:
            hits = (self.rng.random((2, n)) < ck * 0.0009) * self.rng.standard_normal((2, n))
            pops = (self.rng.random((2, n)) < ck * 0.00004) * self.rng.uniform(-3, 3, (2, n))
            imp = hits + pops
            crk, self.crk_zi = lfilter([1.0, -1.0], [1.0, -0.55], imp, axis=1, zi=self.crk_zi)
            x = x + crk * 0.09 * ck
        # sampler crunch (12-bit-ish + rate drop)
        sp = P["sampler"]
        if sp > 0.001:
            q = 2.0 ** (12.0 - sp * 6.0)
            x = np.round(x * q) / q
            k = 1 + int(sp * 3)
            if k > 1:
                x = x[:, (ar // k) * k]
        return x

    # ---------------- render ----------------
    def process(self, outdata, frames):
        for s in range(0, frames, CHUNK):
            m = min(CHUNK, frames - s)
            outdata[s:s + m] = self._render(m).T

    def _render(self, n):
        self._handle_events()
        P, sr = self.values, self.sr
        mono = np.zeros(n)
        pan = np.zeros(n)
        for i, v in enumerate(self.voices):
            if v.active:
                y = v.render(n, P, sr)
                mono += y
                pan += y * ((i % 5) - 2) * 0.12          # gentle stereo spread of chord notes
        x = np.stack([mono - pan, mono + pan])
        x = self.tone.process(x, [biquad("lp", P["tone"], 0.6, sr), biquad("hp", 30.0, 0.7, sr)])
        x = self._tape(x, n)
        x = self.reverb.process(x, P["room_size"], P["room"], damp=0.5)
        self.clock += n
        with self.scope_lock:
            self.scope = np.roll(self.scope, -n)
            self.scope[-n:] = 0.5 * (x[0] + x[1])
        out = np.tanh(x * P["volume"] * 1.7)
        self.level = 0.8 * self.level + 0.2 * float(np.sqrt(np.mean(out ** 2)))
        return out
