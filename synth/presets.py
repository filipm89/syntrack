"""Factory presets + saving/loading user presets as JSON files."""
import json
import re
from pathlib import Path

from .params import PARAMS, PARAM_MAP, default_values

USER_DIR = Path(__file__).resolve().parent.parent / "presets"

# Values are given as real parameter values; anything omitted uses the default.
FACTORY = {
    "Init Saw": {},
    "Fat Bass": dict(osc1_wave=2, osc1_oct=1, osc2_wave=3, osc2_oct=0, osc2_fine=-6,
                     osc2_level=0.7, cutoff=260, res=0.35, drive=0.5, env_amt=0.45,
                     fenv_a=0.001, fenv_d=0.28, fenv_s=0.1, fenv_r=0.15,
                     aenv_a=0.001, aenv_d=0.4, aenv_s=0.85, aenv_r=0.08,
                     keytrack=0.3, voice_mode=1, glide=0.04),
    "Acid Squelch": dict(osc1_wave=2, osc1_oct=1, osc2_level=0.0, cutoff=180, res=0.82,
                         drive=0.6, env_amt=0.6, fenv_a=0.001, fenv_d=0.18, fenv_s=0.0,
                         fenv_r=0.1, aenv_a=0.001, aenv_d=0.3, aenv_s=0.7, aenv_r=0.05,
                         voice_mode=1, glide=0.07, delay_mix=0.2, delay_time=0.375,
                         delay_fb=0.4),
    "Lead Sync-ish": dict(osc1_wave=4, osc2_wave=2, osc2_oct=3, osc2_fine=9, pw=0.18,
                          cutoff=2400, res=0.4, env_amt=0.3, drive=0.35,
                          lfo_rate=5.5, lfo_wave=0, lfo_pitch=0.12,
                          aenv_a=0.01, aenv_s=0.9, aenv_r=0.2, voice_mode=1, glide=0.12,
                          delay_mix=0.25, delay_time=0.3, delay_fb=0.35),
    "Warm Pad": dict(osc1_wave=2, osc2_wave=2, osc2_fine=14, osc2_level=0.8,
                     cutoff=900, res=0.2, env_amt=0.25, keytrack=0.4,
                     fenv_a=1.5, fenv_d=2.0, fenv_s=0.5, fenv_r=2.5,
                     aenv_a=1.2, aenv_d=1.5, aenv_s=0.85, aenv_r=2.8,
                     lfo_rate=0.3, lfo_filter=0.4, lfo_wave=1,
                     delay_mix=0.3, delay_time=0.45, delay_fb=0.5),
    "Brass": dict(osc1_wave=2, osc2_wave=2, osc2_fine=5, cutoff=600, res=0.15,
                  env_amt=0.5, fenv_a=0.08, fenv_d=0.6, fenv_s=0.55, fenv_r=0.3,
                  aenv_a=0.05, aenv_d=0.5, aenv_s=0.85, aenv_r=0.25, drive=0.3),
    "Pluck": dict(osc1_wave=3, osc2_wave=2, osc2_oct=3, osc2_level=0.35,
                  cutoff=350, res=0.45, env_amt=0.65, keytrack=0.7,
                  fenv_a=0.001, fenv_d=0.22, fenv_s=0.0, fenv_r=0.2,
                  aenv_a=0.001, aenv_d=0.6, aenv_s=0.0, aenv_r=0.4,
                  delay_mix=0.35, delay_time=0.33, delay_fb=0.45),
    "Organ": dict(osc1_wave=0, osc1_oct=2, osc2_wave=0, osc2_oct=3, osc2_fine=0,
                  osc2_level=0.6, noise_level=0.0, cutoff=8000, res=0.0, env_amt=0.0,
                  aenv_a=0.005, aenv_d=0.1, aenv_s=1.0, aenv_r=0.06,
                  lfo_rate=6.5, lfo_amp=0.15, lfo_wave=0),
    "Wobble Bass": dict(osc1_wave=2, osc1_oct=1, osc2_wave=3, osc2_oct=1, osc2_fine=-10,
                        cutoff=220, res=0.6, drive=0.7, env_amt=0.1,
                        lfo_rate=3.0, lfo_wave=1, lfo_filter=2.8,
                        aenv_a=0.002, aenv_s=1.0, aenv_r=0.1, voice_mode=1, glide=0.05),
    "Sci-Fi Noise": dict(osc1_level=0.0, osc2_level=0.0, noise_level=0.9,
                         filter_mode=2, cutoff=1200, res=0.85, keytrack=1.0,
                         lfo_rate=0.4, lfo_wave=4, lfo_filter=2.0,
                         aenv_a=0.3, aenv_r=1.5, delay_mix=0.45, delay_fb=0.6),
}


def full_preset(overrides):
    values = default_values()
    for k, v in overrides.items():
        if k in PARAM_MAP:
            values[k] = float(v)
    return values


def _safe_name(name):
    return re.sub(r"[^\w\- ]+", "_", name).strip() or "preset"


def list_presets():
    """Returns [(name, is_user)] — factory first, then user presets."""
    names = [(n, False) for n in FACTORY]
    if USER_DIR.exists():
        for f in sorted(USER_DIR.glob("*.json")):
            names.append((f.stem, True))
    return names


def load_preset(name, is_user):
    if not is_user:
        return full_preset(FACTORY[name])
    data = json.loads((USER_DIR / f"{name}.json").read_text(encoding="utf-8"))
    return full_preset(data.get("params", data))


def save_preset(name, values):
    USER_DIR.mkdir(exist_ok=True)
    name = _safe_name(name)
    data = {"name": name, "params": {p.key: values[p.key] for p in PARAMS}}
    (USER_DIR / f"{name}.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
    return name
