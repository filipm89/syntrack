"""OHMWERK Model 1 — real-time polyphonic subtractive synth engine (analog style).

Signal flow per voice:
  OSC1 + OSC2 + NOISE -> drive -> resonant filter (filter env, key tracking, LFO)
  -> amp envelope (LFO tremolo)
Voices are summed, then sent through a ping-pong delay and a soft clipper.

Audio is rendered in numpy blocks inside the sounddevice callback; the filter
uses scipy's C-implemented sosfilt with coefficients updated every 64 samples.
"""
import math
import threading
from collections import deque

import numpy as np
from scipy.signal import sosfilt, lfilter

try:  # scipy's C kernel: ~100x less call overhead than the public wrapper
    from scipy.signal._sosfilt import _sosfilt as _sosfilt_c
except Exception:  # pragma: no cover
    _sosfilt_c = None


def _sosfilt_inplace(sos, x, zi):
    """Filter x (shape (n_signals, n)) in place; zi (n_signals, n_sections, 2) in place."""
    if _sosfilt_c is not None:
        _sosfilt_c(sos, x, zi)
    else:
        y, zf = sosfilt(sos, x, axis=-1, zi=zi.transpose(1, 0, 2))
        x[:] = y
        zi[:] = zf.transpose(1, 0, 2)

from .params import default_values

BLOCK = 256
SUB = 64            # filter coefficient update interval (samples)
N_VOICES = 8
VOICE_GAIN = 0.5

IDLE, ATTACK, DECAY, RELEASE = 0, 1, 2, 3
_PASS = [1.0, 0.0, 0.0, 1.0, 0.0, 0.0]   # identity biquad section


# --------------------------------------------------------------------------- #
#  Building blocks
# --------------------------------------------------------------------------- #
class Envelope:
    """ADSR: linear attack, exponential decay/release (analog-like)."""

    def __init__(self):
        self.stage = IDLE
        self.level = 0.0

    def gate_on(self):
        self.stage = ATTACK          # attack from current level -> no clicks

    def gate_off(self):
        if self.stage != IDLE:
            self.stage = RELEASE

    def render(self, n, a, d, s, r, sr):
        out = np.empty(n)
        i = 0
        while i < n:
            m = n - i
            if self.stage == IDLE:
                out[i:] = 0.0
                self.level = 0.0
                break
            if self.stage == ATTACK:
                rate = 1.0 / (max(a, 1e-4) * sr)
                need = max(1, int(math.ceil((1.0 - self.level) / rate)))
                take = min(m, need)
                seg = np.minimum(self.level + rate * np.arange(1, take + 1), 1.0)
                out[i:i + take] = seg
                self.level = float(seg[-1])
                i += take
                if self.level >= 1.0:
                    self.stage = DECAY
                continue
            k = np.arange(1, m + 1)
            if self.stage == DECAY:          # decays toward sustain and holds there
                c = math.exp(-5.0 / (max(d, 1e-4) * sr))
                seg = s + (self.level - s) * c ** k
            else:                            # RELEASE
                c = math.exp(-5.0 / (max(r, 1e-4) * sr))
                seg = self.level * c ** k
            out[i:] = seg
            self.level = float(seg[-1])
            if self.stage == RELEASE and self.level < 1e-4:
                self.stage, self.level = IDLE, 0.0
            break
        return out


def _polyblep(t, dt):
    """Band-limited step correction (reduces aliasing on saw/square)."""
    out = np.zeros_like(t)
    m = t < dt
    x = t[m] / dt[m]
    out[m] = x + x - x * x - 1.0
    m = t > 1.0 - dt
    x = (t[m] - 1.0) / dt[m]
    out[m] = x * x + x + x + 1.0
    return out


def oscillator(phase, dt, wave, pw):
    if wave == 0:                                   # sine
        return np.sin(2 * np.pi * phase)
    if wave == 1:                                   # triangle
        return 4.0 * np.abs(phase - 0.5) - 1.0
    if wave == 2:                                   # saw
        return 2.0 * phase - 1.0 - _polyblep(phase, dt)
    width = 0.5 if wave == 3 else pw                # square / pulse
    sq = np.where(phase < width, 1.0, -1.0)
    sq += _polyblep(phase, dt)
    sq -= _polyblep((phase + 1.0 - width) % 1.0, dt)
    return sq


def biquad(mode, fc, q, sr):
    """RBJ cookbook biquad -> sos row [b0 b1 b2 a0 a1 a2] (normalised)."""
    w = 2 * math.pi * fc / sr
    cw, sw = math.cos(w), math.sin(w)
    alpha = sw / (2 * q)
    if mode == "lp":
        b = [(1 - cw) / 2, 1 - cw, (1 - cw) / 2]
    elif mode == "hp":
        b = [(1 + cw) / 2, -(1 + cw), (1 + cw) / 2]
    else:  # band-pass, 0 dB peak
        b = [alpha, 0.0, -alpha]
    a0 = 1 + alpha
    return [b[0] / a0, b[1] / a0, b[2] / a0, 1.0, -2 * cw / a0, (1 - alpha) / a0]


def filter_sos(mode, fc, res, sr):
    """Return (sos[2x6], gain compensation) for the selected filter mode."""
    if mode == 0:   # LP24: two cascaded sections, resonance on the second (ladder-ish)
        q2 = 0.6 + 24.0 * res ** 2.2
        return [biquad("lp", fc, 0.54, sr), biquad("lp", fc, q2, sr)], 1.0 / (1.0 + 1.6 * res)
    q = 0.707 + 14.0 * res ** 2.2
    if mode == 1:
        return [biquad("lp", fc, q, sr), _PASS], 1.0 / (1.0 + 1.2 * res)
    if mode == 2:
        return [biquad("bp", fc, 0.8 + 10 * res ** 2, sr), _PASS], 1.6
    return [biquad("hp", fc, q, sr), _PASS], 1.0 / (1.0 + 1.2 * res)


def note_to_hz(semis):
    return 440.0 * 2.0 ** ((semis - 69.0) / 12.0)


# --------------------------------------------------------------------------- #
#  Voice
# --------------------------------------------------------------------------- #
class Voice:
    def __init__(self, rng):
        self.rng = rng
        self.note = -1
        self.gate = False
        self.age = 0
        self.pitch = 60.0          # current (gliding) pitch in semitones
        self.target = 60.0
        self.ph1 = 0.0
        self.ph2 = 0.0
        self.zi = np.zeros((1, 2, 2))
        self.amp_env = Envelope()
        self.filt_env = Envelope()

    @property
    def active(self):
        return self.amp_env.stage != IDLE

    def start(self, note, from_pitch, age, retrigger=True):
        if not self.active:
            self.ph1 = self.rng.random()
            self.ph2 = self.rng.random()
            self.zi[:] = 0.0
        self.note = note
        self.target = float(note)
        self.pitch = float(from_pitch) if from_pitch is not None else float(note)
        self.gate = True
        self.age = age
        if retrigger:
            self.amp_env.gate_on()
            self.filt_env.gate_on()

    def release(self):
        self.gate = False
        self.amp_env.gate_off()
        self.filt_env.gate_off()

    def render(self, n, P, lfo, sr):
        k = np.arange(1, n + 1)
        # ---- pitch (glide + vibrato) ----
        glide = P["glide"]
        if glide > 0.0005 and abs(self.pitch - self.target) > 1e-4:
            c = math.exp(-4.0 / (glide * sr))
            pitch = self.target + (self.pitch - self.target) * c ** k
        else:
            pitch = np.full(n, self.target)
        self.pitch = float(pitch[-1])
        if P["lfo_pitch"] > 0:
            pitch = pitch + lfo * P["lfo_pitch"]
        freq = note_to_hz(pitch)

        # ---- oscillators ----
        mix = np.zeros(n)
        pw = P["pw"]
        if P["osc1_level"] > 0:
            dt = np.minimum(freq * 2.0 ** (P["osc1_oct"] - 2) / sr, 0.49)
            ph = (self.ph1 + np.cumsum(dt)) % 1.0
            self.ph1 = float(ph[-1])
            mix += P["osc1_level"] * oscillator(ph, dt, int(P["osc1_wave"]), pw)
        if P["osc2_level"] > 0:
            shift = P["osc2_oct"] - 2 + (P["osc2_semi"] + P["osc2_fine"] / 100.0) / 12.0
            dt = np.minimum(freq * 2.0 ** shift / sr, 0.49)
            ph = (self.ph2 + np.cumsum(dt)) % 1.0
            self.ph2 = float(ph[-1])
            mix += P["osc2_level"] * oscillator(ph, dt, int(P["osc2_wave"]), pw)
        if P["noise_level"] > 0:
            mix += P["noise_level"] * self.rng.uniform(-1, 1, n)

        # ---- drive ----
        g = 1.0 + P["drive"] * 9.0
        x = np.tanh(mix * 0.6 * g) / (0.6 * g) ** 0.6

        # ---- filter (coefficients updated every SUB samples) ----
        fenv = self.filt_env.render(n, P["fenv_a"], P["fenv_d"], P["fenv_s"], P["fenv_r"], sr)
        base = (math.log2(P["cutoff"]) + P["keytrack"] * (self.target - 60.0) / 12.0)
        mode, res = int(P["filter_mode"]), P["res"]
        y = np.empty((1, n))
        for s0 in range(0, n, SUB):
            s1 = min(n, s0 + SUB)
            oct_ = base + P["env_amt"] * 7.0 * fenv[s0] + P["lfo_filter"] * lfo[s0]
            fc = min(max(2.0 ** oct_, 20.0), sr * 0.45)
            sos, gain = filter_sos(mode, fc, res, sr)
            seg = x[None, s0:s1] * gain
            _sosfilt_inplace(np.array(sos), seg, self.zi)
            y[:, s0:s1] = seg
        y = y[0]
        if not np.all(np.isfinite(y)):       # safety net against blow-ups
            self.zi[:] = 0.0
            y[:] = 0.0
        y = np.tanh(y)

        # ---- amplifier ----
        amp = self.amp_env.render(n, P["aenv_a"], P["aenv_d"], P["aenv_s"], P["aenv_r"], sr)
        if P["lfo_amp"] > 0:
            amp = amp * (1.0 - P["lfo_amp"] * 0.5 * (1.0 + lfo))
        return y * amp * VOICE_GAIN


# --------------------------------------------------------------------------- #
#  Engine
# --------------------------------------------------------------------------- #
class SynthEngine:
    def __init__(self):
        self.values = default_values()
        self.events = deque()
        self.rng = np.random.default_rng()
        self.voices = [Voice(self.rng) for _ in range(N_VOICES)]
        self.counter = 0
        self.last_pitch = None
        self.mono_stack = []
        self.mode = 0
        self.lfo_phase = 0.0
        self.sh_value = 0.0
        self.scope = np.zeros(4096)
        self.scope_lock = threading.Lock()
        self._init_rate(48000)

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
        self._init_rate(sr)

    # ---------------- internals ----------------
    def _init_rate(self, sr):
        self.sr = sr
        size = int(sr * 2.0) + 4096
        self.dl_buf = np.zeros((2, size))
        self.dl_w = 0
        self.dl_d = float(sr * 0.35)
        self.dl_zi = np.zeros((2, 1))

    def _alloc_voice(self):
        for v in self.voices:
            if not v.active:
                return v
        releasing = [v for v in self.voices if not v.gate]
        if releasing:
            return min(releasing, key=lambda v: v.amp_env.level)
        return min(self.voices, key=lambda v: v.age)

    def _handle_events(self):
        P = self.values
        mode = int(P["voice_mode"])
        if mode != self.mode:
            self.mode = mode
            self.mono_stack.clear()
            for v in self.voices:
                v.release()
        glide_on = P["glide"] > 0.0005
        while self.events:
            kind, note = self.events.popleft()
            self.counter += 1
            if kind == "panic":
                self.mono_stack.clear()
                for v in self.voices:
                    v.release()
                continue
            if mode == 0:  # ---------- POLY ----------
                if kind == "on":
                    v = next((v for v in self.voices if v.gate and v.note == note), None)
                    if v is None:
                        v = self._alloc_voice()
                    v.start(note, self.last_pitch if glide_on else None, self.counter)
                    self.last_pitch = note
                else:
                    for v in self.voices:
                        if v.gate and v.note == note:
                            v.release()
            else:          # ---------- MONO (last-note priority, legato) ----------
                v = self.voices[0]
                if kind == "on":
                    legato = bool(self.mono_stack) and v.gate
                    if note in self.mono_stack:
                        self.mono_stack.remove(note)
                    self.mono_stack.append(note)
                    v.start(note, v.pitch if (glide_on and v.active) else None,
                            self.counter, retrigger=not legato)
                else:
                    if note not in self.mono_stack:
                        continue
                    top = self.mono_stack[-1] == note
                    self.mono_stack.remove(note)
                    if self.mono_stack and top:
                        nxt = self.mono_stack[-1]
                        v.start(nxt, v.pitch if glide_on else None, self.counter, retrigger=False)
                    elif not self.mono_stack:
                        v.release()

    def _lfo(self, n):
        P, sr = self.values, self.sr
        inc = P["lfo_rate"] / sr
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
        if wrapped:
            self.sh_value = self.rng.uniform(-1, 1)
        return np.full(n, self.sh_value)

    def _delay(self, x):
        P, n = self.values, len(x)
        buf, size = self.dl_buf, self.dl_buf.shape[1]
        target = P["delay_time"] * self.sr
        self.dl_d += (target - self.dl_d) * 0.15          # smooth (tape-like) time changes
        d = int(max(self.dl_d, n + 1))
        idx = (self.dl_w - d + np.arange(n)) % size
        taps = buf[:, idx]
        # one-pole low-pass damping in the feedback path
        damped, self.dl_zi = lfilter([0.45], [1.0, -0.55], taps, axis=1, zi=self.dl_zi)
        fb = P["delay_fb"]
        widx = (self.dl_w + np.arange(n)) % size
        buf[0, widx] = x + damped[1] * fb       # ping-pong: R feeds L
        buf[1, widx] = damped[0] * fb           #            L feeds R
        self.dl_w = (self.dl_w + n) % size
        mix = P["delay_mix"]
        dry = x * (1.0 - 0.4 * mix)
        return dry + mix * taps[0], dry + mix * taps[1]

    def process(self, outdata, frames):
        """Render `frames` stereo samples into outdata (called from the audio thread)."""
        self._handle_events()
        P = self.values
        lfo = self._lfo(frames)
        mix = np.zeros(frames)
        for v in self.voices:
            if v.active:
                mix += v.render(frames, P, lfo, self.sr)
        with self.scope_lock:      # scope shows the pre-volume voice mix
            self.scope = np.roll(self.scope, -frames)
            self.scope[-frames:] = mix
        mix *= P["volume"] * 1.4
        left, right = self._delay(mix)
        outdata[:, 0] = np.tanh(left)
        outdata[:, 1] = np.tanh(right)
