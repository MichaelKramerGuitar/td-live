# Heroes: portraits, where they come from, how to credit them

Heroes mode lights the outline of a tune's hero (by default the chart's composer) as the tune is played. This page
is the how-to for adding a hero. (Not legal advice: for anything paid or high-profile, ask for permission.)

## The rules

1. **Photos never go in the public repo.** They live in `heroes/images/` on your computer (git-ignored, like
   Takes). The repo holds only `heroes/<id>.yaml`: where the photo came from, its licence and the credit line.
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
2. Download the original yourself into `C:\Users\micha\code\TDlive\heroes\images\<id>.jpg`.
3. Write `heroes/<id>.yaml` (copy `heroes/kenny_barron.yaml`): name, aliases (as the composer is written in charts),
   `portrait: heroes/images/<id>.jpg`, `source` (page, author, date, licence, licence URL, any requests),
   `credit` (the line for captions), `outline` (`edges`, or `alpha` for a cut-out PNG), optional `crop`.
4. Charts pick their hero by `hero: <id>`, or automatically when the composer matches a name / alias.
   `tools/heroes.py` checks the files (`tests/test_heroes.py`).

## Kenny Barron (the first hero, for "Voyage")

- Photo: **"Kenny Barron Oslo Jazzfestival 2018 (233151).jpg"** by **Tore Sætre**, Kenny Barron at Victoria
  Teater, Oslo Jazzfestival, 13 August 2018. 900 x 600, 209 KB. **CC BY-SA 4.0.**
  https://commons.wikimedia.org/wiki/File:Kenny_Barron_Oslo_Jazzfestival_2018_(233151).jpg
- The photographer asks reusers to email him (the address is on the Commons page) to say which photo they use and
  how: worth doing, it's a nice gesture.
- Credit line: *Portrait after a photo by Tore Sætre (Wikimedia Commons), CC BY-SA 4.0. This visual: CC BY-SA 4.0.*
- Alternative: the Commons photo by Brianmcmillen used on his Wikipedia article (CC BY-SA 3.0).
- To do (Michael): download the original from the page above into `heroes/images/kenny_barron.jpg`.
