"""Short scripted pieces for tools/record_demo.py.

Notes are (start_beat, semitone_offset_from_C_of_the_current_octave, length_in_beats). The on-screen
keyboard spans offsets 0..31. A Part switches preset (and optionally octave) and then plays its notes.
"""
from dataclasses import dataclass, field

STEP = 0.25     # one 16th note, in beats


@dataclass
class Part:
    beats: float
    notes: list
    preset: object = None        # name (OHMWERK) or (category, name); None = keep current
    octave: int = None
    bpm: float = None            # sets the synth's own BPM knob where it has one


@dataclass
class Song:
    title: str
    synth: int                   # index in the app's panel list
    bpm: float
    parts: list = field(default_factory=list)
    octave: int = 3
    tail: float = 2.0            # seconds of ring-out after the last part


def chord(start, offsets, length, roll=0.04):
    return [(start + i * roll, o, length) for i, o in enumerate(offsets)]


# ----------------------------------------------------------------------------- OHMWERK: funk
# E minor pentatonic bass groove (16ths), brass stabs on the off-beats.
_A = [(0, 4, 1), (2, 16, 1), (3, 4, 1), (6, 7, 1), (8, 4, 1), (10, 16, 1), (11, 14, 1), (12, 11, 1), (14, 9, 1)]
_B = [(0, 4, 1), (2, 16, 1), (3, 4, 1), (6, 7, 2), (8, 9, 1), (10, 9, 1), (11, 11, 1), (12, 14, 2), (15, 11, 1)]


def _bass(p, bar_start):
    return [(bar_start + s * STEP, o, l * STEP * 0.8) for s, o, l in p]


def _stabs(bar_start, chord_offs):
    out = []
    for s in (4, 7, 10, 13):
        out += [(bar_start + s * STEP + i * 0.01, o, 0.2) for i, o in enumerate(chord_offs)]
    return out


def funk():
    groove = []
    for i in range(4):                                   # 4 bars, bass solo
        groove += _bass(_A if i % 2 == 0 else _B, i * 4)
    full = []
    for i in range(6):                                   # 6 bars, brass stabs + bass
        full += _bass(_A if i % 2 == 0 else _B, i * 4)
        full += _stabs(i * 4, [16, 19, 23] if i % 2 == 0 else [14, 18, 21])
    full += [(23.0, 4, 1.0), (23.0, 16, 1.0), (23.0, 19, 1.0)]    # closing hit
    return Song("OHMWERK funk", synth=0, bpm=104,
                parts=[Part(16, groove, preset="Fat Bass"),
                       Part(24, full, preset="Brass")], tail=2.5)


# ----------------------------------------------------------------------------- NEONCORE: cyber
def cyber():
    chords = [[9, 12, 16], [5, 9, 12], [12, 16, 19], [7, 11, 14]]     # Am F C G, held for the arp
    arp = []
    for i, c in enumerate(chords):
        arp += [(i * 4, o, 3.95) for o in c]
    bass = []
    line = [[9, 9, 12, 9, 9, 16, 14, 12], [5, 5, 9, 5, 7, 7, 11, 14]]
    for b, notes in enumerate(line):
        bass += [(b * 4 + k * 0.5, o, 0.45) for k, o in enumerate(notes)]
    lead = [(0, 28, 1), (1, 26, .5), (1.5, 24, .5), (2, 21, 1), (3, 24, 1),
            (4, 29, 1.5), (5.5, 28, .5), (6, 24, 1), (7, 21, 1),
            (8, 28, .5), (8.5, 31, .5), (9, 28, 1), (10, 24, 1), (11, 28, 1),
            (12, 26, 1.5), (13.5, 23, .5), (14, 26, 1), (15, 31, 1),
            (16, 28, 3)]
    return Song("NEONCORE cyber", synth=1, bpm=110,
                parts=[Part(16, arp, preset=("ARP", "Night Drive"), bpm=110),
                       Part(8, bass, preset=("BASS", "Reese Abyss"), octave=2),
                       Part(20, lead, preset=("LEAD", "Neon Katana"), octave=3)], tail=2.5)


# ----------------------------------------------------------------------------- PXL-8: 8-bit adventure
def chip():
    root_fifth = {"C": (0, 7), "G": (7, 14), "Am": (9, 4), "F": (5, 0)}
    mel = {"C": [(24, 1), (19, 1), (16, 1), (19, 1), (24, 2), (23, 1), (21, 1)],
           "G": [(19, 1), (23, 1), (26, 1), (23, 1), (19, 2), (21, 1), (23, 1)],
           "Am": [(21, 1), (24, 1), (21, 1), (16, 1), (21, 2), (19, 1), (16, 1)],
           "F": [(17, 1), (21, 1), (24, 1), (21, 1), (17, 2), (19, 1), (21, 1)]}
    prog = ["C", "G", "Am", "F"] * 2 + ["C", "G", "F", "C"]
    notes, eighth = [], 0.5
    for bar, ch in enumerate(prog):
        t0 = bar * 4.0
        r, f = root_fifth[ch]
        notes += [(t0 + k * eighth, r if k % 2 == 0 else f, eighth * 0.55) for k in range(8)]
        if bar == len(prog) - 1:
            notes += [(t0, 24, 1.5), (t0 + 1.5, 19, 0.5), (t0 + 2, 24, 2.0), (t0 + 2, 16, 2.0)]
        else:
            t = t0
            for n, length in mel[ch]:
                notes.append((t, n, length * eighth * 0.9))
                t += length * eighth
    return Song("PXL-8 adventure", synth=2, bpm=150,
                parts=[Part(48, notes, preset=("LEAD", "Overworld 12.5"))], tail=1.5)


# ----------------------------------------------------------------------------- DUSTWAVE: lounge
def lounge():
    dm9, g13, cmaj9 = [2, 9, 12, 16, 17], [7, 11, 16, 17], [0, 7, 11, 14, 16]
    am7, d7 = [9, 16, 19, 24], [2, 9, 12, 18]
    comp = [(0, dm9), (4, g13), (8, cmaj9), (12, am7), (14, d7), (16, dm9), (20, g13), (24, cmaj9)]
    notes = []
    for start, ch in comp:
        if start == 24:
            notes += chord(start, ch, 4.0, roll=0.06)
        elif start in (12, 14):
            notes += chord(start, ch, 1.9, roll=0.06)
        else:
            notes += chord(start, ch, 1.4, roll=0.06) + chord(start + 2.5, ch, 1.4, roll=0.06)
    melody = [(0, 28, 1.5), (1.5, 26, .5), (2, 24, 1), (3, 21, 1),
              (4, 29, 1.5), (5.5, 28, .5), (6, 26, 1), (7, 23, 1),
              (8, 24, 2), (10, 28, 1), (11, 26, 1),
              (12, 28, 1), (13, 31, 1), (14, 30, 1), (15, 26, 1),
              (16, 29, 1), (17, 28, 1), (18, 26, 2),
              (20, 26, 1.5), (21.5, 23, .5), (22, 26, 1), (23, 29, 1),
              (24, 28, 1), (25, 26, 1), (26, 24, 1.5), (27.5, 23, .5),
              (28, 24, 4)]
    return Song("DUSTWAVE lounge", synth=3, bpm=84,
                parts=[Part(32, notes + melody, preset=("KEYS", "Late Night Rhodes"))], tail=3.0)


SONGS = [funk, cyber, chip, lounge]
