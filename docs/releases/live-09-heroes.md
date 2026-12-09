# live-09 — Heroes

A new mode for playing a tune with its composer in the room: the hero's portrait drawn in light, a shape from
the harmony floating over it, and your melody running through both.

## What's new

- **Heroes mode** (MODE = Heroes):
  - **The portrait:** the hero's edges, kept simple: Lines (the silhouette and the inner lines of the face and
    hands) or Points. By default the hero is the chart's composer; a chart can name its own.
  - **The shape:** one large form over the portrait that follows the harmony, in the key's palette colour.
    - **Attractors:** the galaxy's attractor for the key's relation to home (Aizawa at home, Halvorsen for the
      major-third cohort, Four-wing for the minor-third cohort, Thomas near, Lorenz far).
    - **Calabi-Yau:** Hanson's cross-sections z1^n + z2^n = 1, with n by the same relation: home 5 (the
      quintic), major-third cohort 3, minor-third cohort 4, near 2, far 6. Tension turns the hidden dimensions
      into view.
  - **The melody:** every note you play sends a comet of light through the shape in its synesthesia colour
    (spelled in the current chord-scale). Register sets where it starts; how hard you play sets how bright and
    how long. The same note runs around the portrait's silhouette, and the portrait's lines take the colour of
    comets passing near them.
  - **Buttons:** HERO, LOOK (Attractors / Calabi-Yau), MORPH (KEY CHANGE: on the chord, ½, 1, 2 or 4 bars),
    PORTRAIT EDGES, MELODY IN PORTRAIT (Off to Max), PHOTO CREDIT.
- **Kenny Barron**, the first hero, after Tore Sætre's photo from the Oslo Jazzfestival 2018 (CC BY-SA 4.0).
  The photo credit shows small in the corner (keep it on for anything you post).
- **Voyage** chart (Kenny Barron), 250 bpm: F, Db, D, Eb, E and home, every key role once.
- **Searchable dropdowns** in the TDlive window: every button with three or more options (CHART, KEY, MODE,
  TAKE, HERO, MORPH, ...) opens a list. Type any part of a name to filter; arrows and Enter, or a click, to pick;
  Esc or a click elsewhere to close. Two-option buttons still just flip. While a list is open, Space, R, H and
  the pedal are ignored, so typing never starts a take.
- **Fix:** saving no longer warns "Can't pickle <class 'harmony.Chord'>" (the galaxy's and Recitation's working
  memory is no longer stored in the .toe).

## Heroes and photos

- heroes/<id>.yaml: who, the photo's source, author, licence and credit line. A photo is committed only when its
  licence allows sharing it (public domain, CC0, CC BY, CC BY-SA, or permission); a test checks it.
  docs/HEROES.md: where to find photos, the rules, adding a hero.
- Visuals made with a CC BY-SA photo carry its credit and are CC BY-SA too.

## Known

- Heroes mode does its drawing in Python, so it is the heaviest mode. Recording a take in Heroes mode can still
  crackle now and then. Rehearsing in Heroes, and recording in every other mode, are clean. Next: Heroes drawn on
  the graphics card.
