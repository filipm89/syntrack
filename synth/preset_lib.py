"""Shared preset storage: factory library (category -> name -> overrides) + user JSON files."""
import json
import re
from pathlib import Path

USER_CAT = "USER"
ROOT = Path(__file__).resolve().parent.parent / "presets"


class PresetLibrary:
    USER_CAT = USER_CAT

    def __init__(self, library, params, synth_id, randomizer):
        self.library = library
        self.params = params
        self.pmap = {p.key: p for p in params}
        self.user_dir = ROOT / synth_id
        self.synth_id = synth_id
        self._randomizer = randomizer
        self.CATEGORIES = list(library) + [USER_CAT]

    def defaults(self):
        return {p.key: float(p.default) for p in self.params}

    def full(self, overrides):
        v = self.defaults()
        for k, x in overrides.items():
            if k in self.pmap:
                v[k] = float(x)
        return v

    def names_in(self, cat):
        if cat != USER_CAT:
            return list(self.library[cat])
        if not self.user_dir.exists():
            return []
        return [f.stem for f in sorted(self.user_dir.glob("*.json"))]

    def load(self, cat, name):
        if cat != USER_CAT:
            return self.full(self.library[cat][name])
        data = json.loads((self.user_dir / f"{name}.json").read_text(encoding="utf-8"))
        return self.full(data.get("params", data))

    def save(self, name, values):
        self.user_dir.mkdir(parents=True, exist_ok=True)
        name = re.sub(r"[^\w\- ]+", "_", name).strip() or "patch"
        data = {"name": name, "synth": self.synth_id,
                "params": {p.key: values[p.key] for p in self.params}}
        (self.user_dir / f"{name}.json").write_text(json.dumps(data, indent=2), encoding="utf-8")
        return name

    def randomize(self, current):
        v = self._randomizer(self.defaults())
        v["volume"] = current["volume"]
        return v

    def unknown_keys(self):
        return [(c, n, k) for c, d in self.library.items() for n, o in d.items()
                for k in o if k not in self.pmap]
