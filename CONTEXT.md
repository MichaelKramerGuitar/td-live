# TDlive — context

Working document for Michael and Claude. Read this first when resuming. Sister project:
[td-experiment](https://github.com/MichaelKramerGuitar/td-experiment) ("8 Little Prayers": offline,
data-driven visuals), whose architecture and lessons this project reuses.

## 1. What this is

A TouchDesigner rig for **live solo guitar performance** with visuals that listen. The same rig rehearses and
records. Trio comes later; solo guitar is the focus.

Signal: Kemper → Focusrite 18i16 → TouchDesigner (direct from the interface, no Ableton needed to start).
Camera: webcam, with a "me in shot / pure shot" toggle.

## 2. Why (stated motives, kept explicit on purpose)

Two scorecards, kept separate so neither grades the other:

- **The art** (curiosity): audio-visual reactivity, data that matters to Michael, his synesthesia, his
  three-circle notation, visuals that "play duo" informed by song form. Judged by: did it teach something; would
  Michael stand behind it.
- **The delivery** (career): Instagram and YouTube as ways in; michaelkramerguitar.com (Bandzoogle) as the hub;
  growing the mailing list; material that helps with booking venues. Judged by process benchmarks Michael
  controls (pieces finished, clips posted, sign-ups per month), reviewed monthly, not view counts.

Live performance with listening visuals is where the two meet: it's both the richest art direction and the
most useful booking material.

## 3. Core ideas

- **Synesthesia palette** (`synesthesia/palette.yaml`): 17 spellings, Michael's own descriptions, starting colours
  to tune by eye. Representational, airy, never flat. The root of a chord dominates.
- **Spelling comes from the chart.** Audio gives a pitch class; the colour belongs to its spelling; the chart's
  harmony decides the spelling. This is what ties synesthesia, song form and notation into one system.
- **Charts** (`charts/`, `docs/NOTATION.md`): Michael's three-circle notation as data, a "book" we grow
  ourselves: originals first; standards when useful.
- **Notation as performer:** the three circles drawn live (outer ticks the bar, middle lights roots and melody,
  inner walks the form), so the visual knows where the tune is going and can anticipate, not just react.
- **Record the performance as data:** live recording at full quality is limited (TD Non-Commercial caps output at
  1280 px; recording + preview dropped TD to ~45 fps in td-experiment). So record audio, camera and control
  moves, and re-render the visuals offline at full quality. Rehearse stays fully live.

## 4. Roadmap

| Milestone | What | Done when |
|---|---|---|
| **M0 bootstrap** | repo, palette, chart schema, Gangster Flick sketch, tools + tests | ✅ this commit |
| **M1 skeleton** | Focusrite in (ASIO), webcam, Record / Rehearse with countdown, Space = start/stop, TDlive window (preview + buttons + input meter), modes Mirror + Ripples, the bus (`docs/LIVE_RIG.md`) | Michael can rehearse and record a take — ✅ 2026-11-20, end-to-end POC working (camera at 640x480) |
| **M2 harmony engine** | key-free (Roman numeral) charts; spelling in any key by letter arithmetic; chord-scales; weights (root > 3rd/7th > 5th > tensions); fretboard positions (`tools/harmony.py`) | ✅ 2026-11-21: blues + rhythm changes spell correctly in all 15 keys (tests) |
| **M3 form clock** | load a chart in TD; pick key + tempo in the TDlive window; count-off = bar 1; bar/section/chord clock on the bus; loops choruses | the visual knows which bar and chord it's on — ✅ 2026-11-21 (song COMP, musical count-in, Chart/Key buttons) |
| **M4 fretboard landscape** | Michael's image (below), first from the chart alone: wells at every chord-scale position, mass = weight, palette colours | the neck bends with the changes — ✅ 2026-11-21 v1 (60 fps; `docs/img/landscape_blues_F.jpg`) |
| **live-01** | tag: the rig ready for real takes (`docs/releases/live-01-fretboard-landscape.md`) | ✅ 2026-11-22 |
| **M5 listening** | pitch-class (chroma) analysis; played notes become dynamic masses ("melodic nodes"); later: key suggestion from the first bars | the landscape answers what's played |
| **M6 the circles** | three-circle notation drawn live from chart + audio | "playing duo" — v1 2026-11-23 (Notation mode, Stablemates) |
| **live-02** | tag: three circles + new window + click benchmarks (`docs/releases/live-02-three-circles.md`) | Michael's call |
| **Palette pass** | Michael hones the synesthesia colours by eye (pinned 2026-11-23) | soon |

### Michael's fretboard landscape (2026-11-21, his description)

A huge fretboard trailing off to the horizon in one-point perspective ("Star Wars credits"), implied by the
topology of a landscape more than drawn. The eye is at the bridge, looking toward the nut. The harmony of the
moment sits on it like planetary bodies: mass proportional to harmonic importance for grounding the harmony,
dynamic when a melodic node matters. Mass bends the surface the way a star bends spacetime (a basketball on a
trampoline). Nodes can be grips (chord shapes), but more often they're the whole harmonic topology of the
chord-scale, *from the perspective of* the passing root and melodic node - like his bird's-eye chord-scale
diagrams (every position of the scale over 19 frets), seen from the bridge instead.

Delivery track (in parallel, later): a page on the Bandzoogle site for 8 Little Prayers with the
process story and a sign-up; short cuts for Reels; Claude can help in the browser when we get there.

## 5. Decisions and open questions

- 2026-11-20: solo guitar first; audio straight from the Focusrite (USB ASIO, inputs 1+2 by default). (Check: can Ableton and TD share the
  interface at the same time on Windows? Only if needed.)
- 2026-11-20: Michael's Gangster Flick illustration is kept out of this public repo (his artwork; colours there
  are layer colours, not synesthesia).
- 2026-11-21: Blues and Rhythm Changes before Gangster Flick (hone the system on known forms first).
- 2026-11-21: charts are key-free (Roman numerals); Michael picks the key before the count-off; audio key
  suggestions later, never switching mid-tune.
- 2026-11-21: the fretboard landscape is the target visual for M4-M5 (it uses the same chart -> chord ->
  spelled chord-scale pipeline, so it ties the ideas together rather than adding one).
- Open: fixed vs relative do for harmony circles; colours for Cb/Fb/E#/B# and double sharps/flats (stand-in:
  enharmonic fallback); accent resolution.
- 2026-11-21: tuning is a Config choice, standard by default (alternate tunings are rare but real).
- 2026-11-21: chord-scale defaults approved; charts override chord by chord; charts can be subclassed
  (`extends` + `changes_patch`). Blues + rhythm changes versions approved as defaults.

## 6. Session log

- **2026-11-20 — session 1.** Bootstrap (M0): palette, chart schema, Gangster Flick sketch, chartlib + tests,
  palette swatch render.
- **2026-11-20 — session 1b.** Local folder linked to GitHub. M1 skeleton built by `scripts/build_live.py`
  (logic in `modules/show/`): Focusrite USB ASIO inputs 1+2, C920 webcam, Rehearse/Record with countdown,
  Space/Esc/R/H, take naming, TDlive window (opens on start). Test take OK (1280x720 60 fps MJPEG + stereo
  audio). Camera: Michael found the fix - a hand-made Video Device In at 640x480 works; the C920's HD modes
  stall at "Initializing..." (HD is a later task). Michael: "the e2e POC is working PERFECT". M1 done.
  Palette: Ab tuned redder.
  Next: M2 (palette live + pitch-class analysis); also tune Ripples response with real playing.
- **2026-11-21 — session 2.** Harmony engine (`tools/harmony.py`): Roman-numeral charts, letter-arithmetic
  spelling, chord-scales, weights, fretboard positions; `charts/blues_jazz.yaml`, `charts/rhythm_changes.yaml`;
  schema 0.2 (`changes_notation`, `default_key`); `render_fretboard.py`. Roadmap re-sequenced around
  Michael's fretboard landscape.
- **2026-11-21 — session 2b.** M3 form clock: configurable tunings, per-chord scale overrides, chart inheritance
  (`blues_basic` extends `blues_jazz`), `tools/formclock.py`; TD `song` COMP with engine (tables now / tones /
  positions + clock CHOP), musical count-in ending on bar 1, Chart + Key buttons. Next: M4 fretboard landscape.
- **2026-11-21 — session 2c.** M4 fretboard landscape v1: real fret spacing, eye behind the bridge looking to
  the nut, line terrain sunk by gaussian wells (depth ~ weight^2), palette colours, eased chord morphs, planets
  for root/3rd/7th, level glow + hit flash. Debugged TD 2025 instancing (default sphere; no premultiply on data
  textures). Next: Michael plays through it; then M5 listening (played notes as masses).
- **2026-11-21 — session 2d.** Michael's feedback on the landscape: perspective, materials and morph speed right;
  planets could be more radiant. Added: planet Clarity + Radiance; "Me" camera presence behind the land (ghost /
  outline / negative, brightness follows playing energy, tinted by the chord root, room cut + soft focus); click
  (visual window + preview dot, and/or audio tick to the interface; never recorded). Next: Michael's first real takes;
  then M5 listening.
- **2026-11-21 — session 2e.** TDlive window: take playback (Take + Play buttons, sound to the interface),
  tempo −/+ buttons, Me style button; panel now two rows. Michael ready for real takes.
- **2026-11-21 — session 2f.** First real takes: recording was choppy (MJPEG ~15 fps) -> Hap (~32 fps) and a
  steady 30 fps rig; Me brightened; playback sound via Audio Movie CHOP; Delete button (confirm, deferred file
  removal because TD holds played movies). TD froze once (Audio File In on a .mov stopped + cleared at once);
  after the forced restart, the build script restored everything that hadn't been saved.
- **2026-11-21 — session 2g.** Export button (ffmpeg -> 1080p H.264 mp4 in Exports/), Find Guitar Input, Me as a
  corner tile. Takes recorded silent audio: investigating (guitar is on Focusrite input 1; input numbering
  confirmed 0-based in TD).
- **2026-11-21 — session 2h.** Silent / missing takes solved: (1) selecting inputs by index picked the wrong
  input - Michael switched audio_in to all inputs by name; the build now picks the guitar by channel name and
  sends 2 channels to the recorder (20 channels made it silently write nothing); (2) Space in the network editor
  paused the timeline, which froze the show (Execute DAT frame callbacks + run(delayFrames) follow the timeline) -
  a real-clock watchdog now keeps it playing. Corner tile uses the outline look.
- **2026-11-22 — session 2i.** Release notes for `live-01-fretboard-landscape` (tag push is blocked from this
  session; Michael publishes it in the GitHub UI). Audible click fixed: `click/to_interface` Active was stuck in
  CONSTANT mode despite its expression (same for `playback_out`); build now forces expression mode. M5a: pitch
  follower (`modules/analysis/pitch.py`, McLeod NSDF, bus gains midi/clarity/freq; offline 0/49 errors MIDI 40–88)
  and the gesture whisp (`modules/landscape/gesture.py`: hand-position string/fret guess, palette colour, puffs that
  rise/drift/fade). Cook-loop lesson: Script CHOP memory via `scriptOp.store/fetch` re-cooks itself in a loop —
  keep per-op state in a module-level dict. Verified live: tracks Michael's line at ~0.95 clarity.
- **2026-11-23 — session 3.** Export progress (ffmpeg `-progress`: %, bar, ETA). TDlive window redesigned:
  header status line (moved out of the preview), captions, buttons sized to their widest text, grouped rows,
  state colours. Project "Michael's TouchDesigner Projects" created on claude.ai (these docs live there too).
  `charts/stablemates.yaml` from Michael's changes (spells exactly as written in Db; `9`/`13` qualities added).
  Click: Visual / Audio / Every buttons; click every beat, bar, or **form** (section tops + count into each
  section; big number = bar in section). Next: M6 circles mode, prototyped on Stablemates (Michael: how to draw
  the 14-bar A; melodic nodes).
- **2026-11-23 — session 3b.** M6 v1: Notation mode (three circles) — outer meter polygon + accents + beat light,
  circle of fifths with chord-scale nodes and harmony circles (outside major / inside minor, chord-tone polygons
  on fixed-do mini circles), played-note constellation, inner form shape with bar progress / zig-zag / play
  order. One GLSL pass over ~200 primitives from a Script TOP. Draft release notes `live-02-three-circles`.
  Pinned: palette pass soon.
- **2026-11-23 — session 3c.** Michael's answers: fixed do preferred, movable do as an option; the inner circle
  shows PHRASING (Stablemates A = 10 + 4, the 10 as 2 + 8 or 8 + 2); names optional (off by default); melodic
  nodes per bar (null = carry on). Schema: `form.sections[].phrasings`, `melody` (key-free degrees).
  `harmony.chord_function` names a node over a chord (9 -> 13, #9 over dominants). Stablemates split into A1
  (into the bridge on C7alt) / B / A2. Notation row in the window (mode-only row). Text TOP spec DAT lesson: it
  keeps its old text when the table empties and doesn't re-cook on table changes by itself (hide by font alpha;
  give the text param an expression that reads the table).
- **2026-11-25 — session 4.** Harmony Journey begins (concept + decisions live in the claude.ai project under
  `harmony-journey/`, out of git for now). Step 1 code: `tools/journey.py` (cohorts, key torus, perfect-cadence
  and plagal families spelled toward their targets, related ii, tension dials). Charts: All The Things You Are,
  Along Came Betty (Michael's changes, his hearing in `analysis`). Harmony: slash chords (`I/3`), -9, maj13, 7b9.
  Performance meter (Song › Meter, METER button). Too-wide rows shorten the chart title.
- **2026-11-25 — session 4b.** Endings: chart `endings` (last chorus only), armed hands-free with the End key
  (E / PageDown: Bluetooth page-turner pedals send those) -> the last chord rings a bar, then the take stops.
  Verified live on ATTYA (bar 36 = Abmaj7, then idle). Next: Journey step 2, the "Solar" mode.
- **2026-11-25 — session 4c.** Journey step 2, first picture: **Harmony Galaxy** mode (Michael renamed it from
  "Solar", a standard he'll chart). Key stars placed by fifths distance from home in a gravity landscape (home
  and its cohorts dig valleys, the further out the higher), the local tonic (from Michael's `analysis` roles via
  `journey.journey_plan`) deepens its valley and carries 7 diatonic planets; secondary chords orbit as moons; a
  traveller comet with a trail, and a tether home that sags when slack and pulls taut/red with tension. Drawn
  with the notation shader (layers: grid at half resolution). Mode row now per mode (Galaxy: camera view, grid,
  tether, key names, caption). Lesson: a Text TOP expression with no changing reference never re-evaluates
  (add absTime.frame).
- **2026-11-25 — session 4d.** Galaxy body cam (Michael: the melody traveller is the protagonist): the camera
  rides just behind and above the traveller, looking along its smoothed heading, wide lens (Body Cam Field Of
  View, 62). Camera View now cycles Body cam / Follow / From above; body cam is the default. Rigid attachment
  (only the heading smoothed) keeps the traveller in the lower middle; sizes capped up close.
- **2026-11-25 — session 4e.** Galaxy performance: the grid was ~1,100 segments that every pixel of BOTH passes
  looped over. Now each layer has its own rows in the primitive texture (draw.frag: uLayer picks rows 3*layer..),
  the grid is built with numpy (13 x 26), depth-faded, drawn at 0.25 resolution (Gridres). Measured with grid
  on: 30 fps; GPU ~6 ms grid + ~10 ms bodies; Script TOP ~5 ms. Lesson: the per-pixel primitive loop costs
  (pixels x primitives) - keep lists short per pass; GPU instanced quads would be the next step if needed.
  Protagonist: comet or **melody whisp** (pitch follower -> palette-coloured puffs born at the traveller, higher
  for higher notes, joined in order, left behind as a wake).
- **2026-11-26 — session 5.** Textures begin (claude.ai project `harmony-journey/TEXTURES.md`). Offline prototype
  (`tools/attractors.py`, `scripts/proto_attractors.py`): 7 attractors normalised, tension blends a calm laminar
  orbit into each strange attractor (Lorenz all-or-nothing), one attractor per key role (home Aizawa, Coltrane
  cohort Halvorsen/TSCUS, minor-third cohort Four-Wing, near Thomas, far Lorenz), particles stream key to key and
  dissolve onto the new attractor, a quarter stay home. Then the **Attractor texture** in Harmony Galaxy: GPU
  particles (32k; sim = GLSL TOP in a feedback loop, generated by `scripts/gen_attractor_glsl.py` from the same
  Python; seeds from `modules/galaxy/attractor_seeds.npy`), instanced camera-facing billboards rendered through a
  TD camera matched each frame to the galaxy's own projection, points / trails (feedback fade) / both, with the
  stars or abstract. Window: TEXTURE, PARTICLES, SHOW. Measured: sim ~0.1 ms, render 1-7 ms, ~28 fps in body cam
  with everything on. Lessons: `par['name'] = x` doesn't set built-in pars (use getattr(...).val); a loop
  variable named like an operator variable silently breaks later wiring; size GLSL uniform blocks via
  op.seq.vec.numBlocks first.
- **2026-11-27 — session 6.** Fluid texture, first pass (Michael's two images: harmony as the creek bed the
  melody flows over / harmony as the medium's properties the melody pushes against; looks: ink first, then water
  surface and smoke; current and pings configurable; flat top-down first, draped later). GPU stable fluids in
  `modules/galaxy/fluid/*.frag` (build inlines `common.glsl`): velocity (advect + vorticity confinement + current
  + bed + traveller push + note bursts), divergence, 20 Jacobi pressure passes, projection, ink, the bat's pings
  (wave equation, speed ~ sqrt(depth of the harmony bed)), view (ripple refraction), star marks. Python:
  `fluid_tops.py` (bed height map from the galaxy wells, marks), `world.fluid_update` (uniforms, note onsets,
  pings every / long / off, current none / pull home / the form). ~30 fps; fluid GPU ~2 ms. Lessons: a new GLSL
  TOP offers scripts only 3 input connectors; in a texture where nothing on screen pulls the world Script TOP it
  doesn't cook (cook it from the frame tick); keep cross-module state in COMP storage. Image 2 (medium) next.
- **2026-11-27 — session 6b.** Beatrice (Sam Rivers) from Michael's changes, nodes and hearing (16 bars, F).
  "Gestural function" (Michael): root motion and voice leading carry function when the quality doesn't (Dameron's
  Lady Bird turnaround; Beatrice's Gbmaj7#11 -> Fmaj7, Ebmaj7 -> D-7, the D-7 C-7 Bb-7 A-7 line):
  `journey.gestural(chord, next, prev)` -> subV / V / line, softened when not a dominant 7. Fluid: a drain into
  home's whirlpool (the pressure solve targets edge sources + a home sink) and background ink: off / grey / a
  muted, slowly shifting shade of the current chord root.

- **2026-11-27 — release live-05 (Fluid).** Michael played the fluid: "BY FAR the most interactive feeling duo
  partner", and it evoked Hawking radiation: the harmony nodes as moving black holes, the melody "coming off"
  them. Keep that image for Image 2 (harmony as the medium). Notes: docs/releases/live-05-fluid.md.
- **2026-11-30 — session 7.** Fluid, Image 2: harmony as the medium (visuals/galaxy › Medium = harmony; off =
  live-05). The black hole = the current chord root's star (eases to it on each change): thick water, an accretion
  swirl, a dark core with a photon ring, slight lensing; your notes radiate ink off its horizon, stronger the more
  they pull against the chord (Michael's Hawking-radiation image). Thickness also in the bed's wells. Pressure =
  journey tension (water wells up at the local key and drains home). Your note over the chord (`world.note_kind`
  from song/tones): chord tone = smooth wide push, tension = a swirl (alternating spin), outside = a pop and an air
  pocket (ink alpha; expands in the pressure solve, thins as it expands, lingers in thick water). Settings:
  Thickness, Pressure, Air Pockets, Swirl, Hawking Radiation, Black Hole Size. ~30 fps. Tested with fake notes
  only. Lesson: an expanding quantity carried semi-Lagrangian must thin out by the divergence, or it runs away.
- **2026-11-30 — session 7b.** Fix: the Fluid went black after the Image 2 build. `pow(x, 2.0)` with x < 0 (inside
  the horizon) is undefined in GLSL and gave NaN on Michael's GPU; the flow spread it everywhere. Now `sq(x)` in
  common.glsl, plus NaN guards in velocity, ink and pressure so a bad value can never stick. Window: MEDIUM button
  in the Galaxy row (Harmony / Off); SHOW reads Stars / Abstract so the row fits. Lesson: never pow() a value
  that can go negative; guard feedback loops against NaN.
- **2026-11-30 — session 7c.** Window: a Medium row in Harmony Galaxy (THICKNESS, PRESSURE, AIR POCKETS, SWIRL,
  HAWKING RADIATION, BLACK HOLE SIZE), shown only when Texture = Fluid and Medium = Harmony (`SHOW_IF` in
  build_live.py); each button steps through levels (`buttons.MEDIUM_LEVELS`). The panel gains a row (867 px).
  Release live-06 "The Medium" (docs/releases/live-06-the-medium.md).
- **2026-11-30 — session 7d.** Solar (Miles Davis) chart: standard changes, key-free, home C minor; analysis is
  Claude's first reading (ii-V's down by whole steps F, Eb, Db; minor ii-V home), melody nodes to come from
  Michael. Quality `-maj7` (melodic minor). TDlive.toe saved by Michael after the Medium row; release live-06.
- **2026-12-01 — session 8 (release live-07).** Michael's local repo had a zero-filled `refs/heads/main` and
  `refs/tags/live-06` (written as the bridge dropped on 11-30): repaired from git's own log/remote (backup
  `.git/main.zeroed-backup`), fsck clean. Built: STAGE window (visuals only; fills display N when there are 2+,
  else a framed 960x540 window), SHARE Off/NDI/Spout (Spout: "Unable to share DirectX Texture... not Vulkan
  compatible on this GPU"; NDI works, carries the guitar), Config › Audio Routing (click / playback outputs as
  `N:Output_N`), the camera recorded next to every take (`cam_take` Select TOP -> `cam_recorder`, Hap, same frame;
  a wire can't cross COMPs, the first try recorded 128x128), take info json, export add-ons via
  tools/exportgraph.py (title + line with fade, Reels-safe; human inset/split/ghost; tested on every combination
  with ffmpeg offline + a real take). Seen once: the first take right after a full rebuild came out 4x long (1572
  frames in 13 s; camera file fine); not reproduced. Docs: OBS.md, STAGE.md (parked), LIVE_RIG.md.
  Audience context (project doc audience/STRATEGY.md): posts with people reach ~6x; every post a title + one line.
- **2026-12-01 — session 8b.** Michael couldn't see TITLE / HUMAN do anything (they only apply at Export): added
  a preview in the window's monitor (output/addon_view GLSL over monitor_source, mirroring exportgraph; title Text
  TOPs use the export's font files with sizes in pixels, geometry from `exportgraph.title_layout`). Never recorded.
- **2026-12-01 — release live-07 (Stage and Share).** Saved .toe with the add-on preview. Next idea (Michael):
  filters / looks for the Split and Inset camera shots.
- **2026-12-04 — session 9 (branch `recitation`).** Recitation mode, from Michael's write-up (project doc
  recitation/RECITATION.md): a text spoken by the guitar, a syllable per attack. Built offline: the recitation
  format (one-line syllable notation with stress and breaths), tools/recitation.py (parse, check, propose via
  pyphen + cmudict, Reciter with double-trigger / breath-resync / nudge), the "grow" layout (stem + alternating
  leaf-lines + bloom, rows fill the frame's aspect), scripts/proto_recitation.py (stills in docs/img), first
  recitation recitations/good_life.yaml (after Nate Soares). 46 tests. Next: the TDlive mode itself.
- **2026-12-04 — session 9b (branch `recitation`).** Michael: the shape should be a 3D guitar with the headstock as
  the bloom, and attacks (ASR) should give birth to the words. Chose the Loog Mini (his "Db guitar", 3 strings
  G B E, real proportions): breaths climb the 3 strings over the body then up the neck; the headstock blooms in the
  played colours. scripts/proto_guitar.py (perspective camera following the words, text warped onto the guitar,
  attack / sustain / release of one syllable with the string vibrating). Audio engine designed (attack detector +
  envelope follower; Syllable / Word), not built yet. 47 tests.
- **2026-12-04 — session 9c (branch `recitation`).** Michael meant the TEXT shaped like a guitar: shape
  `calligram` (now the default): the lines fill the Loog's outline (waisted body of two elliptical bouts, stretched
  across; neck; soundhole as negative space), fitted to the largest font size, words breaking between syllables;
  the headstock is a colour wheel gaining a wedge per syllable; flow down (reads as a poem) or up. A lone syllable
  may overhang the faint outline by 15% (strict fitting left the body sparse). scripts/proto_calligram.py. 48 tests.
- **2026-12-04 — session 9d (branch `recitation`).** Recitation mode built in TouchDesigner (Mode = Recitation):
  tools/attacks.py (attack detector + envelope, tested on synthetic plucks / slides / noise), modules/recitation
  (engine, data Script TOP, draw.frag over two Text TOPs), window row (RECITATION VIEW ONE-ATTACK FLOW SENSITIVITY
  TEXT), pedal nudge in this mode, Rehearse/Record restart the text, take title = the recitation. 30 fps. Tested
  with fake attacks, then Michael's own playing drove it live. Michael's computer is on the `recitation` branch.
  Text TOP spec tables: x, y = the left end of the baseline in pixels from the bottom.
- **2026-12-04 — session 9e (branch `recitation`).** Michael: ~10% of words "stuck", "were gone" missing, the
  inset and the title collided with the calligram. Cause of the first two: the Reciter's breath resync (it rolled
  back to a phrase start after a pause inside a phrase -> a word re-spoken; and jumped to the end after a pause
  before the last 2 syllables -> "were gone." never born). Now forward only, over one missed syllable, never past
  the end, and skipped syllables are filled in (Reciter.filled). In Recitation (take info mode, or the window's
  mode for the preview) the export puts the title in the clear area left of the neck (size cut to fit) and the inset
  right of it (`recitation.free_areas`, `exportgraph.inset_box`); the preview takes the inset rectangle from Python.
- **2026-12-04 — session 9f (branch `recitation`).** Double births (3-5%, Sensitivity didn't help): a second
  high-frequency transient 70-120 ms after the pick (the nylon string snapping back, a buzz). attacks.py now
  re-arms only after the click's energy falls to 30% of its peak, needs a new attack to lift the level 1.25x over
  what's ringing, and guards 110 ms (REPEAT GUARD: Short / Normal / Long / Longest). Synthetic: snaps up to ~2/3 of
  the pick's strength ignored at any delay; 8ths at 160/200/240 bpm all counted.
- **2026-12-04 — session 9g (branch `recitation`).** Michael's idea: suggest the rhythm, colla voce. Recitation
  files take `rhythm:` in his notation (w h q e s . r ~ |) + `meter`; Reciter Guided mode: tempo from recent gaps
  (rubato OK), early attacks (< 40% of the expected gap) are doubles, a gap fitting two notes catches up one,
  rests/fermatas free; word mode inside the Reciter. RHYTHM button (Guided / Free). In TouchDesigner: 36 test
  attacks (9 doubles, drifting tempo, a held fermata) -> exactly the 27 syllables. 62 tests. Note: the device
  bridge reset mid-pull once; a pull needs delete permission again after a reset.
- **2026-12-04 — session 9h (branch `recitation`).** Michael: let the selected tempo inform the quarter note.
  Reciter `tempo` anchor: the beat starts at 60/TEMPO and only follows playing within Rubato x of it (Tight 1.3 /
  Normal 1.6 / Loose 2.2, visuals/recitation › Rubato); a recitation's `tempo:` (120 for "A Good Life") sets TEMPO
  when it's chosen; TEMPO changes while playing re-anchor without a restart. Doubles on the very first notes (before
  any tempo was learned) now caught; a 2.5 s unnotated hold no longer derails the beat. TD run: 37 attacks incl.
  early doubles, drifting tempo -> exactly 27 syllables. 65 tests.
- **2026-12-09 — session 10 (branch `heroes`, from main 101c503 = release 08-good-life).** Heroes mode planned
  (project doc heroes/HEROES.md): a hero's portrait outline lit by attractors or Calabi-Yau surfaces (Hanson's
  z1^n + z2^n = 1, n mapped to key roles, tension turns the projection). Added: charts/voyage.yaml (Kenny Barron,
  Michael's changes and nodes, home F minor, 250 bpm, `hero: kenny_barron`; schema gains `hero`), heroes/
  (kenny_barron.yaml: Tore Sætre's Oslo 2018 photo, CC BY-SA 4.0), tools/heroes.py (check, match by composer),
  docs/HEROES.md (sourcing rules: photos only in git-ignored heroes/images/; permission > public domain (Gottlieb,
  LoC) > CC BY / BY-SA; credit every post; share-alike carries over). Michael downloads the photo himself. 69 tests.

### 2026-12-09 (session 10, cont.) Heroes: portrait committed, outline + attractor light prototype
- Michael's pick: Tore Sætre's "Kenny Barron Oslo Jazzfestival 2018 (221007)" (CC BY-SA 4.0), moved to
  heroes/images/kenny_barron.jpg and **committed**: photos are part of the code base when their licence allows sharing
  (PD / CC0 / CC BY / CC BY-SA); .gitignore keeps heroes/images/* out by default with per-file exceptions, and
  tests/test_heroes.py refuses a committed photo without a credited, shareable licence.
- tools/portrait.py: silhouette (threshold just above the stage-black background, so the dark suit counts), 900
  ordered contour points + 1600 inner-edge points (ear, eye, beard, lapel, hands), crop (0,0,0.66,1) drops the piano.
- tools/hero_light.py: look 1 offline. A de Jong orbit around every outline point; energy widens the orbits (crisp
  line when quiet, filaments when loud); tinted with the key colour (F = beet). Renders go to out/ (ignored).
- Next: Calabi-Yau look (Hanson n by key relationship), then the TD mode (HERO / LOOK buttons, energy from audio).
- Fix: saving warned "Can't pickle <class 'harmony.Chord'>" for /project1/visuals/galaxy. The galaxy and recitation
  runtime caches were in COMP storage (pickled into the .toe); after a module reload the stored Chord objects belonged
  to the old class. They now live in an in-memory module (`tdlive_runtime`); build_live.py unstores the old keys.
- tools/calabi_yau.py: look 2 offline. Hanson's z1^n + z2^n = 1 cross-sections; n by the key's role (same roles as
  the galaxy's attractors): home 5, major-third cohort 3, minor-third cohort 4, near 2, far 6 (Voyage visits all
  five: F, Db, D, Eb, E). A chain of surfaces ~0.035 apart along the silhouette, the inner features (ear, eye,
  beard, lapel, hands) a fine line in the key's hue; tension turns the projection angle and tilts them.
- Heroes mode is in the rig (MODE = Heroes; scripts/build_heroes.py, modules/heroes/, tools/hero_scene.py): HERO,
  LOOK (Attractors / Calabi-Yau), MORPH (on the chord .. 4 bars; Michael wanted both), PHOTO CREDIT. Energy from the
  Analysis level (fast up, slow down), tension smoothed, colour = the local key's palette colour, blending with the
  morph. Fits 16:9 and 9:16. Runs at half resolution by default (~10 ms a frame in numpy).
- Michael's redirect: the shape now floats OVER the portrait instead of being glued to the outline. Portrait layer =
  his edges, simple, Lines (silhouette + inner edges) or Points (EDGES button). Shape layer = one large attractor or
  Calabi-Yau (key role, morphing), drawn as continuous curves. Melody: every note (pitch follower, spelled like
  the galaxy's whisp) sends a comet through the shape in its palette colour; register picks where it starts,
  loudness how bright and how long. Pars: Shapesize, Shapealpha, Portraitalpha, Clarity.
- TDlive window: searchable dropdowns (modules/show/picker.py). Every button with 3+ options opens a list above
  it: type to filter (substring), Up/Down + Enter or click, Esc / click elsewhere closes. Two-option buttons still
  flip. Show keys (Space, R, H, pedal) are ignored while a list is open. Keys via show/picker_keys (Keyboard In
  DAT) + picker_keyexec. Tested from a script (10 charts -> "vo" -> Voyage); not yet seen on screen.
- "Symbiosis" (Michael): the melody percolates into the portrait. Each note also runs a comet around the
  silhouette (same colour; register picks where), and the portrait's lines take the colour of any comet passing near
  them (draw.frag, notes blurred = notes_near). MELODY IN PORTRAIT button: Off / Low / Normal / High / Max (par Seep).
- Crackling in takes (Michael, 16:46): not the computer (CPU ~8 %, GPU ~4 %). Heroes mode costs ~14 ms of the 33 ms
  frame (~7 ms numpy scene, ~8 ms building + uploading the Script TOP image); with Heroes off TD runs 30 fps at
  ~14 ms a frame, with it on frames average ~33.8 ms (max ~40), and the take's HAP + mp3 encode pushes it over,
  so audio arrives in uneven chunks (saw a 2-frame, 2940-sample audio slice). Done: credit text no longer redraws
  every frame, glow blurs a quarter-size copy, one RGBA8 texture a frame instead of two float ones, portrait
  uploaded only on change. Not enough on its own. Proper fix: draw Heroes on the GPU (instanced points / lines via
  a Render TOP, no per-frame Script TOP image).
- Michael: the crackle was only in Record + Heroes, and it cleaned up after the perf changes. Release requested:
  docs/releases/live-09-heroes.md (suggested tag 09-heroes, like his 08-good-life). heroes merges into main
  (fast-forward) after his saved .toe is committed.
- **2026-12-11.** Notation (three circles) glitched (Michael, up-tempo Eb rhythm changes): whole frames came out
  blank about one in three, same input every frame. Cause: draw.frag (shared with the galaxy) reads `uLayer`,
  which notation never assigned (a warning since 2026-11-25); an unassigned uniform is undefined on the GPU, and
  after Heroes added its own uniforms it started landing on garbage. Fix: build_notation.py assigns uLayer = 0.
  Measured after: 67 frames, none blank. No other GLSL TOP has an unassigned uniform.
- **2026-12-11.** Crackle in the first 7-17 s of every take (Michael). Measured on his two morning takes (~50-200
  clicks/s at first, fading out) and an A/B of real takes to a scratch folder: restarting the audio input at the
  count-in (kick_audio, added 2026-11-30 against input stalls) caused it; the Focusrite needs seconds to settle
  while the click keeps its output open on the same ASIO device. Without the restart: clean. Fix: no restart at the
  start of a take; still restarted right after each take (idle) and by the watchdog if the input freezes.
