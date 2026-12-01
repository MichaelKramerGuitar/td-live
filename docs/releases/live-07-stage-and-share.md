# live-07 — Stage and Share

The rig starts to face outward: a clean picture for a projector, a link into OBS, and exports that carry a title
and the person playing.

## What's new

- **Export add-ons** (TDlive window, take row):
  - **TITLE:** Off / Title / Title + line. The tune (from the take) and one line (the composer by default, or
    your own words in Config › Export) fade in over the first seconds. In 9:16 it sits above the area Reels and
    Shorts cover with their captions. Place, size and how long: Config › Export.
  - **HUMAN:** Off / Inset / Split / Ghost. Every take now records the camera next to it, in sync, so an export
    can show you in a corner window, below the visuals (9:16) or beside them (16:9), or faintly behind them.
  - **Preview:** with TITLE or HUMAN on, the window's monitor shows what the export will look like (the title
    in the export's own fonts and place, the live camera in the chosen layout). The preview is never recorded:
    takes stay clean, and the add-ons are applied at Export.
  - Exports say what they carry in their names (`..._split_titled.mp4`). Each take keeps a small info file
    (tune, composer, key, tempo, meter, mode).
- **STAGE:** a visuals-only window (no buttons, no status, no click dot) that fills the projector when a second
  display is connected.
- **SHARE:** Off / NDI / Spout, the visuals sent to OBS for streams and talk-style videos. NDI carries the guitar
  too. Setup in docs/OBS.md.
- **Audio routing:** Config › Audio Routing. The click can go to its own outputs (your headphones); take playback
  to its own.
- **Steadier audio input:** the input restarts itself at every start and after every take, and a watchdog
  restarts it if the guitar signal freezes (the "toggle Active after Record" bug).
- **Solar** chart (Miles Davis), and the minor-major 7 chord.

## Docs

- docs/OBS.md: TDlive into OBS (NDI, a first scene, recording and streaming).
- docs/STAGE.md: the stage copy (a second checkout at a release tag for shows), parked until the first gig with
  visuals.
