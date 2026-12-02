"""NX-9 NEONCORE parameter set."""
from ..params import Param

MORPH = "morph"
FILTER_TYPES = ["LP24", "LP12", "BP", "HP", "NOTCH"]
LFO_WAVES = ["SINE", "TRI", "SAW", "SQR", "S&H"]
LFO_SYNC = ["FREE", "1/1", "1/2", "1/4", "1/8", "1/16", "1/4T", "1/8T", "1/16T"]
LFO_SYNC_BEATS = [None, 4.0, 2.0, 1.0, 0.5, 0.25, 2 / 3, 1 / 3, 1 / 6]
ARP_MODES = ["UP", "DOWN", "UP-DN", "RAND", "ORDER", "CHORD"]
ARP_RATES = ["1/4", "1/8", "1/8T", "1/16", "1/16T", "1/32"]
ARP_BEATS = [1.0, 0.5, 1 / 3, 0.25, 1 / 6, 0.125]
DLY_DIVS = ["1/16", "1/8T", "1/8", "1/8D", "1/4", "1/4D", "1/2"]
DLY_BEATS = [0.25, 1 / 3, 0.5, 0.75, 1.0, 1.5, 2.0]
STEP_STATES = ["OFF", "ON", "ACC", "+OCT"]
N_STEPS = 16


def _p(*a, **k):
    return Param(*a, **k)


PARAMS = [
    # OSC A
    _p("a_wave", "SHAPE", 0, 3, 2, unit=MORPH),
    _p("a_oct", "OCT", -3, 3, 0, integer=True, fmt="{:+.0f}"),
    _p("a_semi", "SEMI", -12, 12, 0, integer=True, fmt="{:+.0f}"),
    _p("a_uni", "UNISON", 1, 7, 1, integer=True, fmt="{:.0f}", unit="v"),
    _p("a_det", "DETUNE", 0, 1, 0.3),
    _p("a_level", "LEVEL", 0, 1, 0.8),
    # OSC B
    _p("b_wave", "SHAPE", 0, 3, 2, unit=MORPH),
    _p("b_oct", "OCT", -3, 3, 0, integer=True, fmt="{:+.0f}"),
    _p("b_semi", "SEMI", -12, 12, 0, integer=True, fmt="{:+.0f}"),
    _p("b_fine", "FINE", -100, 100, 0, fmt="{:+.0f}", unit="ct"),
    _p("b_uni", "UNISON", 1, 7, 1, integer=True, fmt="{:.0f}", unit="v"),
    _p("b_det", "DETUNE", 0, 1, 0.3),
    _p("b_level", "LEVEL", 0, 1, 0.0),
    # MIX / MOD
    _p("fm", "FM B>A", 0, 1, 0, curve="sq"),
    _p("ring", "RING", 0, 1, 0),
    _p("sub", "SUB", 0, 1, 0),
    _p("noise", "NOISE", 0, 1, 0),
    _p("spread", "WIDTH", 0, 1, 0.6),
    # FILTER
    _p("f_type", "TYPE", options=FILTER_TYPES, default=0),
    _p("cutoff", "CUTOFF", 20, 20000, 3000, curve="log", unit="Hz"),
    _p("res", "RESO", 0, 1, 0.2),
    _p("f_env", "ENV AMT", -1, 1, 0.3, fmt="{:+.2f}"),
    _p("f_key", "KEYTRK", 0, 1, 0.5),
    _p("f_drive", "DRIVE", 0, 1, 0.1),
    # AMP ENV
    _p("amp_a", "ATTACK", 0.001, 10, 0.005, curve="log", unit="s"),
    _p("amp_d", "DECAY", 0.001, 10, 0.3, curve="log", unit="s"),
    _p("amp_s", "SUSTAIN", 0, 1, 0.8),
    _p("amp_r", "RELEASE", 0.001, 10, 0.3, curve="log", unit="s"),
    # MOD ENV (-> filter env amount and pitch)
    _p("mod_a", "ATTACK", 0.001, 10, 0.005, curve="log", unit="s"),
    _p("mod_d", "DECAY", 0.001, 10, 0.4, curve="log", unit="s"),
    _p("mod_s", "SUSTAIN", 0, 1, 0.2),
    _p("mod_r", "RELEASE", 0.001, 10, 0.3, curve="log", unit="s"),
    _p("pitch_env", "> PITCH", -36, 36, 0, curve="bisq", fmt="{:+.1f}", unit="st"),
    # LFO
    _p("lfo_wave", "WAVE", options=LFO_WAVES, default=0),
    _p("lfo_sync", "SYNC", options=LFO_SYNC, default=0),
    _p("lfo_rate", "RATE", 0.03, 30, 4, curve="log", unit="Hz"),
    _p("lfo_cut", "> CUTOFF", -4, 4, 0, curve="bisq", fmt="{:+.2f}", unit="oct"),
    _p("lfo_pitch", "> PITCH", 0, 12, 0, curve="sq", fmt="{:.2f}", unit="st"),
    _p("lfo_morph", "> SHAPE", 0, 1, 0),
    _p("lfo_amp", "> AMP", 0, 1, 0),
    # ARP
    _p("arp_on", "ARP", options=["OFF", "ON"], default=0),
    _p("arp_mode", "MODE", options=ARP_MODES, default=0),
    _p("arp_rate", "RATE", options=ARP_RATES, default=3),
    _p("arp_oct", "OCTAVES", 1, 4, 1, integer=True, fmt="{:.0f}"),
    _p("arp_gate", "GATE", 0.05, 1, 0.5),
    _p("arp_swing", "SWING", 0, 0.75, 0),
    _p("arp_len", "STEPS", 1, 16, 16, integer=True, fmt="{:.0f}"),
    _p("arp_latch", "LATCH", options=["OFF", "ON"], default=0),
    # FX
    _p("dirt", "GRIT", 0, 1, 0),
    _p("crush", "CRUSH", 0, 1, 0, curve="sq"),
    _p("chorus", "CHORUS", 0, 1, 0),
    _p("dly_div", "DLY TIME", options=DLY_DIVS, default=3),
    _p("dly_fb", "DLY FDBK", 0, 0.9, 0.35),
    _p("dly_mix", "DLY MIX", 0, 1, 0),
    _p("rev_size", "VERB SIZE", 0, 1, 0.5),
    _p("rev_mix", "VERB MIX", 0, 1, 0.15),
    _p("pump", "PUMP", 0, 1, 0),
    # MASTER
    _p("bpm", "BPM", 60, 200, 120, integer=True, fmt="{:.0f}"),
    _p("glide", "GLIDE", 0, 1.5, 0, curve="sq", unit="s"),
    _p("voice_mode", "VOICES", options=["POLY", "MONO"], default=0),
    _p("volume", "VOLUME", 0, 1, 0.7),
]
# hidden step-pattern params (edited with the step grid, stored in presets)
PARAMS += [_p(f"st{i}", f"STEP {i + 1}", options=STEP_STATES, default=1) for i in range(N_STEPS)]

PARAM_MAP = {p.key: p for p in PARAMS}


def default_values():
    return {p.key: float(p.default) for p in PARAMS}
