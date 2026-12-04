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

## A suggested rhythm (Guided)

A recitation can carry the rhythm it's spoken in, colla voce: the guitar's attacks are the voice, the tempo is
yours. Michael's notation for "A Good Life" (27 notes, 4/4):

```yaml
rhythm: q q q q | h q q | q q q q | q q q q | q q q q | q q q q | h h | hr h | w
meter: 4
```

`w h q e s` whole .. sixteenth, `.` dotted, `r` a rest, `~` a fermata, `|` a bar line (bars are checked against
`meter`). With RHYTHM = Guided the Reciter follows the tempo from the last few gaps (the median of gap / notated
length), so rubato, accelerando and ritardando are fine; an attack under 40% of the expected gap is a double and
ignored (however loud); a gap that fits two notes (within ~18%) and clearly not one catches up the missed one;
rests and fermatas (the half rest after "we") are free: any length, and nothing is learned or caught up across
them. Free = attacks only (the earlier behaviour). Word mode adds up the notes of each word.

## The shape: calligram (the default for "A Good Life")

The text itself is the guitar: the recitation's lines fill the outline of the Loog Mini, upright for 9:16, reading
left to right. The body's long lines part around the soundhole (a ring of empty space); the neck narrows to a word or
two per line; words break between syllables with a hyphen. The font size is the largest at which every syllable
fits. The headstock is a colour wheel with a wedge per syllable, filled in the note's colour as each one is spoken,
complete (and glowing) at the last. Three faint strings run through the words; the newest syllable's string
vibrates with the note. `flow: down` (default) reads as a poem from the headstock down ("Living a good life is to
strive to fill the world" up the neck, "...that wouldn't be there if we were gone." at the bottom of the body);
`flow: up` grows from the body toward the headstock. The outline is drawn faintly and is a body-width "loose" Loog
(stretched across so the lines are long enough to read). `loog_silhouette`, `calligram_layout`, `fit_calligram`.

![calligram, offline prototype](img/recitation_calligram_sheet.png)

*Flow up after breaths 2 and 4 (a string vibrating), up finished, down finished, and the rehearsal view.*

## The shape: guitar (3D, an alternative)

The text lies on the strings of a 3D Loog Mini (Michael's "Db guitar": mint creme, white pickguard; 3 strings
G B E, 390 mm scale, 15 frets, 3-in-line white tuners). Breath k runs along string k % 3 in section k // 3 of the
strings' length, so breaths 1-3 lie over the body and 4-6 climb the neck: the sentence travels toward the
headstock. When the last syllable lands, the headstock opens into a flower with a petal in every colour played,
and the tuners light up. The camera follows the words up the neck, then pulls back. More models later (the
Heritage 535, Michael's main box: six strings, a 335 shape). `tools/recitation.py` `guitar_layout`, `GUITARS`.

![guitar, offline prototype](img/recitation_guitar_sheet.png)

*The camera on the body after breaths 1 and 3, climbing the neck, "gone." and the bloom, the pull-back.*

## A syllable's life: attack, sustain, release

An attack gives birth to the next syllable: big and bright with a ring, its string vibrating hard. While the note
sustains it glows, a little larger, and the string keeps moving with the envelope. On release it settles into
place at its resting colour and the string goes still.

![attack, sustain, release](img/recitation_guitar_asr.png)

The audio engine for this (to build in TouchDesigner): a guitar attack detector (a jump in high-frequency energy
over a level threshold, so slides and hammer-ons don't count as new syllables, and fast 8th-note lines still do),
and an envelope follower for sustain and release. What one attack births is a setting: Syllable (default) or Word.
The page-turner pedal stays only as a manual correction.

## The shape: grow

A stem grows up the middle; each breath is a leaf-line on alternate sides, tilted up and away from the stem and
always read left to right; the last breath crowns the stem, and when the last syllable is spoken a flower opens
with a petal in the colour of every note played. Stressed syllables are bold and sprout a leaf in their note's
colour. The rows space themselves to fill the frame (tall for 9:16, wide for 16:9).

![grow, offline prototype](img/recitation_good_life_sheet.png)

*Offline prototype (`scripts/proto_recitation.py`): after the 1st, 3rd and 5th breaths, finished, and a rehearsal
view with the text still to come shown faintly. Fake attacks, palette colours.*

## In TouchDesigner (Mode = Recitation)

`visuals/recitation` (scripts/build_recitation.py): `engine` (modules/recitation/engine.py) runs each frame in this
mode: the guitar's newest audio -> `tools/attacks.py` (pick attacks: a jump in high-frequency energy against the
last ~90 ms, over a level gate, at most one per 70 ms; and the envelope: attack / sustain / release) -> the
Reciter -> each new syllable coloured by the note's pitch (op.Analysis, spelled from the chart's current chord;
fixed within 0.25 s of the attack, as the pitch arrives a little after the pick). The syllables are two Text TOPs
(Segoe UI regular, and bold at 1.3x for stressed ones) placed once per text through `spec_reg` / `spec_bold`
(left end of the baseline, pixels from the bottom; widths from `evalTextSize`). `data` (a Script TOP) packs the
state into a small float texture; `draw` (modules/recitation/draw.frag) draws the faint outline, soundhole and
strings, the colour wheel, and the words (spoken ones in their colour, the newest scaled by its envelope, a ring at
each attack; rehearsal shows the rest faintly).

Window (mode row): RECITATION (which text), VIEW (Reveal / Rehearsal / Secret), ONE ATTACK = (Syllable / Word),
FLOW (Down / Up), SENSITIVITY (Low / Normal / High / Max), TEXT (Restart). Rehearse / Record start the text from
its first syllable. The pedal: PageDown / Right = a syllable forward, PageUp / Left = back. A take's info file and
the export title use the recitation's title and author. More settings: `visuals/recitation` › Recitation (gate dB,
pitch confidence for colour, ghost / outline alpha, string vibration, brightness).

## Next

1. Tune the detector on the Loog (sensitivity, gate) and the look (mint, sizes) by eye; the 3D guitar and the plant
   as live alternatives.
2. Interject: a key / the pedal drops the recitation over any mode's visuals, then hands back.
3. More shapes (concrete poetry per text), more modes (Accent: stressed syllables only), the two slips of paper as a
   two-voice recitation (low strings / high strings).
