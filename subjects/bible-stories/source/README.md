# Bible text source

The app's Scripture text is the **World English Bible**, imported by
`npm run bible:import` from files kept in this repository.

| | |
|---|---|
| Edition | `engwebp`: World English Bible Updated, 66 books, American English, "the LORD" |
| Publisher | eBible.org |
| Source | https://ebible.org/Scriptures/engwebp_usfm.zip |
| Cross-check | https://ebible.org/Scriptures/engwebp_vpl.zip |
| Downloaded | 23 December 2026 (2020 stable text edition, last updated 2026-12-07) |
| Licence | Public domain |

## Files

| File | SHA-256 |
|---|---|
| `data/bible/engwebp_usfm.zip` (as downloaded) | `806602a6d4946fadfe2977e29a2c39d1e89dedfbdd259a61c99cfe245540da45` |
| `engwebp_vpl.txt` (inside `data/bible/engwebp_vpl.txt.gz`) | `4331867f59782c19f011577589f4e6d2f053d826eb69f30eb763e63810ceda7e` |

The second file is the text file from eBible's `engwebp_vpl.zip`, recompressed
on its own. The import refuses to run if either checksum differs.

## What is imported

- 66 books, 1,189 chapters, 31,098 verses.
- 138 titles kept apart from the verse they precede: 116 Psalm
  superscriptions ("A Psalm by David.") and the 22 Hebrew letter headings of
  Psalm 119.
- Paragraph and poetry line starts, so the reader can set the text as printed.

Five verse numbers are empty in this translation, because the verse is absent
from the Greek text it follows; its words are in a footnote. They are not
stored: Luke 17:36, Acts 8:37, Acts 15:34, Acts 24:7, Romans 16:25.

Not imported: footnotes, cross-references, word-level study tags, book
introductions, and the speaker labels in Song of Solomon.

## How it is verified

Every run parses the USFM files and compares the result with eBible's separate
verse-per-line edition of the same text: each chapter must agree character for
character (ignoring spacing), and each verse must be found whole in its verse
of the second file. Any difference stops the import.

`npm run bible:import -- --check` runs this without touching a database.

## Rules

- **The text is never edited.** "World English Bible" is a trademark of
  eBible.org; a changed text may not carry the name.
- **Verse ids never change.** The import only adds and updates rows, matched
  by translation, book, chapter and verse. Highlights and saves point at them.
- **Only the import writes Scripture.** `content:ingest` checks every
  quotation in an episode against the imported text and refuses a mismatch.
  A deliberate difference (a line recorded from an earlier edition) must be
  listed in `content/scripture-variants.json`.

## Updating the text

1. Download the new `engwebp_usfm.zip` and `engwebp_vpl.zip`.
2. Replace the two files in `data/bible/` and the checksums and expected
   counts in `scripts/lib/bible-source.ts` and here.
3. Run `npm test`, then `npm run bible:import`. Apps refresh their kept
   chapters the next time they are online.
