# Heroes: portraits, where they come from, how to credit them

Heroes mode lights the outline of a tune's hero (by default the chart's composer) as the tune is played. This page
is the how-to for adding a hero. (Not legal advice: for anything paid or high-profile, ask for permission.)

## The rules

1. **A photo is committed only when its licence allows sharing it**: public domain, CC0, CC BY or CC BY-SA, or
   written permission that covers sharing. Then it's part of the code base (available on every machine) with its
   credit in `heroes/<id>.yaml`, and listed as an exception in `.gitignore` (`heroes/images/*` stays ignored by
   default; `tests/test_heroes.py` refuses a committed photo whose licence doesn't allow it). Anything else
   (permission for your own use only, "all rights reserved", NC / ND licences) stays local in `heroes/images/`.
2. **Use a photo you're allowed to adapt**, in this order of preference:
   - **Permission:** the photographer or the artist's management says yes (best for anything paid or prominent).
   - **Public domain:** e.g. the Library of Congress **William P. Gottlieb collection**: about 1,500 portraits of
     more than 250 jazz musicians, 1938 to the late 1940s, dedicated to the public domain on 16 February 2010
     ("rights of privacy and publicity may apply"). Great for older heroes (Monk, Bird, Dizzy, Ella, Duke...).
     Credit line: William P. Gottlieb / Ira and Leonore S. Gershwin Fund Collection, Music Division, Library of
     Congress.
   - **Creative Commons on Wikimedia Commons:** CC BY or CC BY-SA photos can be adapted. Avoid "NC" (non-commercial)
     and "ND" (no derivatives) licences, and anything without a clear licence.
3. **Credit every post** made with it: the photographer, the source, the licence. With a **share-alike** (BY-SA)
   photo, the visuals you make from it carry the same licence; say so in the credit line.
4. **A tribute, never an endorsement:** don't suggest the hero (or the photographer) endorses the post.
5. **Honour requests on the file page** (some photographers ask to be told how their photo is used).

## Adding a hero

1. Find the photo (Commons: search "<name>" and check the licence box on the file page; Gottlieb: loc.gov,
   "Jazz Photography of William P. Gottlieb").
2. Download the original yourself into `C:\Users\micha\code\TDlive\heroes\images\<id>.jpg` (if it's shareable,
   add `!heroes/images/<id>.jpg` to `.gitignore` to commit it).
3. Write `heroes/<id>.yaml` (copy `heroes/kenny_barron.yaml`): name, aliases (as the composer is written in charts),
   `portrait: heroes/images/<id>.jpg`, `source` (page, author, date, licence, licence URL, any requests),
   `credit` (the line for captions), `outline` (`edges`, or `alpha` for a cut-out PNG), optional `crop`.
4. Charts pick their hero by `hero: <id>`, or automatically when the composer matches a name / alias.
   `tools/heroes.py` checks the files (`tests/test_heroes.py`).

## Kenny Barron (the first hero, for "Voyage")

- Photo (Michael's pick, committed): **"Kenny Barron Oslo Jazzfestival 2018 (221007).jpg" by Tore Sætre**, Kenny
  Barron at the piano, Victoria Teater, Oslo Jazzfestival, 13 August 2018 (22:10:07). 900 x 600, 108 KB.
  **CC BY-SA 4.0** (confirmed in the file's own metadata: "© Tore Sætre 2018 (CC BY-SA 4.0)").
  https://commons.wikimedia.org/wiki/File:Kenny_Barron_Oslo_Jazzfestival_2018_(221007).jpg
- The photographer asks, in the file's metadata, to drop him a note saying which photo is used and how (his address
  is in the file and on the Commons page): worth doing, it's a nice gesture.
- Credit line: *Portrait after a photo by Tore Sætre (Wikimedia Commons), CC BY-SA 4.0. This visual: CC BY-SA 4.0.*
- Alternatives: the same concert's 233151 shot; the Commons photo by Brianmcmillen (CC BY-SA 3.0).

## Playing it (TDlive window, MODE = Heroes)

- **HERO**: Auto (the chart's `hero:` or its composer) or a named hero.
- **LOOK**: Attractors (every outline point carries a flowing stretch of the key role's attractor) or Calabi-Yau
  (a chain of Hanson cross-sections along the silhouette, n by key role: home 5, major-third cohort 3,
  minor-third cohort 4, near 2, far 6; tension turns the hidden dimensions into view).
- **MORPH (KEY CHANGE)**: On the chord / ½ / 1 / 2 / 4 bars: how long the shape and colour take to blend into the
  new key's.
- **PORTRAIT EDGES**: Lines or Points.
- **MELODY IN PORTRAIT**: how much your notes reach the portrait: comets around his silhouette, and his lines
  taking the colour of comets passing near them.
- **PHOTO CREDIT**: the photographer and licence, small, bottom right. Keep it on for anything you post (CC BY-SA).
- More on the heroes COMP's parameters: Response (how much the playing blooms the light), Brightness, Glow,
  Calabi-Yau inner lines, Quality (half / full resolution).
