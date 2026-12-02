# Fonts kept out of the repository

Bybe's fonts were chosen by the project owner on 2026-12-02. All three are **free for personal
(non-commercial) use only**; a commercial or public release needs a licence from each author. Their
files are **not** in this repository (see `.gitignore`), because their licences allow no hosting or
redistribution. Without them, the text falls back to DM Sans and DM Serif Display, so nothing breaks.

| Font | Used for | Author | Download | Put the files in |
|---|---|---|---|---|
| Beach Sound | the big headings (page titles, Home's greeting, a session's concept title) | Ikiiko Type | <https://www.dafont.com/beach-sound.font> | `beach-sound/` (`BeachSound.otf`) |
| Groovello | subheadings ("Kindergarten", "Level 2", Lino's name, section titles) | Kong Font | <https://www.dafont.com/groovello.font> | `groovello/` (`Groovello PERSONAL USE ONLY!.ttf`) |
| Hornbill | the normal text | Eko Bimantara | <https://www.dafont.com/hornbill.font> | `hornbill/` (the six `HornbillTrial-*.ttf` files) |

**To set them up:** download each zip with the Download button on its page, and unzip it into the
folder named above, inside `bybe/static/fonts/`.

**Licence notes from the authors' pages:**

- Beach Sound: a demo, "ONLY for PERSONAL USE", no commercial use.
- Groovello: a free demo for non-commercial or personal use only; using its look in screenshots or
  recordings for press material needs the author's permission.
- Hornbill: personal use only; "Non-comercial use for large scale audiences is not allowed."

**Demo versions:** in Groovello and Hornbill some characters are a "personal use only" badge
instead of the character (Groovello: the digits and `. , % &`; Hornbill: `# % & * + ; < = > @ \ ^`).
The stylesheet uses each font only for the characters it really draws (`unicode-range` in
`bybe/static/css/bybe.css`); the others come from the fallback font. The licensed full versions have
every character.
