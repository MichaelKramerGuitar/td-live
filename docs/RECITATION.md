# Recitation mode (in progress, branch `recitation`)

The guitar speaks a text, syllable by syllable: each attack reveals the next syllable on screen, coloured by the
note that spoke it. After Victor Wooten's story (JEN 2017) of the Flecktones dropping the rhythm of the Pledge of
Allegiance into the middle of a tune, made solo and made visible. Uses: set openers and closers, and an
"interject" move inside any tune.

## Recitations (`recitations/<id>.yaml`)

```yaml
text:      Living a good life is to strive to fill the world with all that human stuff that wouldn't be there if we were gone.
syllables: LIV-ing a GOOD LIFE | is to STRIVE | to FILL the WORLD | with ALL that HU-man STUFF | that WOULD-n't be THERE | if WE were GONE
```

`-` splits syllables, a space splits words, `|` is a breath, UPPERCASE is a stressed syllable (as you say it).
`text` keeps the spelling shown on screen. `tools/recitation.py` parses and checks files; `propose(text)` drafts the
notation (pyphen + the CMU pronouncing dictionary, function words unstressed) for you to correct by ear. A file also
carries `author`, `source` and `cohort` (where the text sits among your ideas).

## Following the guitar (Attack mode, `Reciter`)

One syllable per attack, with forgiveness for a live instrument:
- attacks closer than 70 ms count once (double triggers);
- a breath (a gap over 0.6 s) re-aligns to a phrase start when within 2 syllables of one (a missed or an extra
  attack at the end of a phrase is absorbed);
- nudge forward / back from a key or the pedal.

## The shape: grow

A stem grows up the middle; each breath is a leaf-line on alternate sides, tilted up and away from the stem and
always read left to right; the last breath crowns the stem, and when the last syllable is spoken a flower opens
with a petal in the colour of every note played. Stressed syllables are bold and sprout a leaf in their note's
colour. The rows space themselves to fill the frame (tall for 9:16, wide for 16:9).

![grow, offline prototype](img/recitation_good_life_sheet.png)

*Offline prototype (`scripts/proto_recitation.py`): after the 1st, 3rd and 5th breaths, finished, and a rehearsal
view with the text still to come shown faintly. Fake attacks, palette colours.*

## Next

1. The TDlive mode: Mode = Recitation, a Recitation menu like Chart, attacks from the existing note onsets, the
   plant drawn live (GPU text + stem + leaves), Reveal / Rehearsal (ghost text) views.
2. Interject: a key / the pedal drops the recitation over any mode's visuals, then hands back.
3. More shapes (concrete poetry per text), more modes (Accent: stressed syllables only), the two slips of paper as a
   two-voice recitation (low strings / high strings).
