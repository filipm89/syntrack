"""One audio output stream shared by all synth engines; renders the active one."""
import traceback

import sounddevice as sd

BLOCK = 256


class AudioHost:
    def __init__(self):
        self.engine = None        # swapped by the UI when the tab changes
        self.stream = None
        self.sr = 48000
        self.device_name = "?"
        self.error = None
        self.tap = None           # optional callable(outdata) used by tools/record_demo.py

    def start(self, engines):
        """Open the output stream, preferring WASAPI (lowest shared-mode latency)."""
        candidates = []
        try:
            for api in sd.query_hostapis():
                if "WASAPI" in api["name"] and api["default_output_device"] >= 0:
                    candidates.append(api["default_output_device"])
        except Exception:
            pass
        candidates.append(None)   # system default
        last_err = None
        for dev in candidates:
            try:
                info = sd.query_devices(dev, "output")
                sr = int(info["default_samplerate"])
                for e in engines:
                    e.set_rate(sr)
                self.sr = sr
                self.stream = sd.OutputStream(
                    device=dev, samplerate=sr, channels=2, dtype="float32",
                    blocksize=BLOCK, latency="low", callback=self._callback)
                self.stream.start()
                self.device_name = f"{info['name']} @ {sr} Hz"
                return
            except Exception as e:
                last_err = e
                self.stream = None
        raise RuntimeError(f"Could not open audio output: {last_err}")

    def stop(self):
        if self.stream is not None:
            self.stream.stop()
            self.stream.close()
            self.stream = None

    def _callback(self, outdata, frames, time_info, status):
        eng = self.engine
        if eng is None:
            outdata.fill(0)
            return
        try:
            eng.process(outdata, frames)
            if self.tap is not None:
                self.tap(outdata)
        except Exception:
            outdata.fill(0)
            if self.error is None:
                self.error = traceback.format_exc()
                print(self.error)
