"""Parameter definitions shared by the audio engine and the UI.

Each parameter has a range, a default and a mapping curve between the knob's
normalised position (0..1) and the real value.
"""
from dataclasses import dataclass, field
import math

WAVES = ["SINE", "TRI", "SAW", "SQR", "PULSE"]
FOOTAGES = ["32'", "16'", "8'", "4'", "2'"]   # Moog-style octave ranges
FILTER_MODES = ["LP24", "LP12", "BP", "HP"]
LFO_WAVES = ["SINE", "TRI", "SAW", "SQR", "S&H"]
VOICE_MODES = ["POLY", "MONO"]


@dataclass
class Param:
    key: str
    label: str
    lo: float = 0.0
    hi: float = 1.0
    default: float = 0.0
    curve: str = "lin"          # lin | log | sq (fine near lo) | bisq (bipolar, fine near 0)
    options: list = field(default_factory=list)   # discrete switch positions
    unit: str = ""
    fmt: str = "{:.2f}"
    integer: bool = False

    @property
    def discrete(self):
        return bool(self.options) or self.integer

    def steps(self):
        if self.options:
            return len(self.options)
        if self.integer:
            return int(self.hi - self.lo) + 1
        return 0

    def to_norm(self, v):
        if self.options:
            return v / max(1, len(self.options) - 1)
        v = min(max(v, self.lo), self.hi)
        if self.curve == "log":
            return math.log(v / self.lo) / math.log(self.hi / self.lo)
        if self.curve == "bisq":
            u = math.copysign(math.sqrt(abs(v) / self.hi), v)
            return (u + 1.0) / 2.0
        n = (v - self.lo) / (self.hi - self.lo)
        if self.curve == "sq":
            return math.sqrt(n)
        return n

    def from_norm(self, n):
        n = min(max(n, 0.0), 1.0)
        if self.options:
            return float(round(n * (len(self.options) - 1)))
        if self.curve == "log":
            v = self.lo * (self.hi / self.lo) ** n
        elif self.curve == "sq":
            v = self.lo + (self.hi - self.lo) * n * n
        elif self.curve == "bisq":
            u = 2.0 * n - 1.0
            v = math.copysign(u * u, u) * self.hi
        else:
            v = self.lo + (self.hi - self.lo) * n
        if self.integer:
            v = float(round(v))
        return v

    def text(self, v):
        if self.options:
            return self.options[int(v)]
        if self.unit == "morph":
            names = ["SIN", "TRI", "SAW", "SQR"]
            i = min(int(v), 2)
            f = v - i
            if f < 0.05:
                return names[i]
            if f > 0.95:
                return names[i + 1]
            return f"{names[i]}>{names[i + 1]}"
        if self.unit == "s":
            return f"{v * 1000:.0f} ms" if v < 1 else f"{v:.2f} s"
        if self.unit == "Hz":
            return f"{v / 1000:.2f} kHz" if v >= 1000 else f"{v:.1f} Hz"
        return self.fmt.format(v) + (f" {self.unit}" if self.unit else "")


def _p(*args, **kw):
    return Param(*args, **kw)


PARAMS = [
    # Oscillators
    _p("osc1_wave", "WAVE", options=WAVES, default=2),
    _p("osc1_oct", "RANGE", options=FOOTAGES, default=2),
    _p("osc1_level", "LEVEL", default=0.8),
    _p("osc2_wave", "WAVE", options=WAVES, default=2),
    _p("osc2_oct", "RANGE", options=FOOTAGES, default=2),
    _p("osc2_semi", "SEMI", -12, 12, 0, integer=True, fmt="{:+.0f}"),
    _p("osc2_fine", "DETUNE", -50, 50, 7, fmt="{:+.0f}", unit="ct"),
    _p("osc2_level", "LEVEL", default=0.6),
    _p("pw", "PW", 0.05, 0.5, 0.25, fmt="{:.2f}"),
    _p("noise_level", "NOISE", default=0.0),
    # Filter
    _p("cutoff", "CUTOFF", 20, 18000, 1800, curve="log", unit="Hz"),
    _p("res", "EMPHASIS", default=0.3),
    _p("drive", "DRIVE", default=0.2),
    _p("env_amt", "CONTOUR", -1, 1, 0.4, fmt="{:+.2f}"),
    _p("keytrack", "KEY TRK", default=0.5),
    _p("filter_mode", "MODE", options=FILTER_MODES, default=0),
    # Filter envelope
    _p("fenv_a", "ATTACK", 0.001, 10, 0.005, curve="log", unit="s"),
    _p("fenv_d", "DECAY", 0.001, 10, 0.4, curve="log", unit="s"),
    _p("fenv_s", "SUSTAIN", default=0.3),
    _p("fenv_r", "RELEASE", 0.001, 10, 0.3, curve="log", unit="s"),
    # Amp envelope
    _p("aenv_a", "ATTACK", 0.001, 10, 0.005, curve="log", unit="s"),
    _p("aenv_d", "DECAY", 0.001, 10, 0.3, curve="log", unit="s"),
    _p("aenv_s", "SUSTAIN", default=0.8),
    _p("aenv_r", "RELEASE", 0.001, 10, 0.25, curve="log", unit="s"),
    # LFO
    _p("lfo_rate", "RATE", 0.05, 20, 5, curve="log", unit="Hz"),
    _p("lfo_wave", "WAVE", options=LFO_WAVES, default=1),
    _p("lfo_pitch", "> PITCH", 0, 12, 0, curve="sq", fmt="{:.2f}", unit="st"),
    _p("lfo_filter", "> FILTER", 0, 4, 0, curve="sq", fmt="{:.2f}", unit="oct"),
    _p("lfo_amp", "> AMP", default=0.0),
    # Delay
    _p("delay_time", "TIME", 0.03, 1.5, 0.35, curve="log", unit="s"),
    _p("delay_fb", "FEEDBACK", 0, 0.92, 0.35),
    _p("delay_mix", "MIX", default=0.0),
    # Master
    _p("glide", "GLIDE", 0, 2, 0, curve="sq", unit="s"),
    _p("voice_mode", "VOICES", options=VOICE_MODES, default=0),
    _p("volume", "VOLUME", default=0.7),
]

PARAM_MAP = {p.key: p for p in PARAMS}


def default_values():
    return {p.key: float(p.default) for p in PARAMS}
