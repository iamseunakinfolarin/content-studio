import { readFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { gunzipSync } from "node:zlib";
import { unzipSync, strFromU8 } from "fflate";
import { BOOKS } from "./books.js";
import { parseUsfmBook, parseVpl, type ParsedBook } from "./usfm.js";

/** The pinned source. See subjects/bible-stories/source/README.md. */
export const SOURCE = {
  code: "WEB",
  name: "World English Bible",
  edition: "engwebp",
  editionTitle: "World English Bible Updated (66 books, American English)",
  licence: "Public Domain",
  url: "https://ebible.org/Scriptures/engwebp_usfm.zip",
  usfmZip: "subjects/bible-stories/source/engwebp_usfm.zip",
  usfmZipSha256: "806602a6d4946fadfe2977e29a2c39d1e89dedfbdd259a61c99cfe245540da45",
  vplGz: "subjects/bible-stories/source/engwebp_vpl.txt.gz",
  vplTxtSha256: "4331867f59782c19f011577589f4e6d2f053d826eb69f30eb763e63810ceda7e",
  expected: {
    books: 66,
    chapters: 1189,
    verses: 31098,
    titles: 138,
    omitted: ["LUK 17:36", "ACT 8:37", "ACT 15:34", "ACT 24:7", "ROM 16:25"],
  },
} as const;

/** Changes whenever the source file changes; the app uses it to refresh its cache. */
export const TEXT_VERSION = SOURCE.usfmZipSha256.slice(0, 12);

function sha256(buf: Uint8Array): string {
  return createHash("sha256").update(buf).digest("hex");
}

export interface LoadedBible {
  books: ParsedBook[];
  counts: { books: number; chapters: number; verses: number; titles: number };
  /** Verse numbers the translation leaves empty; they are not stored. */
  omitted: string[];
}

/** Read, parse and verify the pinned source. Throws on any mismatch. */
export function loadBible(): LoadedBible {
  const zip = readFileSync(SOURCE.usfmZip);
  if (sha256(zip) !== SOURCE.usfmZipSha256) {
    throw new Error(`${SOURCE.usfmZip} does not match its recorded checksum`);
  }
  const vplTxt = gunzipSync(readFileSync(SOURCE.vplGz));
  if (sha256(vplTxt) !== SOURCE.vplTxtSha256) {
    throw new Error(`${SOURCE.vplGz} does not match its recorded checksum`);
  }

  const files = unzipSync(zip);
  const parsed = new Map<string, ParsedBook>();
  for (const [name, data] of Object.entries(files)) {
    if (!name.endsWith(".usfm")) continue;
    const text = strFromU8(data);
    const id = /^\\id (\S+)/.exec(text)?.[1];
    if (!id || !BOOKS.some((b) => b.code === id)) continue; // preface, glossary
    parsed.set(id, parseUsfmBook(text));
  }

  const books = BOOKS.map((b) => {
    const book = parsed.get(b.code);
    if (!book) throw new Error(`Source is missing ${b.name}`);
    return book;
  });

  // Cross-check against eBible's independent verse-per-line file. That file
  // folds titles into the neighbouring verse and spaces dashes differently,
  // so each chapter is compared as one run of text with whitespace removed:
  // every word and mark must agree, in order.
  const vplBooks = parseVpl(vplTxt.toString("utf8"));
  if (vplBooks.length !== books.length) {
    throw new Error(`Verse-per-line file has ${vplBooks.length} books, expected ${books.length}`);
  }
  const squash = (s: string) => s.replace(/\s+/g, "");
  let verses = 0;
  let titles = 0;
  const omitted: string[] = [];
  books.forEach((book, i) => {
    const vpl = vplBooks[i];
    const seen = new Set<string>();
    const theirs = new Map<number, string>();
    for (const v of book.verses) {
      const key = `${v.chapter}:${v.verse}`;
      if (seen.has(key)) throw new Error(`Duplicate verse ${book.code} ${key}`);
      seen.add(key);
      const other = vpl.get(key);
      if (other === undefined) throw new Error(`${book.code} ${key} is not in the verse-per-line file`);
      theirs.set(v.chapter, (theirs.get(v.chapter) ?? "") + squash(other));
      if (v.text === "") {
        // A verse number the translation leaves empty (its words are in a footnote).
        if (other !== "") throw new Error(`${book.code} ${key} is empty here but not in the second file`);
        omitted.push(`${book.code} ${key}`);
      } else {
        verses++;
        if (v.title) titles++;
      }
    }
    if (vpl.size !== seen.size) throw new Error(`${book.code}: verse counts differ between the two files`);
    for (const [chapter, text] of book.chapterStream) {
      if (text !== theirs.get(chapter)) throw new Error(`Text mismatch in ${book.code} ${chapter}`);
    }
    // And every stored verse must itself appear, whole, in the second file's
    // chapter, so no word can have moved between verses unnoticed.
    for (const v of book.verses) {
      const other = squash(vpl.get(`${v.chapter}:${v.verse}`) ?? "");
      if (!other.includes(v.check)) {
        throw new Error(`Text mismatch at ${book.code} ${v.chapter}:${v.verse}`);
      }
    }
    book.verses = book.verses.filter((v) => v.text !== "");
  });

  const counts = {
    books: books.length,
    chapters: books.reduce((n, b) => n + b.chapterCount, 0),
    verses,
    titles,
  };
  for (const k of Object.keys(counts) as (keyof typeof counts)[]) {
    if (counts[k] !== SOURCE.expected[k]) {
      throw new Error(`Expected ${SOURCE.expected[k]} ${k}, found ${counts[k]}`);
    }
  }
  if (omitted.join(",") !== SOURCE.expected.omitted.join(",")) {
    throw new Error(`Unexpected empty verses: ${omitted.join(", ")}`);
  }
  return { books, counts, omitted };
}
