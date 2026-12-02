"""Record a demo video of Syntrack (screen + the app's own audio) to an MP4.

The audio is tapped straight from the audio callback (no loopback device or Stereo Mix needed),
the video is the app window captured with `mss`, and `imageio-ffmpeg` supplies an ffmpeg binary
to encode and mux both. The tool plays a short scripted pattern on each synth in turn.

    pip install mss pillow imageio-ffmpeg
    python tools/record_demo.py                    # ~6 s per synth -> demo.mp4
    python tools/record_demo.py --seconds 8 --out docs/demo.mp4
"""
import argparse
import subprocess
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import imageio_ffmpeg                      # noqa: E402
import mss                                 # noqa: E402
from PIL import Image                      # noqa: E402

from synth.app import App                  # noqa: E402

OUT_W, OUT_H, FPS = 1280, 720, 20
# (semitone offset from the octave's base note, beats) - a little pentatonic phrase, then a chord
PHRASE = [(0, 1), (4, 1), (7, 1), (12, 1), (9, 1), (7, 1), (4, 1), (2, 1)]
CHORD = (0, 4, 7, 11)


class Recorder:
    def __init__(self, app, seconds_per_synth, out):
        self.app, self.seconds, self.out = app, seconds_per_synth, Path(out)
        self.audio = []
        self.recording = False
        self.frames = []        # (timestamp, PIL image)
        self.t0 = None

    # ---- audio: copy every rendered block
    def tap(self, outdata):
        if self.recording:
            self.audio.append(outdata.copy())

    # ---- video: grab the window region on a background thread
    def _grab_loop(self):
        with getattr(mss, "MSS", mss.mss)() as sct:
            while self.recording:
                root = self.app.root
                box = {"left": root.winfo_rootx(), "top": root.winfo_rooty() - 31,
                       "width": root.winfo_width(), "height": root.winfo_height() + 31}
                shot = sct.grab(box)
                img = Image.frombytes("RGB", shot.size, shot.bgra, "raw", "BGRX")
                img.thumbnail((OUT_W, OUT_H), Image.LANCZOS)
                canvas = Image.new("RGB", (OUT_W, OUT_H), "black")      # letterbox to a fixed size
                canvas.paste(img, ((OUT_W - img.width) // 2, (OUT_H - img.height) // 2))
                self.frames.append((time.perf_counter() - self.t0, canvas))
                time.sleep(max(0.0, 1 / FPS - 0.01))

    # ---- scripted playing, driven from the Tk event loop
    def play_synth(self, index):
        app = self.app
        app.select(index)
        app.root.geometry("+0+0")
        app.root.lift()
        app.root.update()
        beat = 0.32
        events, t = [], 0.4
        for off, beats in PHRASE:
            events.append((t, [off], beat * beats * 0.9))
            t += beat * beats
        events.append((t + 0.2, list(CHORD), 2.2))
        for when, offs, length in events:
            app.root.after(int(when * 1000), self._press, offs)
            app.root.after(int((when + length) * 1000), self._release, offs)

    def _press(self, offs):
        for o in offs:
            self.app._press(self.app._base_note() + o)

    def _release(self, offs):
        for o in offs:
            self.app._release(self.app._base_note() + o)

    def run(self):
        app = self.app
        app.host.tap = self.tap
        order = list(range(len(app.panels)))
        state = {"i": 0}

        def next_synth():
            if state["i"] >= len(order):
                finish()
                return
            self.play_synth(order[state["i"]])
            state["i"] += 1
            app.root.after(int(self.seconds * 1000), next_synth)

        def finish():
            self.recording = False
            app.root.after(300, app.root.destroy)

        def begin():
            self.recording = True
            self.t0 = time.perf_counter()
            threading.Thread(target=self._grab_loop, daemon=True).start()
            next_synth()

        root = app.root
        root.geometry("+0+0")
        root.attributes("-topmost", True)        # keep Syntrack in front so only it is captured
        root.lift()
        root.focus_force()
        root.after(1200, begin)
        app.root.mainloop()
        app.host.tap = None
        self.encode()

    def encode(self):
        if not self.frames or not self.audio:
            sys.exit("Nothing was recorded (no audio blocks or frames).")
        pcm = (np.clip(np.concatenate(self.audio), -1, 1) * 32767).astype("<i2")
        sr = self.app.host.sr
        with tempfile.TemporaryDirectory() as tmp:
            wav = Path(tmp) / "audio.wav"
            with wave.open(str(wav), "wb") as w:
                w.setnchannels(2)
                w.setsampwidth(2)
                w.setframerate(sr)
                w.writeframes(pcm.tobytes())
            cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{OUT_W}x{OUT_H}", "-r", str(FPS),
                   "-i", "-", "-i", str(wav),
                   "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "23",
                   "-c:a", "aac", "-b:a", "160k", "-shortest", str(self.out)]
            self.out.parent.mkdir(parents=True, exist_ok=True)
            proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
            # constant frame rate: for each output tick use the latest frame captured so far
            n_out = int(self.frames[-1][0] * FPS)
            j = 0
            for k in range(n_out):
                while j + 1 < len(self.frames) and self.frames[j + 1][0] <= k / FPS:
                    j += 1
                proc.stdin.write(self.frames[j][1].tobytes())
            proc.stdin.close()
            proc.wait()
        print(f"Wrote {self.out}  ({n_out / FPS:.1f} s video, {len(pcm) / sr:.1f} s audio)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seconds", type=float, default=6.0, help="seconds spent on each synth")
    ap.add_argument("--out", default="demo.mp4")
    a = ap.parse_args()
    Recorder(App(), a.seconds, a.out).run()


if __name__ == "__main__":
    main()
