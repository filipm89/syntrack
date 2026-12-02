# Syntrack

Four synths in one window, chosen from a vertical sidebar with a flat-style thumbnail for each:

| Synth | What it is |
|---|---|
| OHMWERK M1 | vintage analog synth |
| NX-9 NEONCORE | cyberpunk / synthwave synth |
| PXL-8 CHIP | chiptune synth |
| DUSTWAVE C-60 | lo-fi tape synth |

## Demo
**[Watch / listen: docs/demo.mp4](docs/demo.mp4)** (101 s, with sound): funk on OHMWERK, cyber on NEONCORE, retro game music on PXL-8, lounge on DUSTWAVE. All four pieces are played by the app itself, using `tools/demo_songs.py`.

## Screenshots

| OHMWERK M1 | NX-9 NEONCORE |
|---|---|
| ![OHMWERK M1](screenshots/synthrack1.JPG) | ![NX-9 NEONCORE](screenshots/synthrack2.JPG) |

| PXL-8 CHIP | DUSTWAVE C-60 |
|---|---|
| ![PXL-8 CHIP](screenshots/synthrack3.JPG) | ![DUSTWAVE C-60](screenshots/synthrack4.JPG) |

## Requirements
- **Python 3.10+** (developed and run on 3.11, Windows 10)
- Tkinter, which ships with the standard Python installer

## Tech stack
| Library | Used for |
|---|---|
| `sounddevice` | audio output (PortAudio). Opens one low-latency stereo stream, preferring WASAPI on Windows |
| `numpy` | all DSP: oscillators, envelopes and effects are rendered block by block as arrays |
| `scipy` | `sosfilt` (C-implemented biquad cascades) for the filters, and a Hadamard matrix for the feedback-delay-network reverb |
| `tkinter` | the whole UI. Knobs, keyboard, scopes and the sidebar are custom `Canvas` widgets |

## How the code is organised
```
main.py                 entry point
synth/
  app.py                main window, computer-keyboard handling, synth switching
  sidebar.py            vertical tab menu with the flat thumbnails
  audio.py              AudioHost: one output stream that renders whichever engine is active
  panel_base.py         PresetPanel: generic panel (preset browser, knob layout, keyboard)
  widgets.py, params.py shared widgets (Knob, Keyboard) and the Param definition
  engine.py, fx.py      shared DSP building blocks (envelope, filters, reverb, ping-pong delay)
  preset_lib.py         factory + user preset storage (user presets saved as JSON)
  analog_ui.py          OHMWERK M1 (engine.py + params.py + presets.py)
  neon/ chip/ tape/     one package per synth: engine.py, params.py, presets.py, ui.py
```
Audio and UI are decoupled. The UI thread sets parameters and sends note events. The audio
callback calls `engine.process(outdata, frames)` on whichever engine is currently active.

### Adding a new synth
1. Create `synth/mysynth/` with:
   - `params.py`: a list of `Param` objects (key, range, default, curve).
   - `engine.py`: a class with `note_on(note)`, `note_off(note)`, `all_notes_off()`, `set(key, value)`,
     `set_rate(sr)` and `process(outdata, frames)` that fills a `(frames, 2)` float32 buffer.
   - `presets.py`: a `PresetLibrary(library, PARAMS, "mysynth", randomizer)`.
   - `ui.py`: subclass `PresetPanel`. Set `title`, `accent`, `theme`, `LAYOUT`, and implement `make_engine()`
     and `build_title()`. `chip/ui.py` is the shortest example.
2. Register the panel class in the tuple in `synth/app.py`.
3. Add a thumbnail function and a `THUMBS` entry in `synth/sidebar.py` (keyed by the panel's `title`).

## Recording a demo
`tools/record_demo.py` records the app window and its audio to an MP4. The audio is tapped directly
from the audio callback, so no loopback device is needed, and it plays a short scripted phrase on each synth.
```
pip install -r tools/requirements.txt
python tools/record_demo.py --seconds 6 --out docs/demo.mp4
```

## How it was built
Written in Python in PyCharm, with Claude Code (an AI coding assistant) used to help write and
refactor the code. The sidebar and flat thumbnails were added in a later pass on top of the
original tabbed version, which had ten synths. This repo is the four-synth release.

## Run
```
pip install -r requirements.txt
python main.py
```
Play with the computer keyboard (Z row = lower octave, Q row = upper), Left/Right = octave, Ctrl+Tab = next synth, Esc = panic.
