"""Record a demo video of Syntrack (screen + the app's own audio) to an MP4.

The audio is tapped straight from the audio callback (no loopback device or Stereo Mix needed),
the video is the app window captured with `mss`, and `imageio-ffmpeg` supplies an ffmpeg binary
to encode and mux both. The tool plays a short scripted piece on each synth in turn (see tools/demo_songs.py).

    pip install mss pillow imageio-ffmpeg
    python tools/record_demo.py                    # all four synths -> demo.mp4
    python tools/record_demo.py --only 2 --out chip.mp4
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
from tools.demo_songs import SONGS         # noqa: E402

OUT_W, OUT_H, FPS = 1280, 720, 20


class Recorder:
    def __init__(self, app, out, only=None):
        self.app, self.out, self.only = app, Path(out), only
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
    def _load_preset(self, panel, part):
        if part.preset is not None:
            if isinstance(part.preset, tuple):
                panel.load(*part.preset)
            else:                                        # OHMWERK: flat preset list
                names = [n for n, _ in panel.presets]
                panel.load_preset_index(names.index(part.preset))
        if part.bpm is not None and "bpm" in panel.knobs:
            panel.engine.set("bpm", part.bpm)
            panel.knobs["bpm"].set_value(part.bpm)

    def _start_part(self, panel, part):
        if part.octave is not None and part.octave != self.app.octave:
            self.app.shift_octave(part.octave - self.app.octave)
        self.app.panic()
        self._load_preset(panel, part)

    def play_song(self, song):
        """Schedule a whole song; returns its length in seconds."""
        app, root = self.app, self.app.root
        app.select(song.synth)
        root.geometry("+0+0")
        root.lift()
        root.update()
        panel = app.panels[song.synth]
        if song.octave != app.octave:
            app.shift_octave(song.octave - app.octave)
        spb = 60.0 / song.bpm
        t = 0.1
        for part in song.parts:
            root.after(int(t * 1000), self._start_part, panel, part)
            base = t + 0.15                                # let the preset settle
            for start, off, length in part.notes:
                on, dur = base + start * spb, max(0.05, length * spb)
                root.after(int(on * 1000), self._press, [off])
                root.after(int((on + dur) * 1000), self._release, [off])
            t += part.beats * spb + 0.15
        return t + song.tail

    def _press(self, offs):
        for o in offs:
            self.app._press(self.app._base_note() + o)

    def _release(self, offs):
        for o in offs:
            self.app._release(self.app._base_note() + o)

    def run(self):
        app = self.app
        app.host.tap = self.tap
        songs = [make() for make in SONGS]
        if self.only is not None:
            songs = [songs[self.only]]
        state = {"i": 0}

        def next_song():
            if state["i"] >= len(songs):
                finish()
                return
            length = self.play_song(songs[state["i"]])
            print(f"  playing: {songs[state['i']].title} ({length:.1f} s)")
            state["i"] += 1
            app.root.after(int(length * 1000), next_song)

        def finish():
            self.recording = False
            app.root.after(300, app.root.destroy)

        def begin():
            self.recording = True
            self.t0 = time.perf_counter()
            threading.Thread(target=self._grab_loop, daemon=True).start()
            next_song()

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
    ap.add_argument("--only", type=int, help="record just one song (0=OHMWERK 1=NEONCORE 2=PXL-8 3=DUSTWAVE)")
    ap.add_argument("--out", default="demo.mp4")
    a = ap.parse_args()
    Recorder(App(), a.out, a.only).run()


if __name__ == "__main__":
    main()
