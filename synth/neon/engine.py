"""NX-9 NEONCORE — modern stereo poly synth engine.

Per voice:  OSC A (unison, morph) <-FM- OSC B (unison, morph) + RING + SUB + NOISE
            -> drive -> stereo multimode filter (mod env, keytrack, LFO, accent)
            -> amp env (velocity, LFO)
Global:     tempo clock, sample-accurate 16-step arpeggiator, LFO (free or synced)
FX chain:   grit -> bitcrush -> chorus -> ping-pong delay (synced) -> FDN reverb
            -> sidechain-style pump -> master
"""
import math
import threading
from collections import deque

import numpy as np
from scipy.linalg import hadamard
from scipy.signal import lfilter

from ..engine import Envelope, IDLE, _polyblep, _sosfilt_inplace, note_to_hz
from .params import (default_values, ARP_BEATS, LFO_SYNC_BEATS, DLY_BEATS, N_STEPS)

N_VOICES = 8
MAX_UNI = 7
SUB = 64
CHUNK = 256
VOICE_GAIN = 0.42
KEY_VEL = 0.85


# --------------------------------------------------------------------------- #
#  DSP helpers
# --------------------------------------------------------------------------- #
def frac(x):
    """x mod 1 — several times faster than numpy's float `%`."""
    return x - np.floor(x)


def _shape(k, ph, dt):
    if k == 0:
        return np.sin(2 * np.pi * ph)
    if k == 1:   # triangle, phase-aligned with the sine
        return 1.0 - 4.0 * np.abs(frac(ph + 0.25) - 0.5)
    if k == 2:
        return 2.0 * ph - 1.0 - _polyblep(ph, dt)
    sq = 1.0 - 2.0 * (ph >= 0.5)
    sq += _polyblep(ph, dt)
    sq -= _polyblep(frac(ph + 0.5), dt)
    return sq


def morph_wave(ph, dt, w):
    """Continuous wave morph: 0 sine -> 1 triangle -> 2 saw -> 3 square."""
    w = min(max(w, 0.0), 3.0)
    i = min(int(w), 2)
    f = w - i
    if f < 0.02:
        return _shape(i, ph, dt)
    if f > 0.98:
        return _shape(i + 1, ph, dt)
    return (1.0 - f) * _shape(i, ph, dt) + f * _shape(i + 1, ph, dt)


def _bq(kind, fc, q, sr):
    w = 2 * math.pi * fc / sr
    cw, sw = math.cos(w), math.sin(w)
    al = sw / (2 * q)
    if kind == "lp":
        b = ((1 - cw) / 2, 1 - cw, (1 - cw) / 2)
    elif kind == "hp":
        b = ((1 + cw) / 2, -(1 + cw), (1 + cw) / 2)
    elif kind == "bp":
        b = (al, 0.0, -al)
    else:  # notch
        b = (1.0, -2 * cw, 1.0)
    a0 = 1 + al
    return [b[0] / a0, b[1] / a0, b[2] / a0, 1.0, -2 * cw / a0, (1 - al) / a0]


_PASS = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]


def filter_sos(ftype, fc, res, sr):
    if ftype == 0:
        return [_bq("lp", fc, 0.54, sr), _bq("lp", fc, 0.6 + 26.0 * res ** 2.2, sr)], 1 / (1 + 1.6 * res)
    q = 0.707 + 16.0 * res ** 2.2
    if ftype == 1:
        return [_bq("lp", fc, q, sr), _PASS], 1 / (1 + 1.2 * res)
    if ftype == 2:
        return [_bq("bp", fc, 0.8 + 12 * res ** 2, sr), _PASS], 1.8
    if ftype == 3:
        return [_bq("hp", fc, q, sr), _PASS], 1 / (1 + 1.2 * res)
    return [_bq("notch", fc, 0.4 + 4 * res, sr), _bq("notch", fc * 1.5, 0.4 + 4 * res, sr)], 1.0


# --------------------------------------------------------------------------- #
#  Voice
# --------------------------------------------------------------------------- #
class NVoice:
    def __init__(self, rng):
        self.rng = rng
        self.note, self.vel, self.gate, self.age = -1, KEY_VEL, False, 0
        self.pitch = self.target = 60.0
        self.phA = rng.random(MAX_UNI)
        self.phB = rng.random(MAX_UNI)
        self.phS = 0.0
        self.zi = np.zeros((2, 2, 2))
        self.amp = Envelope()
        self.mod = Envelope()

    @property
    def active(self):
        return self.amp.stage != IDLE

    def start(self, note, vel, from_pitch, age, retrigger=True):
        if not self.active:
            self.phA = self.rng.random(MAX_UNI)
            self.phB = self.rng.random(MAX_UNI)
            self.phS = 0.0
            self.zi[:] = 0.0
        self.note, self.vel, self.gate, self.age = note, vel, True, age
        self.target = float(note)
        self.pitch = float(from_pitch) if from_pitch is not None else float(note)
        if retrigger:
            self.amp.gate_on()
            self.mod.gate_on()

    def release(self):
        self.gate = False
        self.amp.gate_off()
        self.mod.gate_off()

    def pre(self, n, P, lfo, sr):
        """Pitch stage: returns (frequency array, mod-envelope array)."""
        k = np.arange(1, n + 1)
        if P["glide"] > 0.0005 and abs(self.pitch - self.target) > 1e-4:
            g = math.exp(-4.0 / (P["glide"] * sr))
            pitch = self.target + (self.pitch - self.target) * g ** k
        else:
            pitch = np.full(n, self.target)
        self.pitch = float(pitch[-1])
        menv = self.mod.render(n, P["mod_a"], P["mod_d"], P["mod_s"], P["mod_r"], sr)
        if P["pitch_env"] != 0.0:
            pitch = pitch + P["pitch_env"] * menv
        if P["lfo_pitch"] > 0.0:
            pitch = pitch + P["lfo_pitch"] * lfo
        return note_to_hz(pitch), menv

    def post(self, x, menv, n, P, lfo, sr):
        """Filter + amplifier stage for this voice's (2, n) oscillator signal."""
        # ---- filter (stereo, coefficients every SUB samples) ----
        base = (math.log2(P["cutoff"]) + P["f_key"] * (self.target - 60.0) / 12.0
                + (self.vel - 0.8) * 4.0)
        ftype, res = int(P["f_type"]), P["res"]
        envamt, lfocut = P["f_env"] * 6.0, P["lfo_cut"]
        y = np.empty((2, n))
        for s0 in range(0, n, SUB):
            s1 = min(n, s0 + SUB)
            oct_ = base + envamt * menv[s0] + lfocut * lfo[s0]
            fc = min(max(2.0 ** oct_, 20.0), sr * 0.45)
            sos, gain = filter_sos(ftype, fc, res, sr)
            seg = x[:, s0:s1] * gain
            _sosfilt_inplace(np.array(sos), seg, self.zi)
            y[:, s0:s1] = seg
        if not np.all(np.isfinite(y)):
            self.zi[:] = 0.0
            y[:] = 0.0
        y = np.tanh(y)

        # ---- amp ----
        amp = self.amp.render(n, P["amp_a"], P["amp_d"], P["amp_s"], P["amp_r"], sr) * self.vel
        if P["lfo_amp"] > 0:
            amp = amp * (1.0 - P["lfo_amp"] * 0.5 * (1.0 + lfo))
        return y * amp * VOICE_GAIN


# --------------------------------------------------------------------------- #
#  Engine
# --------------------------------------------------------------------------- #
class NeonEngine:
    def __init__(self):
        self.values = default_values()
        self.events = deque()
        self.rng = np.random.default_rng()
        self.voices = [NVoice(self.rng) for _ in range(N_VOICES)]
        self.counter = 0
        self.last_pitch = None
        self.mono_stack = []
        self.mode = 0
        self.lfo_phase = 0.0
        self.sh_value = 0.0
        self.scope = np.zeros(4096)
        self.scope_lock = threading.Lock()
        self.clock = 0               # absolute sample counter
        self.beat_origin = 0         # sample where beat 1 lies (for pump / arp)
        # arpeggiator
        self.phys = []               # physically held keys, in press order
        self.arp_notes = []          # notes the arp cycles through
        self.arp_running = False
        self.arp_was_on = False
        self.next_step = 0.0
        self.step_idx = 0
        self.seq_pos = 0
        self.sounding = []
        self.off_at = None
        self.arp_ui_step = -1
        self.set_rate(48000)

    # ---------------- public, thread-safe API ----------------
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
        self.cbuf = np.zeros((2, 8192))
        self.cw = 0
        self.dl_buf = np.zeros((2, int(sr * 4.2) + 4096))
        self.dl_w = 0
        self.dl_d = sr * 0.3
        self.dl_zi = np.zeros((2, 1))
        base = np.array([1031, 1327, 1523, 1801, 2053, 2399, 2741, 3089])
        self.rdel = np.maximum((base * sr / 48000).astype(int), CHUNK + 1)
        self.rbuf = np.zeros((8, 8192))
        self.rw = 0
        self.rzi = np.zeros((8, 1))
        self.H = hadamard(8) / math.sqrt(8)

    # ---------------- voice handling ----------------
    def _alloc(self):
        for v in self.voices:
            if not v.active:
                return v
        rel = [v for v in self.voices if not v.gate]
        if rel:
            return min(rel, key=lambda v: v.amp.level)
        return min(self.voices, key=lambda v: v.age)

    def _voice_on(self, note, vel, legato=False):
        glide_on = self.values["glide"] > 0.0005
        self.counter += 1
        if self.mode == 0:
            v = next((v for v in self.voices if v.gate and v.note == note), None) or self._alloc()
            v.start(note, vel, self.last_pitch if glide_on else None, self.counter)
            self.last_pitch = note
        else:
            v = self.voices[0]
            v.start(note, vel, v.pitch if (glide_on and v.active) else None,
                    self.counter, retrigger=not legato)

    def _voice_off(self, note):
        for v in self.voices:
            if v.gate and v.note == note:
                v.release()

    def _release_all(self):
        for v in self.voices:
            v.release()

    def _key_on(self, note):
        if self.mode == 0:
            self._voice_on(note, KEY_VEL)
            return
        v = self.voices[0]
        legato = bool(self.mono_stack) and v.gate
        if note in self.mono_stack:
            self.mono_stack.remove(note)
        self.mono_stack.append(note)
        self._voice_on(note, KEY_VEL, legato=legato)

    def _key_off(self, note):
        if self.mode == 0:
            self._voice_off(note)
            return
        if note not in self.mono_stack:
            return
        top = self.mono_stack[-1] == note
        self.mono_stack.remove(note)
        if self.mono_stack and top:
            self._voice_on(self.mono_stack[-1], KEY_VEL, legato=True)
        elif not self.mono_stack:
            self.voices[0].release()

    # ---------------- arpeggiator ----------------
    def _arp_start(self):
        self.arp_running = True
        self.step_idx = 0
        self.seq_pos = 0
        self.next_step = float(self.clock)
        self.beat_origin = self.clock
        self.off_at = None
        self.sounding = []

    def _arp_stop(self):
        for n in self.sounding:
            self._voice_off(n)
        self.sounding = []
        self.arp_running = False
        self.off_at = None
        self.arp_ui_step = -1

    def _arp_toggle(self, on):
        self.arp_was_on = on
        self._arp_stop()
        self._release_all()
        self.mono_stack.clear()
        self.arp_notes = list(self.phys) if on else []
        if on and self.arp_notes:
            self._arp_start()
        elif not on:
            for n in self.phys:          # keys still held keep sounding normally
                self._key_on(n)

    def _step_len(self):
        P = self.values
        return self.sr * 60.0 / P["bpm"] * ARP_BEATS[int(P["arp_rate"])]

    def _arp_pick(self, state):
        P = self.values
        held = list(self.arp_notes)
        if not held:
            return []
        octs = int(P["arp_oct"])
        mode = int(P["arp_mode"])
        plus = 12 if state == 3 else 0
        if mode == 5:                                   # CHORD
            o = self.seq_pos % octs
            self.seq_pos += 1
            return [n + 12 * o + plus for n in held]
        src = held if mode == 4 else sorted(held)
        seq = [n + 12 * o for o in range(octs) for n in src]
        if mode == 1:
            seq = seq[::-1]
        elif mode == 2 and len(seq) > 2:
            seq = seq + seq[-2:0:-1]
        if mode == 3:
            note = int(self.rng.choice(seq))
        else:
            note = seq[self.seq_pos % len(seq)]
        self.seq_pos += 1
        return [note + plus]

    def _arp_step(self):
        P = self.values
        S = self._step_len()
        length = max(1, int(P["arp_len"]))
        idx = self.step_idx % length
        state = int(P[f"st{idx}"])
        self.arp_ui_step = idx
        swing = P["arp_swing"]
        dur = S * (1 + swing * 0.5) if self.step_idx % 2 == 0 else S * (1 - swing * 0.5)
        start = self.next_step
        self.next_step += dur
        self.step_idx += 1
        legato = P["arp_gate"] >= 0.98
        mono = self.mode == 1
        notes = [n for n in self._arp_pick(state) if 0 <= n <= 127] if state else []
        if not notes:
            if self.sounding and not legato:
                for n in self.sounding:
                    self._voice_off(n)
                self.sounding = []
            return
        glide_legato = legato and mono and bool(self.sounding)
        if self.sounding and not glide_legato:
            for n in self.sounding:
                self._voice_off(n)
        vel = 1.0 if state == 2 else 0.8
        for n in notes:
            self._voice_on(n, vel, legato=glide_legato)
        self.sounding = notes
        self.off_at = None if legato else start + dur * P["arp_gate"]

    # ---------------- events ----------------
    def _handle_events(self):
        P = self.values
        mode = int(P["voice_mode"])
        if mode != self.mode:
            self.mode = mode
            self.mono_stack.clear()
            self.sounding = []
            self._release_all()
        arp_on = P["arp_on"] >= 0.5
        if arp_on != self.arp_was_on:
            self._arp_toggle(arp_on)
        latch = P["arp_latch"] >= 0.5
        while self.events:
            kind, note = self.events.popleft()
            if kind == "panic":
                self.phys.clear()
                self.arp_notes.clear()
                self._arp_stop()
                self.mono_stack.clear()
                self._release_all()
                continue
            if kind == "on":
                if not any(v.gate for v in self.voices) and not self.arp_running:
                    self.beat_origin = self.clock     # retrigger LFO / pump on fresh notes
                    self.lfo_phase = 0.0
                if arp_on:
                    if latch and not self.phys:
                        self.arp_notes = []           # new chord replaces the latched one
                    if note not in self.arp_notes:
                        self.arp_notes.append(note)
                    if not self.arp_running:
                        self._arp_start()
                else:
                    self._key_on(note)
                if note not in self.phys:
                    self.phys.append(note)
            else:
                if note in self.phys:
                    self.phys.remove(note)
                if arp_on:
                    if not latch and note in self.arp_notes:
                        self.arp_notes.remove(note)
                    if not self.arp_notes:
                        self._arp_stop()
                else:
                    self._key_off(note)
        if arp_on and not latch and self.arp_running:
            self.arp_notes = [n for n in self.arp_notes if n in self.phys]
            if not self.arp_notes:
                self._arp_stop()

    # ---------------- modulation ----------------
    def _lfo(self, n):
        P, sr = self.values, self.sr
        sync = int(P["lfo_sync"])
        rate = P["lfo_rate"] if sync == 0 else P["bpm"] / 60.0 / LFO_SYNC_BEATS[sync]
        inc = rate / sr
        ph = self.lfo_phase + inc * np.arange(n)
        wrapped = ph[-1] >= 1.0
        ph %= 1.0
        self.lfo_phase = float((ph[-1] + inc) % 1.0)
        w = int(P["lfo_wave"])
        if w == 0:
            return np.sin(2 * np.pi * ph)
        if w == 1:
            return 1.0 - 4.0 * np.abs(ph - 0.5)
        if w == 2:
            return 2.0 * ph - 1.0
        if w == 3:
            return np.where(ph < 0.5, 1.0, -1.0)
        if wrapped or self.sh_value == 0.0:
            self.sh_value = float(self.rng.uniform(-1, 1))
        return np.full(n, self.sh_value)

    def _cache(self, lfo):
        """Per-block values shared by all voices (unison spreads, pans, morph)."""
        P = self.values
        c = {}
        lm = P["lfo_morph"] * 1.5 * float(lfo.mean())
        for w in ("A", "B"):
            p = w.lower()
            U = int(P[f"{p}_uni"])
            offs = np.linspace(-1, 1, U) if U > 1 else np.zeros(1)
            det = offs * P[f"{p}_det"] * 0.6
            fine = P["b_fine"] / 100.0 if w == "B" else 0.0
            c["U" + w] = U
            c["ratio" + w] = 2.0 ** (P[f"{p}_oct"] + (P[f"{p}_semi"] + fine + det) / 12.0)
            ang = (offs * P["spread"] + 1.0) * math.pi / 4
            c["pan" + w] = np.stack([np.cos(ang), np.sin(ang)]) * (1.2 / math.sqrt(U))
            c["w" + w] = min(max(P[f"{p}_wave"] + lm, 0.0), 3.0)
        c["ratioSub"] = 2.0 ** (P["a_oct"] - 1 + P["a_semi"] / 12.0)
        return c

    def _oscillators(self, vs, F, c, n):
        """All active voices' oscillators at once. F: (V, n) Hz -> (V, 2, n) signal."""
        P, sr = self.values, self.sr
        V = len(vs)
        out = np.zeros((V, 2, n))
        center = np.zeros((V, n))
        fm, ring = P["fm"], P["ring"]
        bm = None

        def run(which, attr):
            U = c["U" + which]
            ph0 = np.stack([getattr(v, attr)[:U] for v in vs])
            dt = np.minimum(F[:, None, :] * (c["ratio" + which][None, :, None] / sr), 0.45)
            ph = frac(ph0[:, :, None] + np.cumsum(dt, axis=2))
            for i, v in enumerate(vs):
                getattr(v, attr)[:U] = ph[i, :, -1]
            return ph, dt

        if P["b_level"] > 0 or fm > 0 or ring > 0:
            ph, dt = run("B", "phB")
            wb = morph_wave(ph, dt, c["wB"])
            if P["b_level"] > 0:
                out += P["b_level"] * np.matmul(c["panB"], wb)
            bm = wb.mean(axis=1)
        if P["a_level"] > 0 or (ring > 0 and bm is not None):
            ph, dt = run("A", "phA")
            if fm > 0 and bm is not None:
                ph = frac(ph + fm * 1.3 * bm[:, None, :])
            wa = morph_wave(ph, dt, c["wA"])
            if P["a_level"] > 0:
                out += P["a_level"] * np.matmul(c["panA"], wa)
            if ring > 0 and bm is not None:
                center += ring * 1.4 * wa.mean(axis=1) * bm
        if P["sub"] > 0:
            ph0 = np.array([v.phS for v in vs])
            ph = frac(ph0[:, None] + np.cumsum(F * (c["ratioSub"] / sr), axis=1))
            for i, v in enumerate(vs):
                v.phS = float(ph[i, -1])
            center += P["sub"] * np.sin(2 * np.pi * ph)
        if P["noise"] > 0:
            out += P["noise"] * 0.6 * self.rng.uniform(-1, 1, (V, 2, n))
        out += 0.75 * center[:, None, :]
        g = 1.0 + P["f_drive"] * 10.0
        return np.tanh(out * (0.5 * g)) / (0.5 * g) ** 0.6

    def _render_voices(self, mix, t, r, P, lfo, cache):
        vs = [v for v in self.voices if v.active]
        if not vs:
            return
        n = r - t
        pre = [v.pre(n, P, lfo, self.sr) for v in vs]
        X = self._oscillators(vs, np.stack([p[0] for p in pre]), cache, n)
        for i, v in enumerate(vs):
            mix[:, t:r] += v.post(X[i], pre[i][1], n, P, lfo, self.sr)

    # ---------------- FX ----------------
    def _fx(self, x, n, B):
        P, sr = self.values, self.sr
        ar = np.arange(n)
        dirt = P["dirt"]
        if dirt > 0.001:
            d = 1.0 + dirt * 14.0
            bias = 0.25 * dirt
            x = (np.tanh(x * d + bias) - math.tanh(bias)) / (1.0 + dirt * 2.2)
        crush = P["crush"]
        if crush > 0.001:
            q = 2.0 ** (15.0 - crush * 12.5)
            x = np.round(x * q) / q
            ds = 1 + int(crush * 20)
            if ds > 1:
                x = x[:, (ar // ds) * ds]
        # chorus (buffer always written so it can fade in cleanly)
        size = self.cbuf.shape[1]
        self.cbuf[:, (self.cw + ar) % size] = x
        ch = P["chorus"]
        if ch > 0.001:
            t = (B + ar) / sr
            wet = np.empty_like(x)
            for c in (0, 1):
                d = (0.014 + 0.005 * np.sin(2 * np.pi * 0.31 * t + c * 1.7)
                     + 0.0015 * np.sin(2 * np.pi * 1.9 * t + c)) * sr
                pos = self.cw + ar - d
                i0 = np.floor(pos).astype(int)
                fr = pos - i0
                wet[c] = (self.cbuf[1 - c, i0 % size] * (1 - fr)
                          + self.cbuf[1 - c, (i0 + 1) % size] * fr)
            x = (x + ch * wet) / (1.0 + 0.45 * ch)
        self.cw = (self.cw + n) % size
        # tempo-synced ping-pong delay
        buf, dsz = self.dl_buf, self.dl_buf.shape[1]
        target = sr * 60.0 / P["bpm"] * DLY_BEATS[int(P["dly_div"])]
        self.dl_d += (target - self.dl_d) * 0.2
        d = int(max(self.dl_d, n + 1))
        taps = buf[:, (self.dl_w - d + ar) % dsz]
        damped, self.dl_zi = lfilter([0.5], [1.0, -0.5], taps, axis=1, zi=self.dl_zi)
        fb = P["dly_fb"]
        widx = (self.dl_w + ar) % dsz
        buf[0, widx] = 0.5 * (x[0] + x[1]) + damped[1] * fb
        buf[1, widx] = damped[0] * fb
        self.dl_w = (self.dl_w + n) % dsz
        x = x + P["dly_mix"] * taps
        # 8-line feedback delay network reverb
        rsz = self.rbuf.shape[1]
        idx = (self.rw - self.rdel[:, None] + ar[None, :]) % rsz
        r = np.take_along_axis(self.rbuf, idx, axis=1)
        mixed = self.H @ r
        damped, self.rzi = lfilter([0.62], [1.0, -0.38], mixed, axis=1, zi=self.rzi)
        rt60 = 0.35 + P["rev_size"] ** 2 * 14.0
        g = 10.0 ** (-3.0 * self.rdel / (rt60 * sr))
        self.rbuf[:, (self.rw + ar) % rsz] = 0.3 * (x[0] + x[1])[None, :] + g[:, None] * damped
        self.rw = (self.rw + n) % rsz
        wet = np.stack([r[0::2].sum(axis=0), r[1::2].sum(axis=0)]) * 0.32
        rm = P["rev_mix"]
        x = x * (1.0 - 0.35 * rm) + wet * rm
        # sidechain-style pump on every beat
        pump = P["pump"]
        if pump > 0.001:
            ph = ((B + ar - self.beat_origin) * (P["bpm"] / 60.0 / sr)) % 1.0
            x = x * (1.0 - pump * np.clip(1.0 - ph / 0.55, 0.0, 1.0) ** 2)
        return x

    # ---------------- render ----------------
    def process(self, outdata, frames):
        for s in range(0, frames, CHUNK):
            m = min(CHUNK, frames - s)
            outdata[s:s + m] = self._render(m).T

    def _render(self, n):
        self._handle_events()
        P, sr, B = self.values, self.sr, self.clock
        lfo = self._lfo(n)
        cache = self._cache(lfo)
        mix = np.zeros((2, n))
        t = 0
        while True:
            r = n
            if self.arp_running:
                r = min(r, int(math.ceil(self.next_step - B)))
                if self.off_at is not None:
                    r = min(r, int(math.ceil(self.off_at - B)))
                r = max(r, t)
            if r > t:
                self._render_voices(mix, t, r, P, lfo[t:r], cache)
                t = r
            if t >= n:
                break
            now = B + t
            if self.off_at is not None and self.off_at <= now:
                for note in self.sounding:
                    self._voice_off(note)
                self.sounding = []
                self.off_at = None
            if self.arp_running and self.next_step <= now:
                self._arp_step()
        x = self._fx(mix, n, B)
        with self.scope_lock:
            self.scope = np.roll(self.scope, -n)
            self.scope[-n:] = 0.5 * (x[0] + x[1])
        self.clock += n
        return np.tanh(x * P["volume"] * 1.5)
