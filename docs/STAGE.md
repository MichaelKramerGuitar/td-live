# The stage copy (parked: to test before the first gig with visuals)

Idea: keep what you *play* apart from what we *build*. Development stays in `C:\Users\micha\code\TDlive` on `main`.
A second copy, checked out at the latest release tag, is the one you open for a show. A release becomes exactly
what goes on stage, and a half-finished idea on `main` can't reach it.

## Set up (once)

```
cd C:\Users\micha\code
git clone https://github.com/MichaelKramerGuitar/td-live.git TDlive-stage
cd TDlive-stage
git checkout live-07          # the release you trust
```

Takes and Exports stay per copy (they're not in git). Point the stage copy's Config › Takes Folder somewhere you
like (e.g. the dev copy's `Takes`) if you want them in one place.

## Before a gig

1. Update to the release you rehearsed with: `git fetch --tags` then `git checkout live-NN`.
2. Open `TDlive-stage\TDlive.toe`, press F1 (Perform mode: no network editor; Esc leaves it).
3. TDlive window: STAGE = Open (it fills the projector when a second display is connected; Show › Stage ›
   Stage Display picks which). Check the input meter, the click in your headphones (Config › Audio Routing),
   one short rehearsal.
4. Don't Ctrl+S in the stage copy unless you mean to (a saved .toe shows as a change; `git checkout -- TDlive.toe`
   puts the release back).

## Audio on stage

Kemper main outs straight to the PA. A second Kemper out into the Focusrite for TDlive to listen to. The click to
the Focusrite's headphone outputs (Config › Audio Routing › Click Outputs). TDlive never carries the guitar to the
house, so if the laptop has a problem, the music keeps going.

## To test (when we pick this up)

- [ ] Clone + checkout a tag; open; build state matches the release (the .toe in the tag is the saved one).
- [ ] Perform mode + stage window on a second display (a TV or projector), letterboxing right for 9:16 and 16:9.
- [ ] A 30-minute run: fps, the audio watchdog, no window popping over the projector.
- [ ] A startup script that opens the windows and goes to Perform mode by itself.
