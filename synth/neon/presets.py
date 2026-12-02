"""NX-9 NEONCORE factory library: 10 categories x 10 presets, plus user presets,
a constrained randomizer and a mutator.

Option indices used below:
  wave (continuous): 0 SIN, 1 TRI, 2 SAW, 3 SQR (in-between values morph)
  f_type: 0 LP24, 1 LP12, 2 BP, 3 HP, 4 NOTCH
  lfo_wave: 0 SINE, 1 TRI, 2 SAW, 3 SQR, 4 S&H
  lfo_sync: 0 FREE, 1 1/1, 2 1/2, 3 1/4, 4 1/8, 5 1/16, 6 1/4T, 7 1/8T, 8 1/16T
  arp_mode: 0 UP, 1 DOWN, 2 UP-DN, 3 RAND, 4 ORDER, 5 CHORD
  arp_rate: 0 1/4, 1 1/8, 2 1/8T, 3 1/16, 4 1/16T, 5 1/32
  dly_div:  0 1/16, 1 1/8T, 2 1/8, 3 1/8D, 4 1/4, 5 1/4D, 6 1/2
"""
import json
import re
from pathlib import Path

import numpy as np

from .params import PARAMS, PARAM_MAP, default_values, N_STEPS

USER_DIR = Path(__file__).resolve().parent.parent.parent / "presets" / "nx9"
USER_CAT = "USER"


def pat(s):
    """Step pattern from a string: x=ON  A=ACCENT  o=+OCTAVE  .=OFF (spaces ignored)."""
    s = s.replace(" ", "")
    code = {".": 0, "x": 1, "A": 2, "o": 3}
    d = {f"st{i}": float(code[ch]) for i, ch in enumerate(s)}
    d["arp_len"] = float(len(s))
    return d


def P(*pats, **kw):
    d = {}
    for p in pats:
        d.update(p)
    d.update(kw)
    return d


ARP = dict(arp_on=1)
MONO = dict(voice_mode=1)

LIBRARY = {
    "LEAD": {
        "Neon Katana": P(MONO, a_uni=5, a_det=0.35, b_wave=3, b_oct=1, b_level=0.35, cutoff=2600,
                         res=0.35, f_env=0.3, glide=0.08, lfo_pitch=0.15, lfo_rate=5.5,
                         dly_mix=0.25, rev_mix=0.2, dirt=0.15),
        "Chrome Viper": P(MONO, a_wave=3, b_level=0.6, b_fine=12, f_type=1, cutoff=3500, res=0.5,
                          mod_d=0.2, f_env=0.35, glide=0.05, dirt=0.35, dly_mix=0.2),
        "Synapse Scream": P(MONO, a_uni=7, a_det=0.5, b_oct=1, b_uni=3, b_level=0.5, cutoff=1800,
                            res=0.6, f_env=0.5, lfo_cut=0.5, lfo_sync=4, dirt=0.5, crush=0.1,
                            glide=0.12, rev_mix=0.2),
        "Glass Laser": P(MONO, a_wave=0, b_wave=0, b_oct=1, fm=0.5, cutoff=9000, glide=0.06,
                         dly_div=4, dly_mix=0.3, chorus=0.3, rev_mix=0.25),
        "Sync Runner": P(MONO, b_wave=3, b_semi=7, b_level=0.5, cutoff=4000, res=0.3,
                         pitch_env=12, mod_d=0.08, mod_s=0, dly_mix=0.2, f_env=0.2),
        "Data Ghost": P(a_wave=1.5, lfo_morph=0.6, lfo_rate=0.3, chorus=0.5, rev_mix=0.35,
                        rev_size=0.7, amp_a=0.05, cutoff=5000, f_env=0.0),
        "Overclocked": P(MONO, a_wave=3, a_uni=3, b_wave=3, b_oct=-1, b_level=0.4, crush=0.45,
                         dirt=0.3, cutoff=6000, glide=0.03),
        "Hologram Flute": P(a_wave=0, noise=0.12, b_wave=1, b_oct=1, b_level=0.2, cutoff=3000,
                            f_env=0.1, amp_a=0.08, lfo_pitch=0.2, lfo_rate=5, rev_mix=0.4,
                            chorus=0.2),
        "Blade Wail": P(MONO, a_uni=5, a_det=0.25, b_oct=1, b_uni=3, b_det=0.3, b_level=0.5,
                        res=0.45, cutoff=1400, f_env=0.45, mod_a=0.3, mod_d=1.2, glide=0.15,
                        lfo_pitch=0.25, lfo_rate=6, rev_mix=0.35, dly_mix=0.3),
        "Ion Whistle": P(MONO, a_wave=0, a_level=0.6, ring=0.5, b_wave=0, b_semi=7, cutoff=9000,
                         f_env=0, glide=0.2, lfo_pitch=0.3, lfo_rate=5, dly_mix=0.3),
    },
    "BASS": {
        "Reese Abyss": P(MONO, a_oct=-1, a_uni=5, a_det=0.25, b_oct=-2, b_uni=3, b_det=0.2,
                         b_level=0.6, sub=0.5, cutoff=500, res=0.25, f_env=0.1, lfo_cut=0.6,
                         lfo_rate=0.4, dirt=0.25, rev_mix=0, spread=0.4),
        "Acid Overdrive": P(MONO, a_oct=-1, cutoff=220, res=0.82, f_env=0.6, mod_d=0.18, mod_s=0,
                            glide=0.07, dirt=0.45, dly_mix=0.15, rev_mix=0.05),
        "Wobble Grid": P(MONO, a_oct=-1, a_uni=3, b_wave=3, b_oct=-1, b_level=0.6, sub=0.4,
                         lfo_wave=1, lfo_sync=4, lfo_cut=2.5, cutoff=250, res=0.55, f_env=0,
                         dirt=0.5, rev_mix=0),
        "Sub Pressure": P(MONO, a_wave=0, a_oct=-1, sub=0.6, b_wave=1, b_level=0.15, cutoff=900,
                          f_env=0, dirt=0.2, amp_r=0.15, glide=0.03, rev_mix=0),
        "Rolling Runner": P(ARP, MONO, pat(".xxx.xxx.xxx.xxx"), a_oct=-1, cutoff=400, res=0.4,
                            f_env=0.45, mod_d=0.15, mod_s=0, arp_gate=0.45, pump=0.35, bpm=128,
                            rev_mix=0),
        "FM Growl": P(MONO, a_wave=0, a_oct=-1, b_oct=-1, fm=0.55, cutoff=700, res=0.4,
                      lfo_cut=1.5, lfo_sync=7, dirt=0.4, f_env=0.1, rev_mix=0),
        "Neuro Twist": P(MONO, a_oct=-1, a_uni=3, lfo_wave=4, lfo_sync=5, lfo_cut=2,
                         lfo_morph=0.8, cutoff=600, res=0.6, dirt=0.6, crush=0.15, rev_mix=0),
        "Darkline": P(a_wave=3, a_oct=-1, b_oct=-1, b_fine=-8, b_level=0.6, cutoff=180, res=0.3,
                      f_env=0.55, mod_d=0.25, mod_s=0.05, amp_d=0.5, amp_s=0.4, rev_mix=0.05),
        "Hover Engine": P(MONO, a_oct=-2, b_oct=-1, b_fine=6, b_level=0.5, sub=0.4, cutoff=300,
                          res=0.7, lfo_cut=0.8, lfo_rate=0.15, glide=0.2, rev_mix=0.1, f_env=0),
        "Bitcrush Thump": P(MONO, a_wave=1, a_oct=-1, pitch_env=12, mod_d=0.06, mod_s=0, sub=0.5,
                            crush=0.55, dirt=0.3, cutoff=2000, amp_d=0.35, amp_s=0.3,
                            f_env=0, rev_mix=0),
    },
    "PAD": {
        "Neon Rain": P(a_uni=7, a_det=0.4, b_oct=1, b_uni=5, b_level=0.4, cutoff=1500, res=0.2,
                       amp_a=1.2, amp_s=0.85, amp_r=2.5, chorus=0.4, rev_mix=0.55, rev_size=0.8,
                       dly_div=5, dly_mix=0.2, lfo_cut=0.4, lfo_rate=0.2),
        "Megacity Dawn": P(a_wave=1.6, a_uni=5, b_wave=0, b_oct=1, b_level=0.5, lfo_morph=0.5,
                           lfo_rate=0.1, amp_a=2.5, amp_r=4, f_env=0.3, mod_a=3, mod_d=4,
                           mod_s=0.6, cutoff=900, rev_mix=0.6, rev_size=0.9),
        "Cryo Chamber": P(a_wave=0, a_uni=3, b_wave=1, b_oct=1, b_fine=7, b_level=0.6, noise=0.08,
                          cutoff=2500, amp_a=1.5, amp_r=5, rev_mix=0.7, rev_size=1.0, chorus=0.3),
        "Silicon Choir": P(a_uni=5, f_type=2, cutoff=1100, res=0.55, lfo_cut=0.6, lfo_rate=0.25,
                           b_semi=7, b_level=0.4, amp_a=0.8, amp_r=3, chorus=0.5, rev_mix=0.5),
        "Gated Afterglow": P(a_wave=3, a_uni=5, b_oct=-1, b_level=0.5, cutoff=700, res=0.35,
                             lfo_wave=3, lfo_sync=5, lfo_amp=0.85, amp_a=0.3, amp_r=1.5,
                             rev_mix=0.45, dly_mix=0.2, bpm=124),
        "Orbital Hum": P(a_wave=0, a_oct=-1, b_wave=0, b_fine=4, b_level=0.8, ring=0.2,
                         noise=0.05, cutoff=3000, f_env=0, amp_a=2, amp_r=4, lfo_pitch=0.05,
                         lfo_rate=3, rev_mix=0.6, rev_size=0.85),
        "Smog Layers": P(a_uni=7, a_det=0.6, cutoff=450, res=0.45, dirt=0.2, lfo_wave=1,
                         lfo_cut=0.8, lfo_rate=0.07, amp_a=1, amp_r=3, rev_mix=0.5, chorus=0.3,
                         crush=0.08),
        "Digital Aurora": P(a_wave=0.5, b_wave=0, b_oct=2, b_level=0.3, fm=0.25, lfo_morph=0.4,
                            lfo_rate=0.15, chorus=0.6, rev_mix=0.65, rev_size=0.9, amp_a=2,
                            amp_r=5, dly_mix=0.25, cutoff=6000, f_env=0),
        "Pulse Of The Grid": P(a_uni=7, b_oct=1, b_uni=3, b_level=0.4, cutoff=2000, amp_a=0.4,
                               amp_r=1.5, pump=0.7, bpm=124, rev_mix=0.4, chorus=0.2),
        "Memory Leak": P(a_uni=5, a_det=0.45, crush=0.3, lfo_wave=4, lfo_sync=5, lfo_cut=0.9,
                         cutoff=1300, res=0.5, amp_a=0.7, amp_r=2, rev_mix=0.5, dly_mix=0.3),
    },
    "PLUCK": {
        "Neon Drip": P(a_uni=3, cutoff=400, res=0.45, f_env=0.6, mod_d=0.2, mod_s=0, amp_d=0.5,
                       amp_s=0, amp_r=0.4, dly_mix=0.35, rev_mix=0.3),
        "Glass Shard": P(a_wave=0, b_wave=0, b_oct=1, fm=0.4, amp_d=0.4, amp_s=0, amp_r=0.4,
                         cutoff=8000, f_env=0, rev_mix=0.35, dly_mix=0.25),
        "Circuit Pop": P(a_wave=3, pitch_env=7, mod_d=0.03, mod_s=0, cutoff=1500, res=0.3,
                         f_env=0.4, amp_d=0.18, amp_s=0, amp_r=0.15, dly_div=0, dly_mix=0.3),
        "Kalimba Chip": P(a_wave=1, b_wave=0, b_oct=2, b_level=0.3, ring=0.2, amp_d=0.35, amp_s=0,
                          amp_r=0.3, cutoff=5000, f_env=0, crush=0.2, rev_mix=0.3),
        "Laser Harp": P(a_uni=5, a_det=0.3, cutoff=600, res=0.55, f_env=0.55, mod_d=0.35,
                        mod_s=0, amp_d=1.2, amp_s=0, amp_r=0.8, chorus=0.3, rev_mix=0.45,
                        dly_mix=0.3),
        "Byte Marimba": P(a_wave=0, pitch_env=12, mod_d=0.015, mod_s=0, noise=0.08, amp_d=0.3,
                          amp_s=0, amp_r=0.25, f_type=1, cutoff=3000, f_env=0, rev_mix=0.25),
        "Rain On Chrome": P(a_wave=0, ring=0.6, b_wave=1, b_oct=1, b_semi=7, amp_d=0.25,
                            amp_s=0, amp_r=0.3, rev_mix=0.55, rev_size=0.7, dly_div=2,
                            dly_mix=0.35, chorus=0.2, cutoff=8000, f_env=0),
        "Snap Sync": P(b_wave=3, b_oct=1, b_semi=5, b_level=0.5, cutoff=900, res=0.65, f_env=0.7,
                       mod_d=0.1, mod_s=0, amp_d=0.25, amp_s=0, amp_r=0.2, dirt=0.25),
        "Hydro Pluck": P(a_wave=1.5, f_type=2, cutoff=700, res=0.7, f_env=0.5, mod_d=0.2,
                         mod_s=0, amp_d=0.4, amp_s=0, amp_r=0.35, dly_mix=0.3, rev_mix=0.3),
        "Pixel Rain": P(a_wave=3, crush=0.5, amp_d=0.15, amp_s=0, amp_r=0.15, pitch_env=24,
                        mod_d=0.02, mod_s=0, dly_div=0, dly_fb=0.5, dly_mix=0.4, rev_mix=0.25),
    },
    "ARP": {
        "Night Drive": P(ARP, pat("xxxxxxxxxxxxxxxx"), a_uni=3, b_oct=1, b_level=0.3,
                         cutoff=1200, res=0.4, f_env=0.4, mod_d=0.15, mod_s=0.1, amp_d=0.2,
                         amp_s=0.4, amp_r=0.15, arp_oct=2, arp_gate=0.5, dly_mix=0.3,
                         rev_mix=0.3, bpm=110, pump=0.3),
        "Data Stream": P(ARP, pat("xAx.xxAx.xAxxx.A"), a_wave=3, arp_mode=3, arp_oct=3,
                         arp_gate=0.35, crush=0.25, cutoff=2000, dly_mix=0.25, bpm=128),
        "Synthetic Heart": P(ARP, a_wave=1.7, arp_mode=2, arp_rate=2, arp_oct=2, chorus=0.4,
                             rev_mix=0.5, dly_div=4, dly_mix=0.35, bpm=96, amp_s=0.5),
        "Hacker Mode": P(ARP, MONO, pat("x.xxx.x.xxo.x.xo"), arp_mode=4, arp_gate=0.3,
                         a_oct=-1, cutoff=600, res=0.7, f_env=0.5, mod_d=0.12, mod_s=0,
                         glide=0.03, dirt=0.3, bpm=132, rev_mix=0.1),
        "Chord Stutter": P(ARP, pat("A..x..x.A..x.x.."), arp_mode=5, arp_gate=0.25, a_uni=5,
                           b_oct=1, b_level=0.4, cutoff=2500, f_env=0.3, mod_d=0.15,
                           rev_mix=0.3, dly_mix=0.3, bpm=124, pump=0.4),
        "Mainframe Bells": P(ARP, a_wave=0, b_wave=0, b_oct=2, fm=0.35, arp_rate=4, arp_oct=3,
                             amp_d=0.5, amp_s=0, amp_r=0.5, cutoff=8000, f_env=0,
                             rev_mix=0.5, dly_mix=0.35, bpm=100),
        "Neon Sequencer": P(ARP, MONO, pat("xxoxxxoxxxoxxxox"), a_uni=3, a_det=0.2,
                            cutoff=900, res=0.5, f_env=0.5, mod_d=0.15, mod_s=0,
                            arp_swing=0.2, bpm=118, dly_mix=0.25, rev_mix=0.15),
        "Static Ghost": P(ARP, a_wave=3, arp_mode=3, arp_rate=5, arp_gate=0.2, crush=0.35,
                          noise=0.1, f_type=2, cutoff=1800, res=0.6, lfo_wave=4, lfo_sync=5,
                          lfo_cut=1.2, rev_mix=0.4, bpm=120),
        "Turbo Cascade": P(ARP, arp_mode=1, arp_oct=4, arp_gate=0.45, a_uni=5, a_det=0.3,
                           cutoff=3000, pump=0.5, dly_mix=0.3, rev_mix=0.3, bpm=140),
        "Lazy Swing Circuit": P(ARP, a_wave=1, b_wave=0, b_oct=1, b_level=0.3, arp_mode=2,
                                arp_rate=1, arp_swing=0.5, arp_gate=0.6, chorus=0.3,
                                rev_mix=0.35, dly_mix=0.3, bpm=90, amp_d=0.4, amp_s=0.3),
    },
    "KEYS": {
        "Cyber Rhodes": P(a_wave=0, b_wave=0, b_oct=1, b_level=0.3, fm=0.2, amp_d=1.5,
                          amp_s=0.2, amp_r=0.5, lfo_amp=0.15, lfo_rate=4.5, chorus=0.3,
                          rev_mix=0.3, cutoff=5000, f_env=0.2, mod_d=0.5),
        "Arcade Organ": P(a_wave=1, b_wave=3, b_oct=1, b_level=0.35, amp_s=1, amp_r=0.05,
                          lfo_pitch=0.08, lfo_rate=6, chorus=0.4, crush=0.15, cutoff=6000,
                          f_env=0),
        "Holo Piano": P(a_wave=1, b_oct=1, b_level=0.2, noise=0.03, cutoff=2500, f_env=0.4,
                        mod_d=0.6, mod_s=0.1, amp_d=2.5, amp_s=0, amp_r=0.6, rev_mix=0.35),
        "Velvet Clav": P(a_wave=3, cutoff=2200, res=0.4, f_env=0.45, mod_d=0.2, mod_s=0.1,
                         amp_d=0.6, amp_s=0.3, amp_r=0.1, dirt=0.2, chorus=0.2),
        "Neon Wurly": P(a_wave=1.4, b_wave=0, b_oct=1, b_level=0.2, dirt=0.3, lfo_amp=0.2,
                        lfo_rate=5, amp_d=1.2, amp_s=0.3, rev_mix=0.25, f_env=0.1),
        "Polysynth 84": P(a_uni=3, a_det=0.2, b_wave=3, b_fine=6, b_level=0.5, cutoff=1800,
                          res=0.25, f_env=0.3, mod_d=0.5, mod_s=0.4, amp_a=0.01, amp_d=0.8,
                          amp_s=0.7, amp_r=0.35, chorus=0.45, rev_mix=0.3),
        "Glass EP": P(a_wave=0, b_wave=0, b_oct=2, fm=0.3, amp_d=1.8, amp_s=0.1, amp_r=0.7,
                      rev_mix=0.4, chorus=0.25, cutoff=7000, f_env=0),
        "Dirty Uplink": P(b_oct=-1, b_level=0.4, dirt=0.55, crush=0.2, cutoff=1500, f_env=0.3,
                          amp_s=0.8, rev_mix=0.2),
        "Soft Terminal": P(a_wave=1, b_wave=1, b_oct=1, b_fine=5, b_level=0.4, cutoff=1800,
                           amp_a=0.02, amp_d=1, amp_s=0.5, amp_r=0.5, chorus=0.35,
                           rev_mix=0.4, dly_mix=0.15),
        "Toy Interface": P(a_wave=3, crush=0.35, b_wave=3, b_oct=1, b_level=0.3, amp_d=0.5,
                           amp_s=0.2, pitch_env=2, mod_d=0.03, mod_s=0, rev_mix=0.3),
    },
    "STAB": {
        "Rave Hoover": P(a_uni=7, a_det=0.6, b_oct=-1, b_uni=5, b_level=0.6, pitch_env=-3,
                         mod_a=0.001, mod_d=0.25, mod_s=0, cutoff=3000, res=0.2, f_env=0,
                         chorus=0.5, rev_mix=0.35, lfo_pitch=0.1, lfo_rate=5),
        "Corporate Brass": P(a_uni=3, b_fine=8, b_level=0.7, cutoff=700, f_env=0.45, mod_a=0.06,
                             mod_d=0.5, mod_s=0.5, amp_a=0.03, amp_s=0.85, rev_mix=0.3),
        "Chord Memory": P(a_uni=5, b_wave=3, b_oct=1, b_level=0.4, cutoff=1200, res=0.5,
                          f_env=0.5, mod_d=0.2, mod_s=0.1, amp_d=0.4, amp_s=0.2,
                          dly_mix=0.3, rev_mix=0.35),
        "Hit Squad": P(a_wave=3, a_uni=3, dirt=0.5, cutoff=2500, f_env=0.4, mod_d=0.12, mod_s=0,
                       amp_d=0.25, amp_s=0, amp_r=0.2, rev_mix=0.4, pump=0.3),
        "Orchestra Hit 2099": P(a_uni=7, b_oct=1, b_uni=5, b_level=0.6, noise=0.2, pitch_env=2,
                                mod_d=0.2, amp_d=0.35, amp_s=0, amp_r=0.3, rev_mix=0.55,
                                rev_size=0.7, cutoff=4000, f_env=0.3),
        "Detroit Stab": P(b_semi=7, b_level=0.7, f_type=1, cutoff=900, res=0.55, f_env=0.4,
                          mod_d=0.15, mod_s=0, amp_d=0.3, amp_s=0, amp_r=0.2, dly_fb=0.5,
                          dly_mix=0.4, rev_mix=0.3, bpm=125),
        "Glitch Punch": P(a_wave=3, crush=0.55, pitch_env=12, mod_d=0.05, mod_s=0, amp_d=0.2,
                          amp_s=0, dirt=0.3, dly_div=0, dly_mix=0.25),
        "Synthwave Horns": P(a_uni=5, a_det=0.25, b_oct=1, b_level=0.3, cutoff=1600, res=0.2,
                             f_env=0.35, mod_a=0.1, mod_d=0.6, mod_s=0.6, amp_a=0.05,
                             amp_s=0.9, amp_r=0.4, lfo_pitch=0.1, lfo_rate=5, chorus=0.4,
                             rev_mix=0.4),
        "Pressure Wave": P(a_uni=7, sub=0.4, cutoff=300, res=0.3, f_env=0.7, mod_a=0.3,
                           mod_d=0.4, mod_s=0.2, amp_a=0.2, amp_d=0.5, amp_s=0.6, pump=0.6,
                           rev_mix=0.3),
        "Mono Riot": P(MONO, a_wave=3, b_oct=-1, b_level=0.6, glide=0.05, dirt=0.6,
                       cutoff=1800, res=0.45, f_env=0.35, mod_d=0.2, amp_s=0.7),
    },
    "BELL": {
        "Temple Of Data": P(a_wave=0, b_wave=0, b_oct=1, b_semi=7, fm=0.45, amp_d=3, amp_s=0,
                            amp_r=2, rev_mix=0.6, rev_size=0.85, dly_mix=0.25, cutoff=9000,
                            f_env=0),
        "Chrome Chimes": P(a_wave=0, a_level=0.5, ring=0.6, b_wave=0, b_oct=1, b_semi=5,
                           amp_d=2, amp_s=0, amp_r=2, rev_mix=0.55, cutoff=9000, f_env=0),
        "Neural Bell": P(a_wave=1, b_wave=0, b_oct=2, b_semi=2, fm=0.35, amp_d=2.5, amp_s=0,
                         amp_r=1.5, chorus=0.3, rev_mix=0.5, cutoff=8000, f_env=0),
        "Sat Uplink": P(a_wave=0, b_wave=3, b_oct=1, fm=0.25, crush=0.2, amp_d=1.2, amp_s=0,
                        amp_r=1, dly_fb=0.55, dly_mix=0.4, rev_mix=0.4, cutoff=7000, f_env=0),
        "Ice Cathedral": P(a_wave=0, a_uni=3, a_det=0.15, b_wave=0, b_oct=2, b_level=0.4,
                           fm=0.2, amp_a=0.01, amp_d=4, amp_s=0.1, amp_r=4, rev_mix=0.75,
                           rev_size=1.0, cutoff=9000, f_env=0),
        "Tubular Hack": P(a_wave=0, b_wave=0, b_oct=1, b_semi=3, b_fine=30, fm=0.5, amp_d=3,
                          amp_s=0, amp_r=3, rev_mix=0.5, cutoff=9000, f_env=0),
        "Glass Pager": P(a_wave=0, pitch_env=12, mod_d=0.01, mod_s=0, ring=0.3, b_wave=0,
                         b_oct=2, amp_d=0.5, amp_s=0, amp_r=0.5, dly_div=2, dly_mix=0.35,
                         rev_mix=0.3, cutoff=9000, f_env=0),
        "Gamelan Grid": P(a_wave=1, ring=0.5, b_wave=1, b_oct=1, b_semi=6, amp_d=1.5, amp_s=0,
                          amp_r=1.2, rev_mix=0.45, chorus=0.2, cutoff=8000, f_env=0),
        "Starlight Index": P(a_wave=0, b_wave=0, b_oct=3, fm=0.3, amp_d=1, amp_s=0, amp_r=1.5,
                             dly_mix=0.45, rev_mix=0.6, cutoff=9000, f_env=0),
        "Cold Fusion": P(a_wave=0, b_oct=1, fm=0.25, f_type=1, cutoff=3000, f_env=0.3, mod_d=1,
                         amp_d=2, amp_s=0.05, amp_r=2, rev_mix=0.5, chorus=0.3),
    },
    "FX": {
        "Siren Uplink": P(MONO, lfo_wave=1, lfo_pitch=7, lfo_rate=0.5, cutoff=3000, f_env=0,
                          dly_mix=0.3, rev_mix=0.4),
        "Laser Zap": P(a_wave=3, pitch_env=24, mod_d=0.15, mod_s=0, amp_d=0.2, amp_s=0,
                       cutoff=5000, f_env=0, dly_div=0, dly_fb=0.55, dly_mix=0.4),
        "Drone Strike": P(a_level=0, noise=0.9, f_type=2, cutoff=600, res=0.8, f_env=0.8,
                          mod_a=2, mod_d=3, mod_s=0.2, amp_a=1.5, amp_s=1, amp_r=3,
                          rev_mix=0.5, dirt=0.3),
        "Modem Handshake": P(a_wave=3, ring=0.7, b_wave=3, b_oct=1, lfo_wave=4, lfo_rate=12,
                             lfo_pitch=12, crush=0.4, amp_s=1, cutoff=6000, f_env=0),
        "Teleporter": P(a_wave=0, a_uni=7, a_det=1, pitch_env=24, mod_a=1.5, mod_d=2, mod_s=0,
                        noise=0.2, amp_a=0.5, amp_r=3, chorus=0.6, rev_mix=0.7, rev_size=1,
                        dly_mix=0.3, cutoff=8000, f_env=0),
        "Power Down": P(pitch_env=-24, mod_a=1.2, mod_d=0.1, mod_s=1, amp_s=1, amp_r=0.5,
                        dirt=0.3, cutoff=2000, f_env=-0.4),
        "Glitch Storm": P(a_wave=3, noise=0.3, crush=0.7, lfo_wave=4, lfo_rate=18, lfo_cut=3,
                          lfo_pitch=3, cutoff=1500, res=0.5, dly_fb=0.6, dly_mix=0.35,
                          rev_mix=0.3),
        "Alarm Protocol": P(MONO, a_wave=3, lfo_wave=3, lfo_sync=4, lfo_pitch=5, cutoff=4000,
                            f_env=0, dirt=0.3),
        "Rain Machine": P(a_level=0, noise=0.7, f_type=3, cutoff=3000, res=0.2, f_env=0,
                          lfo_wave=4, lfo_rate=15, lfo_amp=0.5, rev_mix=0.6, amp_a=1, amp_r=2),
        "Data Burst": P(ARP, a_wave=0, b_wave=3, b_oct=2, fm=0.5, arp_mode=3, arp_rate=5,
                        arp_oct=4, arp_gate=0.15, crush=0.3, dly_mix=0.3, rev_mix=0.3,
                        bpm=140, cutoff=8000, f_env=0),
    },
    "ATMOS": {
        "Undercity Hum": P(a_oct=-2, a_uni=3, b_oct=-1, b_fine=3, b_level=0.5, cutoff=250,
                           res=0.55, lfo_cut=0.7, lfo_rate=0.05, amp_a=3, amp_r=6,
                           rev_mix=0.6, rev_size=0.9, dirt=0.2, f_env=0),
        "Acid Rain Ambience": P(a_wave=0, a_level=0.6, noise=0.55, f_type=2, cutoff=2200,
                                res=0.6, lfo_wave=4, lfo_rate=3, lfo_cut=1.5, amp_a=2,
                                amp_r=4, rev_mix=0.75, rev_size=1, dly_mix=0.3, f_env=0),
        "Server Farm": P(a_wave=3, a_oct=-1, a_uni=5, a_det=0.1, b_wave=3, b_oct=-1, b_fine=2,
                         b_level=0.5, f_type=1, cutoff=2000, res=0.3, lfo_amp=0.15,
                         lfo_rate=7, crush=0.25, amp_a=2, amp_r=3, rev_mix=0.4, f_env=0),
        "Neon Fog": P(a_wave=1, a_uni=7, a_det=0.5, b_wave=0, b_oct=1, b_level=0.3, chorus=0.7,
                      cutoff=1200, lfo_morph=0.5, lfo_rate=0.08, amp_a=4, amp_r=6,
                      rev_mix=0.8, rev_size=1, f_env=0),
        "Deep Net": P(a_wave=0, a_oct=-1, b_wave=0, b_oct=-1, b_semi=7, fm=0.3, lfo_pitch=0.1,
                      lfo_rate=0.1, amp_a=3, amp_r=6, rev_mix=0.7, dly_div=6, dly_fb=0.6,
                      dly_mix=0.3, cutoff=5000, f_env=0),
        "Orbital Decay": P(a_uni=5, a_det=0.7, f_type=4, cutoff=800, res=0.6, lfo_cut=2,
                           lfo_rate=0.1, amp_a=3, amp_r=5, rev_mix=0.7, chorus=0.4, f_env=0),
        "Haunted Mainframe": P(a_wave=0, ring=0.5, b_wave=1, b_oct=1, b_fine=37, noise=0.1,
                               lfo_pitch=0.3, lfo_rate=0.2, amp_a=2, amp_r=5, rev_mix=0.75,
                               rev_size=1, crush=0.15, cutoff=6000, f_env=0),
        "Rooftop Wind": P(a_level=0, noise=0.9, f_type=2, cutoff=900, res=0.5, lfo_cut=1.5,
                          lfo_rate=0.12, amp_a=2, amp_r=4, rev_mix=0.6, chorus=0.3, f_env=0),
        "Cyberspace Horizon": P(a_uni=7, a_det=0.3, b_oct=1, b_uni=7, b_level=0.5, cutoff=600,
                                res=0.3, lfo_cut=1.2, lfo_rate=0.03, amp_a=5, amp_r=8,
                                rev_mix=0.85, rev_size=1, dly_div=5, dly_mix=0.35, f_env=0),
        "Black Ice": P(a_wave=0, a_oct=-1, sub=0.5, noise=0.05, cutoff=400, dirt=0.5,
                       lfo_cut=0.5, lfo_rate=0.3, amp_a=3, amp_r=6, rev_mix=0.6, f_env=0),
    },
}

CATEGORIES = list(LIBRARY) + [USER_CAT]


def full_preset(overrides):
    v = default_values()
    for k, x in overrides.items():
        if k in PARAM_MAP:
            v[k] = float(x)
    return v


def names_in(cat):
    if cat != USER_CAT:
        return list(LIBRARY[cat])
    if not USER_DIR.exists():
        return []
    return [f.stem for f in sorted(USER_DIR.glob("*.json"))]


def load(cat, name):
    if cat != USER_CAT:
        return full_preset(LIBRARY[cat][name])
    data = json.loads((USER_DIR / f"{name}.json").read_text(encoding="utf-8"))
    return full_preset(data.get("params", data))


def save(name, values):
    USER_DIR.mkdir(parents=True, exist_ok=True)
    name = re.sub(r"[^\w\- ]+", "_", name).strip() or "patch"
    data = {"name": name, "synth": "NX-9", "params": {p.key: values[p.key] for p in PARAMS}}
    (USER_DIR / f"{name}.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    return name


KEEP = {"volume", "bpm"}          # never randomized


def randomize(current, rng=None):
    """A musically constrained random patch (keeps volume and tempo)."""
    r = rng or np.random.default_rng()
    u = r.uniform
    c = r.choice
    v = default_values()
    v.update(
        a_wave=u(0, 3), a_oct=float(c([-1, 0, 0, 0, 1])), a_uni=float(c([1, 1, 3, 5, 7])),
        a_det=u(0.05, 0.6), a_level=u(0.6, 0.9),
        b_wave=u(0, 3), b_oct=float(c([-1, 0, 0, 1, 1, 2])), b_semi=float(c([0, 0, 0, 7, 5, 12, -5])),
        b_fine=u(-15, 15), b_uni=float(c([1, 1, 3, 5])), b_det=u(0, 0.5),
        b_level=float(c([0.0, u(0.2, 0.7)])),
        fm=float(c([0.0, 0.0, u(0, 0.6)])), ring=float(c([0.0, 0.0, 0.0, u(0, 0.6)])),
        sub=float(c([0.0, u(0, 0.5)])), noise=float(c([0.0, 0.0, u(0, 0.25)])),
        spread=u(0.3, 1.0),
        f_type=float(c([0, 0, 0, 1, 1, 2, 3, 4])), cutoff=float(np.exp(u(np.log(250), np.log(8000)))),
        res=u(0, 0.75), f_env=u(-0.2, 0.7), f_key=u(0.2, 0.9), f_drive=u(0, 0.5),
        amp_a=float(c([0.002, 0.005, 0.02, u(0.05, 1.5)])), amp_d=float(np.exp(u(np.log(0.1), np.log(3)))),
        amp_s=float(c([0.0, u(0.3, 1.0)])), amp_r=float(np.exp(u(np.log(0.05), np.log(3)))),
        mod_a=float(c([0.001, 0.005, u(0.01, 1.0)])), mod_d=float(np.exp(u(np.log(0.05), np.log(2)))),
        mod_s=u(0, 0.6), mod_r=u(0.05, 1.5),
        pitch_env=float(c([0.0, 0.0, 0.0, u(-12, 24)])),
        lfo_wave=float(r.integers(0, 5)), lfo_sync=float(r.integers(0, 9)), lfo_rate=u(0.1, 8),
        lfo_cut=float(c([0.0, u(-2, 2)])), lfo_pitch=float(c([0.0, 0.0, u(0, 0.3)])),
        lfo_morph=float(c([0.0, u(0, 0.7)])), lfo_amp=float(c([0.0, 0.0, u(0, 0.6)])),
        arp_on=float(r.random() < 0.3), arp_mode=float(r.integers(0, 6)),
        arp_rate=float(c([1, 2, 3, 3, 3, 4, 5])), arp_oct=float(r.integers(1, 4)),
        arp_gate=u(0.2, 0.9), arp_swing=float(c([0.0, 0.0, u(0, 0.5)])),
        arp_len=float(c([8, 12, 16, 16, 16])),
        dirt=float(c([0.0, 0.0, u(0, 0.5)])), crush=float(c([0.0, 0.0, 0.0, u(0, 0.5)])),
        chorus=float(c([0.0, u(0, 0.6)])), dly_div=float(r.integers(0, 7)), dly_fb=u(0.1, 0.6),
        dly_mix=float(c([0.0, u(0, 0.4)])), rev_size=u(0.2, 1), rev_mix=u(0, 0.5),
        pump=float(c([0.0, 0.0, 0.0, u(0, 0.6)])), glide=float(c([0.0, 0.0, u(0, 0.15)])),
        voice_mode=float(r.random() < 0.25),
    )
    for i in range(N_STEPS):
        v[f"st{i}"] = float(c([0, 1, 1, 1, 1, 2, 3]))
    for k in KEEP:
        v[k] = current[k]
    return v


def mutate(current, amount=0.07, rng=None):
    """Nudge every continuous parameter a little; occasionally flip a switch."""
    r = rng or np.random.default_rng()
    v = dict(current)
    for p in PARAMS:
        if p.key in KEEP or p.key.startswith("st") or p.key in ("arp_on", "voice_mode"):
            continue
        if p.discrete:
            if r.random() < 0.06:
                v[p.key] = p.from_norm(r.random())
        else:
            n = p.to_norm(v[p.key]) + r.normal(0, amount)
            v[p.key] = p.from_norm(n)
    return v
