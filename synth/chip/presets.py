"""PXL-8 factory presets.

wave: 0 PULSE, 1 TRI, 2 SAW, 3 NOISE, 4 WAVE      table: 0 SOFT 1 BUZZ 2 ORGAN 3 BELL
duty macro values: 0=12.5% 1=25% 2=50% 3=75%         4 VOX 5 SQUISH 6 STAIRS 7 ALIEN
tick: 0 50Hz, 1 60Hz, 2 120Hz, 3 240Hz            lorate: 0 OFF 1 22k 2 11k 3 8k 4 5k
"""
import numpy as np

from ..preset_lib import PresetLibrary
from .params import PARAMS, N_MAC


def _mac(prefix, values, len_key, pad):
    d = {f"{prefix}{i}": float(values[i] if i < len(values) else pad) for i in range(N_MAC)}
    d[len_key] = float(len(values))
    return d


def vol(*v):
    return _mac("vm", v, "vol_len", v[-1])


def arp(*v):
    return _mac("am", v, "arp_len", 0)


def duty(*v):
    return _mac("dm", v, "duty_len", v[-1])


def P(*parts, **kw):
    d = {}
    for p in parts:
        d.update(p)
    d.update(kw)
    return d


FADE = vol(15, 15, 14, 14, 13, 13, 12, 12, 11, 10, 9, 8, 6, 4, 2, 0)

LIBRARY = {
    "LEAD": {
        "Hero Theme": P(duty(1), vol(15, 14, 13, 12, 12, 11, 11, 11), vib_depth=0.25,
                        vib_speed=8, vib_delay=15, echo_mix=0.2, echo_time=0.2),
        "Duty Cycler": P(duty(0, 1, 2, 1), vol(14, 13, 12, 12), vib_depth=0.2, vib_delay=20),
        "Wavetable Wail": P(vol(15, 14, 13, 13), wave=4, table=4, vib_depth=0.35, vib_delay=10,
                            glide=0.05, channels=1),
        "Square Hero Mono": P(duty(2), vol(15, 13, 12), channels=1, glide=0.08, vib_depth=0.3,
                              vib_delay=18),
        "Echo Flute": P(vol(8, 11, 13, 14, 14, 13, 12, 12), wave=4, table=0, echo_mix=0.35,
                        echo_time=0.3, echo_fb=0.45, vib_depth=0.2, vib_delay=12),
        "Overworld 12.5": P(duty(0), vol(15, 12, 10, 9, 9), echo_mix=0.15),
    },
    "BASS": {
        "Tri Bass": P(wave=1, oct=-1, release=2, **vol(15)),
        "Pulse Bass": P(duty(1), vol(15, 13, 11, 10, 9, 9), oct=-1, release=3),
        "Octave Bounce": P(duty(2), arp(0, 12), vol(12), oct=-1, arp_spd=2),
        "Saw Grit": P(wave=2, oct=-1, lorate=2, **vol(15, 14, 12, 11, 10)),
        "Slap Wave": P(wave=4, table=1, oct=-1, **vol(15, 11, 9, 8, 7, 7)),
        "Sub Drop": P(wave=1, oct=-2, sweep=-0.12, release=4, **vol(15)),
    },
    "ARP": {
        "Major Chord": P(duty(2), arp(0, 4, 7), vol(13, 12, 11, 10, 10)),
        "Minor Chord": P(duty(2), arp(0, 3, 7), vol(13, 12, 11, 10, 10)),
        "Seventh Shimmer": P(duty(1), arp(0, 4, 7, 11), vol(12, 11, 10, 10), echo_mix=0.3,
                             echo_fb=0.4),
        "Power Fifth": P(duty(0), arp(0, 7, 12), vol(14, 13, 12), arp_spd=2),
        "Sus Sparkle": P(arp(0, 5, 7, 12), vol(14, 12, 10, 9, 8), wave=4, table=3, tick=2,
                         arp_spd=2, echo_mix=0.3),
        "Dim Spooky": P(arp(0, 3, 6, 9), vol(12, 11, 10), wave=4, table=4, vib_depth=0.15,
                        vib_delay=0),
    },
    "DRUMS": {
        "Kick": P(wave=1, oct=-1, sweep=-1.2, release=0, **vol(15, 15, 13, 10, 6, 3, 0)),
        "Snare": P(wave=3, release=0, **vol(15, 12, 9, 7, 5, 3, 2, 1, 0)),
        "Closed Hat": P(wave=3, noise_mode=1, oct=2, release=0, **vol(12, 6, 2, 0)),
        "Open Hat": P(wave=3, oct=2, release=1, **vol(12, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0)),
        "Tom": P(duty(2), oct=-1, sweep=-0.5, release=0, **vol(15, 13, 11, 9, 7, 5, 3, 1, 0)),
        "Clap Burst": P(wave=3, release=0, **vol(15, 0, 14, 0, 12, 9, 6, 4, 2, 0)),
    },
    "SFX": {
        "Coin Get": P(duty(1), arp(0, 0, 0, 0, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5), oct=1,
                      release=0, **vol(15, 15, 15, 15, 14, 13, 12, 10, 8, 6, 4, 2, 0)),
        "Jump": P(duty(1), sweep=0.6, release=0, **vol(15, 14, 13, 12, 11, 10, 8, 6, 4, 2, 0)),
        "Laser": P(duty(0), oct=1, sweep=-1.5, release=0,
                   **vol(15, 14, 13, 12, 11, 10, 9, 8, 6, 4, 2, 0)),
        "Power Up": P(duty(2), arp(0, 4, 7, 12, 16, 19, 24, 28, 31, 36, 40, 43), FADE,
                      release=0),
        "Explosion": P(wave=3, oct=-2, sweep=-0.3, lorate=3, release=0,
                       **vol(15, 15, 14, 13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 0)),
        "Hurt": P(duty(3), sweep=-0.8, vib_depth=2, vib_speed=2, vib_delay=0, release=0,
                  **vol(15, 14, 12, 10, 8, 6, 4, 2, 0)),
    },
    "ATMOS": {
        "Cave Echo": P(vol(4, 6, 8, 10, 12, 13, 14, 14), wave=4, table=0, echo_time=0.35,
                       echo_fb=0.6, echo_mix=0.5, vib_depth=0.15, vib_delay=20, release=20),
        "Twinkle": P(wave=4, table=3, oct=1, echo_mix=0.45, echo_fb=0.5,
                     **vol(15, 11, 8, 6, 5, 4, 3, 3, 2, 2, 2, 1, 1, 1, 0)),
        "Tremolo Strings": P(duty(1, 2), vol(12, 10, 12, 10), vol_loop=1, vib_depth=0.2,
                             vib_delay=12, release=12),
        "Haunted Organ": P(vol(13), wave=4, table=2, vib_depth=0.2, vib_delay=20,
                           echo_mix=0.4, echo_fb=0.5, release=15),
        "Lo-Fi Choir": P(vol(3, 6, 9, 11, 12, 12), wave=4, table=4, lorate=3, echo_mix=0.3,
                         release=20, vib_depth=0.15),
        "Star Field": P(wave=3, noise_mode=1, oct=1, tone=6000, echo_mix=0.5, echo_fb=0.55,
                        **vol(10, 8, 6, 5, 4, 3, 2, 1, 0)),
    },
}


def _random(v):
    r = np.random.default_rng()
    c = r.choice
    v.update(wave=float(c([0, 0, 0, 1, 2, 3, 4, 4])), table=float(r.integers(0, 8)),
             noise_mode=float(r.random() < 0.3), oct=float(c([-1, 0, 0, 1])),
             tick=float(c([1, 1, 2])), vol_loop=float(r.random() < 0.2),
             arp_spd=float(c([1, 1, 2, 3])), release=float(r.integers(0, 20)),
             sweep=float(c([0, 0, 0, r.uniform(-1, 1)])),
             vib_depth=float(c([0, r.uniform(0, 0.5)])), vib_delay=float(r.integers(0, 30)),
             stereo=r.uniform(0, 0.8), lorate=float(c([0, 0, 0, 2, 3])),
             echo_mix=float(c([0, r.uniform(0.1, 0.5)])), echo_fb=r.uniform(0.2, 0.6),
             echo_time=r.uniform(0.1, 0.5))
    n = int(r.integers(3, 17))
    start, sus = int(r.integers(10, 16)), int(r.integers(0, 13))
    v.update(vol(*np.round(np.linspace(start, sus, n)).astype(int).tolist()))
    chords = [[0], [0, 12], [0, 4, 7], [0, 3, 7], [0, 7], [0, 4, 7, 11], [0, 5, 7], [0, 3, 7, 10]]
    v.update(arp(*chords[int(r.integers(0, len(chords)))]))
    v.update(duty(*r.integers(0, 4, int(c([1, 1, 2, 4]))).tolist()))
    return v


LIB = PresetLibrary(LIBRARY, PARAMS, "pxl8", _random)
