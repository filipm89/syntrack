"""DUSTWAVE C-60 parameters."""
from ..params import Param

SOURCES = ["E.PIANO", "MUSICBOX", "ORGAN", "STRINGS", "SQUARE"]
CHORDS = ["OFF", "MAJ7", "MIN7", "DOM7", "MAJ9", "MIN9", "SUS2", "ADD9", "MIN11", "POWER"]
CHORD_NOTES = [[0], [0, 4, 7, 11], [0, 3, 7, 10], [0, 4, 7, 10], [0, 4, 7, 11, 14],
               [0, 3, 7, 10, 14], [0, 2, 7], [0, 4, 7, 14], [0, 3, 7, 10, 14, 17], [0, 7, 12]]


def _p(*a, **k):
    return Param(*a, **k)


PARAMS = [
    # source
    _p("source", "SOURCE", options=SOURCES, default=0),
    _p("oct", "OCT", -2, 2, 0, integer=True, fmt="{:+.0f}"),
    _p("bright", "BRIGHT", 0, 1, 0.5),
    _p("detune", "DETUNE", 0, 1, 0.3),
    _p("tone", "TONE", 300, 16000, 6000, curve="log", unit="Hz"),
    # envelope
    _p("amp_a", "ATTACK", 0.001, 5, 0.003, curve="log", unit="s"),
    _p("amp_d", "DECAY", 0.05, 10, 1.6, curve="log", unit="s"),
    _p("amp_s", "SUSTAIN", 0, 1, 0.25),
    _p("amp_r", "RELEASE", 0.01, 8, 0.6, curve="log", unit="s"),
    # chord memory
    _p("chord", "CHORD", options=CHORDS, default=0),
    _p("strum", "STRUM", 0, 0.15, 0.0, curve="sq", unit="s"),
    _p("human", "HUMANIZE", 0, 1, 0.3),
    # tape machine
    _p("wow", "WOW", 0, 1, 0.3),
    _p("flutter", "FLUTTER", 0, 1, 0.25),
    _p("drive", "SATURATE", 0, 1, 0.3),
    _p("age", "AGE", 0, 1, 0.3),
    _p("hiss", "HISS", 0, 1, 0.2),
    _p("crackle", "CRACKLE", 0, 1, 0.2),
    _p("dropout", "DROPOUTS", 0, 1, 0.0),
    _p("sampler", "SAMPLER", 0, 1, 0.0),
    # room + output
    _p("room", "ROOM", 0, 1, 0.25),
    _p("room_size", "SIZE", 0, 1, 0.45),
    _p("volume", "VOLUME", 0, 1, 0.7),
]
PARAM_MAP = {p.key: p for p in PARAMS}
