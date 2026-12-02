"""Reusable block-based stereo effects (all vectorised; block size must be < 256 samples
shorter than the shortest delay line, which the engines guarantee by rendering in chunks)."""
import math

import numpy as np
from scipy.linalg import hadamard
from scipy.signal import lfilter

from .engine import _sosfilt_inplace

CHUNK = 256


def frac(x):
    return x - np.floor(x)


class FDNReverb:
    """8-line feedback delay network with damping."""

    def __init__(self, sr):
        base = np.array([1031, 1327, 1523, 1801, 2053, 2399, 2741, 3089])
        self.sr = sr
        self.d = np.maximum((base * sr / 48000).astype(int), CHUNK + 1)
        self.buf = np.zeros((8, 8192))
        self.w = 0
        self.zi = np.zeros((8, 1))
        self.H = hadamard(8) / math.sqrt(8)

    def process(self, x, size, mix, damp=0.38):
        n = x.shape[1]
        ar = np.arange(n)
        L = self.buf.shape[1]
        r = np.take_along_axis(self.buf, (self.w - self.d[:, None] + ar[None, :]) % L, axis=1)
        m, self.zi = lfilter([1 - damp], [1.0, -damp], self.H @ r, axis=1, zi=self.zi)
        rt60 = 0.35 + size ** 2 * 12.0
        g = 10.0 ** (-3.0 * self.d / (rt60 * self.sr))
        self.buf[:, (self.w + ar) % L] = 0.3 * (x[0] + x[1])[None, :] + g[:, None] * m
        self.w = (self.w + n) % L
        if mix <= 0.0005:
            return x
        wet = np.stack([r[0::2].sum(axis=0), r[1::2].sum(axis=0)]) * 0.32
        return x * (1.0 - 0.35 * mix) + wet * mix


class PingPong:
    """Ping-pong echo with damped feedback and smoothed (tape-like) time changes."""

    def __init__(self, sr, max_s=2.5):
        self.sr = sr
        self.buf = np.zeros((2, int(sr * max_s) + 4096))
        self.w = 0
        self.d = sr * 0.3
        self.zi = np.zeros((2, 1))

    def process(self, x, time_s, fb, mix, damp=0.5):
        n = x.shape[1]
        ar = np.arange(n)
        L = self.buf.shape[1]
        self.d += (time_s * self.sr - self.d) * 0.2
        d = int(min(max(self.d, n + 1), L - n - 1))
        taps = self.buf[:, (self.w - d + ar) % L]
        damped, self.zi = lfilter([1 - damp], [1.0, -damp], taps, axis=1, zi=self.zi)
        widx = (self.w + ar) % L
        self.buf[0, widx] = 0.5 * (x[0] + x[1]) + damped[1] * fb
        self.buf[1, widx] = damped[0] * fb
        self.w = (self.w + n) % L
        return x + mix * taps


def biquad(kind, fc, q, sr):
    w = 2 * math.pi * min(max(fc, 10.0), sr * 0.45) / sr
    cw, sw = math.cos(w), math.sin(w)
    al = sw / (2 * q)
    if kind == "lp":
        b = ((1 - cw) / 2, 1 - cw, (1 - cw) / 2)
    else:
        b = ((1 + cw) / 2, -(1 + cw), (1 + cw) / 2)
    a0 = 1 + al
    return [b[0] / a0, b[1] / a0, b[2] / a0, 1.0, -2 * cw / a0, (1 - al) / a0]


class StereoFilter:
    """Two cascaded biquads (e.g. a high-pass + a low-pass) on a stereo signal."""

    def __init__(self):
        self.zi = np.zeros((2, 2, 2))

    def process(self, x, sos):
        y = np.ascontiguousarray(x)
        _sosfilt_inplace(np.asarray(sos, dtype=float), y, self.zi)
        if not np.all(np.isfinite(y)):
            self.zi[:] = 0
            y = np.zeros_like(x)
        return y
