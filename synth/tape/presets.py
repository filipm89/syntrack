"""DUSTWAVE C-60 factory presets.

source: 0 E.PIANO 1 MUSICBOX 2 ORGAN 3 STRINGS 4 SQUARE
chord:  0 OFF 1 MAJ7 2 MIN7 3 DOM7 4 MAJ9 5 MIN9 6 SUS2 7 ADD9 8 MIN11 9 POWER
"""
import numpy as np

from ..preset_lib import PresetLibrary
from .params import PARAMS

EP, MB, ORG, STR, SQ = range(5)
PAD = dict(amp_a=0.8, amp_d=3.0, amp_s=0.85, amp_r=2.5)

LIBRARY = {
    "KEYS": {
        "Late Night Rhodes": dict(source=EP, bright=0.5, tone=5000, wow=0.25, flutter=0.2,
                                  hiss=0.15, crackle=0.15, room=0.25),
        "Study Session": dict(source=EP, bright=0.35, tone=3500, age=0.4, wow=0.3, crackle=0.3,
                              hiss=0.25, drive=0.35),
        "Sunday Morning": dict(source=EP, bright=0.7, tone=8000, age=0.15, wow=0.15, room=0.35,
                               amp_d=2.5),
        "Cassette Wurli": dict(source=EP, bright=0.9, drive=0.55, tone=4500, age=0.35),
        "Rainy Window": dict(source=EP, bright=0.4, tone=3000, wow=0.45, crackle=0.5, hiss=0.3,
                             room=0.4, dropout=0.1),
        "Polaroid Piano": dict(source=EP, bright=0.6, sampler=0.35, age=0.3, crackle=0.2),
    },
    "CHORDS": {
        "Jazz Hop Min9": dict(source=EP, chord=5, strum=0.03, human=0.5, tone=4000, wow=0.3,
                              crackle=0.3, hiss=0.2),
        "Lofi Maj7 Stabs": dict(source=EP, chord=1, amp_d=0.6, amp_s=0, strum=0.015,
                                sampler=0.3, age=0.4),
        "Bedroom Dom7": dict(source=SQ, chord=3, tone=2000, wow=0.4, amp_a=0.01, amp_s=0.6),
        "Sus2 Daydream": dict(PAD, source=STR, chord=6, amp_a=0.5, amp_r=2, tone=3000,
                              wow=0.35, room=0.5),
        "Min11 Elevator": dict(source=ORG, chord=8, bright=0.3, tone=3500, wow=0.25,
                               amp_s=0.9, amp_r=0.3),
        "Power Tape": dict(source=SQ, chord=9, drive=0.6, age=0.5, tone=3000, amp_s=0.8),
    },
    "PADS": {
        "VHS Strings": dict(PAD, source=STR, detune=0.6, tone=2500, wow=0.5, flutter=0.3,
                            age=0.45, hiss=0.3),
        "Faded Choir": dict(PAD, source=STR, detune=0.3, tone=1500, age=0.6, room=0.6,
                            amp_a=1.5),
        "Mall 1994": dict(PAD, source=STR, chord=4, amp_a=0.6, wow=0.4, room=0.55, tone=4000),
        "Warm Blanket": dict(PAD, source=SQ, amp_a=0.9, amp_r=3, tone=900, wow=0.3, hiss=0.25,
                             room=0.4),
        "Memory Haze": dict(PAD, source=STR, detune=0.8, wow=0.8, flutter=0.4, age=0.55,
                            dropout=0.25, room=0.5),
        "Sunset Drive": dict(PAD, source=STR, chord=7, detune=0.5, amp_a=0.4, tone=5000,
                             wow=0.3, room=0.4),
    },
    "MUSICBOX": {
        "Grandma's Music Box": dict(source=MB, bright=0.6, amp_d=3, amp_s=0, wow=0.4, age=0.4,
                                    crackle=0.3, room=0.35),
        "Broken Lullaby": dict(source=MB, amp_s=0, wow=0.9, flutter=0.5, dropout=0.3, age=0.5),
        "Toy Celesta": dict(source=MB, bright=0.9, tone=9000, room=0.4, wow=0.15, amp_s=0),
        "Dusty Bells": dict(source=MB, bright=0.4, sampler=0.3, crackle=0.5, hiss=0.3,
                            amp_s=0),
        "Snow Globe": dict(source=MB, chord=7, strum=0.06, room=0.6, room_size=0.8, wow=0.3,
                           amp_s=0),
        "Kalimba Tape": dict(source=MB, bright=0.2, amp_d=1, amp_s=0, tone=5000, wow=0.3,
                             age=0.3),
    },
    "ORGAN": {
        "Church Basement": dict(source=ORG, bright=0.5, room=0.55, room_size=0.8, wow=0.2,
                                hiss=0.2, amp_s=1, amp_r=0.4),
        "Garage Combo": dict(source=ORG, bright=0.9, drive=0.6, tone=5000, age=0.3, amp_s=1,
                             amp_r=0.1),
        "Lounge Organ": dict(source=ORG, bright=0.3, tone=3000, wow=0.35, crackle=0.25,
                             amp_s=1, amp_r=0.2),
        "Haunted Carousel": dict(source=ORG, wow=0.9, flutter=0.6, age=0.5, room=0.4,
                                 bright=0.7, amp_s=1),
        "Gospel Tape": dict(source=ORG, chord=3, bright=0.6, drive=0.4, wow=0.25, room=0.35,
                            amp_s=1, amp_r=0.3),
        "Thrift Store Keyboard": dict(source=ORG, sampler=0.5, bright=0.4, age=0.5, tone=3500,
                                      amp_s=1),
    },
    "WORN OUT": {
        "Left In The Sun": dict(source=EP, wow=1.0, flutter=0.7, age=0.8, hiss=0.5, crackle=0.4,
                                dropout=0.4),
        "Answering Machine": dict(source=EP, tone=2000, age=1.0, sampler=0.4, hiss=0.6,
                                  dropout=0.3),
        "Basement Find": dict(PAD, source=STR, chord=2, age=0.7, crackle=0.8, hiss=0.5,
                              wow=0.6),
        "Chewed Tape": dict(source=SQ, wow=1.0, flutter=1.0, dropout=0.6, drive=0.5,
                            amp_s=0.7),
        "Radio Ghost": dict(source=ORG, age=0.9, tone=2500, hiss=0.7, crackle=0.4, room=0.5,
                            amp_s=1),
        "Last Copy": dict(source=MB, wow=0.8, age=0.9, dropout=0.5, sampler=0.4, crackle=0.6,
                          amp_s=0),
    },
}


def _random(v):
    r = np.random.default_rng()
    u = r.uniform
    src = int(r.integers(0, 5))
    v.update(source=float(src), oct=float(r.choice([-1, 0, 0, 0, 1])), bright=u(0.2, 0.9),
             detune=u(0.1, 0.8), tone=float(np.exp(u(np.log(1200), np.log(9000)))),
             chord=float(r.choice([0, 0, 1, 2, 4, 5, 6, 7, 8])), strum=u(0, 0.05),
             human=u(0.1, 0.6), wow=u(0, 0.8), flutter=u(0, 0.5), drive=u(0, 0.6),
             age=u(0, 0.8), hiss=u(0, 0.5), crackle=u(0, 0.6),
             dropout=float(r.choice([0, 0, u(0, 0.5)])), sampler=float(r.choice([0, 0, u(0, 0.5)])),
             room=u(0.1, 0.6), room_size=u(0.3, 0.9))
    if src == 3 or r.random() < 0.2:
        v.update(amp_a=u(0.2, 1.5), amp_s=u(0.6, 1), amp_r=u(1, 3.5))
    elif src == 2:
        v.update(amp_s=1.0, amp_r=u(0.05, 0.6))
    else:
        v.update(amp_d=u(0.6, 3.5), amp_s=float(r.choice([0, u(0, 0.4)])), amp_r=u(0.2, 1.2))
    return v


LIB = PresetLibrary(LIBRARY, PARAMS, "dustwave", _random)
