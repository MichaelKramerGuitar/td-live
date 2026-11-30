# live-06 — The Medium

The Fluid texture's second image: the harmony becomes the water itself, and the melody pushes against it.
Out of Michael's playing notes on live-05: the harmony nodes as black holes moving through the tune, the melody
"coming off" them like Hawking radiation.

## What's new

- **Medium** (Harmony Galaxy › TEXTURE = Fluid › MEDIUM = Harmony; Off = live-05 as it was).
  - **The black hole** is the current chord's root, gliding to the next root at each change: thick water, a slow
    swirl, a dark core with a bright ring, the ink bent a little around it.
  - **Hawking radiation:** each note radiates ink in its colour off the horizon, strongest on the side where you
    are. Chord tones radiate softly, tensions more, outside notes most; the ring flares.
  - **Your note over the chord** moves the water differently: a chord tone gives a smooth, wide push; a tension
    (9, 11, 13: in the chord-scale, not the chord) spins a swirl, alternating direction note by note; an outside
    note pops and leaves an air pocket.
  - **Air pockets:** clear bubbles with bright rims that push the ink aside, thin out as they spread, and last
    longer in thick water.
  - **Thickness:** the water is thick in the harmony's wells and inside the hole.
  - **Pressure:** tension. The further the tune is from home, the more water wells up at the local key and drains
    home; cadences release it.
- **Window:** a MEDIUM button next to TEXTURE, and a Medium row (THICKNESS, PRESSURE, AIR POCKETS, SWIRL, HAWKING
  RADIATION, BLACK HOLE SIZE) that appears with Fluid + Harmony. Each button steps through levels (Off, Low,
  Normal, High, Max; the hole: Small to Huge). SHOW now reads Stars / Abstract.
- **Solar** (Miles Davis): the standard 12-bar changes in C minor, with a first harmonic reading (three ii-V's
  falling by whole steps, F -> Eb -> Db, then a minor ii-V home). New chord quality: minor-major 7 (C-maj7).
- **Sturdier fluid:** guards so an invalid number can never black out the simulation (found and fixed the same
  day: an undefined power of a negative number inside the horizon).

## Performance

~30 fps with the Medium on.

## Sources

Stable fluids after Jos Stam, "Stable Fluids" (SIGGRAPH 1999), vorticity confinement after Fedkiw, Stam &
Jensen (2001), implemented from the papers. Harmonic world after Dan Tepfer, *Tonal Harmony in 3D*. The images
(the creek bed, the medium, Hawking radiation) are Michael's.

## Next

Ideas on the table: several holes (each chord tone a smaller one), the swirl's direction following gestural
function (subV vs V), the water surface and smoke looks, draping the fluid over the 3D landscape, and the
palette pass.
