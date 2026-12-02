"""Computer keyboard -> semitone offsets, by *physical* key position.

Lower row:  Z S X D C V G B H N J M , L . ; /        -> base octave C .. E
Upper row:  Q 2 W 3 E R 5 T 6 Y 7 U I 9 O 0 P [ = ]  -> one octave up, C .. G
Windows: keys are matched by scan code, so it works on QWERTZ/AZERTY/Cyrillic layouts too.
"""
import ctypes
import sys

IS_WIN = sys.platform == "win32"

LOWER = [(0x2C, "Z"), (0x1F, "S"), (0x2D, "X"), (0x20, "D"), (0x2E, "C"), (0x2F, "V"),
         (0x22, "G"), (0x30, "B"), (0x23, "H"), (0x31, "N"), (0x24, "J"), (0x32, "M"),
         (0x33, ","), (0x26, "L"), (0x34, "."), (0x27, ";"), (0x35, "/")]
UPPER = [(0x10, "Q"), (0x03, "2"), (0x11, "W"), (0x04, "3"), (0x12, "E"), (0x13, "R"),
         (0x06, "5"), (0x14, "T"), (0x07, "6"), (0x15, "Y"), (0x08, "7"), (0x16, "U"),
         (0x17, "I"), (0x0A, "9"), (0x18, "O"), (0x0B, "0"), (0x19, "P"), (0x1A, "["),
         (0x0D, "="), (0x1B, "]")]

SCAN_TO_OFFSET = {sc: i for i, (sc, _) in enumerate(LOWER)}
SCAN_TO_OFFSET.update({sc: i + 12 for i, (sc, _) in enumerate(UPPER)})

_KEYSYM_NAMES = {",": "comma", ".": "period", ";": "semicolon", "/": "slash",
                 "[": "bracketleft", "]": "bracketright", "=": "equal"}
KEYSYM_TO_OFFSET = {_KEYSYM_NAMES.get(c, c.lower()): i for i, (_, c) in enumerate(LOWER)}
KEYSYM_TO_OFFSET.update({_KEYSYM_NAMES.get(c, c.lower()): i + 12 for i, (_, c) in enumerate(UPPER)})

KEY_LABELS = {i + 12: c for i, (_, c) in enumerate(UPPER)}
KEY_LABELS.update({i: c for i, (_, c) in enumerate(LOWER) if i < 12})
N_KEYS = 32   # on-screen keyboard: C .. G, two and a half octaves


def key_id_and_offset(event):
    """Return (stable key id, semitone offset) for a Tk key event, or (None, None)."""
    if IS_WIN:
        try:
            sc = ctypes.windll.user32.MapVirtualKeyW(event.keycode, 0)
        except Exception:
            sc = None
        if sc in SCAN_TO_OFFSET:
            return ("sc", sc), SCAN_TO_OFFSET[sc]
        return None, None
    ks = event.keysym.lower()
    if ks in KEYSYM_TO_OFFSET:
        return ("ks", ks), KEYSYM_TO_OFFSET[ks]
    return None, None
