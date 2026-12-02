"""PXL-8 chip console parameters."""
from ..params import Param

WAVES = ["PULSE", "TRI", "SAW", "NOISE", "WAVE"]
TABLES = ["SOFT", "BUZZ", "ORGAN", "BELL", "VOX", "SQUISH", "STAIRS", "ALIEN"]
TICKS = ["50Hz", "60Hz", "120Hz", "240Hz"]
TICK_HZ = [50.0, 60.0, 120.0, 240.0]
LORATES = ["OFF", "22k", "11k", "8k", "5k"]
LORATE_HZ = [None, 22050, 11025, 8000, 5000]
DUTIES = [0.125, 0.25, 0.5, 0.75]
N_MAC = 16
ARP_RANGE = (-12, 12)


def _p(*a, **k):
    return Param(*a, **k)


PARAMS = [
    # sound source
    _p("wave", "WAVE", options=WAVES, default=0),
    _p("table", "TABLE", options=TABLES, default=0),
    _p("noise_mode", "NOISE", options=["LONG", "SHORT"], default=0),
    _p("oct", "OCT", -3, 3, 0, integer=True, fmt="{:+.0f}"),
    _p("fine", "FINE", -50, 50, 0, fmt="{:+.0f}", unit="ct"),
    # macro engine
    _p("tick", "TICK", options=TICKS, default=1),
    _p("vol_len", "VOL LEN", 1, 16, 16, integer=True, fmt="{:.0f}"),
    _p("vol_loop", "VOL LOOP", options=["OFF", "ON"], default=0),
    _p("arp_len", "ARP LEN", 1, 16, 1, integer=True, fmt="{:.0f}"),
    _p("arp_spd", "ARP SPD", 1, 8, 1, integer=True, fmt="{:.0f}", unit="tk"),
    _p("duty_len", "DUTY LEN", 1, 16, 1, integer=True, fmt="{:.0f}"),
    _p("release", "RELEASE", 0, 60, 6, integer=True, fmt="{:.0f}", unit="tk"),
    # pitch fx
    _p("sweep", "SWEEP", -2, 2, 0, curve="bisq", fmt="{:+.2f}", unit="st"),
    _p("vib_depth", "VIB DEPTH", 0, 2, 0, curve="sq", fmt="{:.2f}", unit="st"),
    _p("vib_speed", "VIB SPEED", 2, 32, 8, integer=True, fmt="{:.0f}", unit="tk"),
    _p("vib_delay", "VIB DELAY", 0, 60, 10, integer=True, fmt="{:.0f}", unit="tk"),
    _p("glide", "GLIDE", 0, 1, 0, curve="sq", unit="s"),
    # console
    _p("channels", "CHANNELS", 1, 8, 4, integer=True, fmt="{:.0f}"),
    _p("stereo", "STEREO", 0, 1, 0.3),
    _p("lorate", "LO-RATE", options=LORATES, default=0),
    _p("tone", "TONE", 800, 20000, 14000, curve="log", unit="Hz"),
    _p("echo_time", "ECHO", 0.05, 1.0, 0.25, curve="log", unit="s"),
    _p("echo_fb", "FEEDBACK", 0, 0.85, 0.35),
    _p("echo_mix", "ECHO MIX", 0, 1, 0),
    _p("volume", "VOLUME", 0, 1, 0.7),
]
_VOL_DEFAULT = [15, 13, 12, 11, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10, 10]
PARAMS += [_p(f"vm{i}", f"VOL {i + 1}", 0, 15, _VOL_DEFAULT[i], integer=True) for i in range(N_MAC)]
PARAMS += [_p(f"am{i}", f"ARP {i + 1}", *ARP_RANGE, 0, integer=True) for i in range(N_MAC)]
PARAMS += [_p(f"dm{i}", f"DUTY {i + 1}", 0, 3, 2, integer=True) for i in range(N_MAC)]

PARAM_MAP = {p.key: p for p in PARAMS}
