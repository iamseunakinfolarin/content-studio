import { existsSync, readFileSync } from "node:fs";
import { bookByName } from "./books.js";
import { loadBible, type LoadedBible } from "./bible-source.js";

export interface Quotation {
  ref: string;
  quoted_text: string;
}

interface Variant {
  episode: string;
  ref: string;
  quoted_text: string;
  reason: string;
}

const VARIANTS_FILE = "subjects/bible-stories/scripture-variants.json";

/**
 * Quotation marks are typography, not wording: a quotation lifted out of a
 * verse opens and closes differently from the verse it came from, and
 * straight and curly marks are the same mark. A quotation may also begin
 * mid-sentence (so its first letter may be capitalised) and stop mid-sentence
 * (so its last mark may differ). Everything else must match: every word and
 * every comma, in order.
 */
function comparable(s: string): string {
  return s.replace(/[“”‘’"']/g, "").replace(/\s+/g, " ").trim();
}

export function matches(verseText: string, quotation: string): boolean {
  const hay = comparable(verseText);
  const needle = comparable(quotation).replace(/[.,;:!?]$/, "");
  if (needle === "") return false;
  const lowerHay = hay.toLowerCase();
  const lowerNeedle = needle.toLowerCase();
  for (let i = lowerHay.indexOf(lowerNeedle); i !== -1; i = lowerHay.indexOf(lowerNeedle, i + 1)) {
    // Only the first letter may differ in case.
    if (hay.slice(i + 1, i + needle.length) === needle.slice(1)) return true;
  }
  return false;
}

function parseRef(ref: string) {
  const m = /^(.+?)\s+(\d+):(\d+)(?:-(\d+))?$/.exec(ref);
  if (!m) throw new Error(`Cannot read Scripture reference: ${ref}`);
  return {
    book: bookByName(m[1]),
    chapter: Number(m[2]),
    verseStart: Number(m[3]),
    verseEnd: Number(m[4] ?? m[3]),
  };
}

/** The text of a verse or verse range, as imported. */
export function passageText(bible: LoadedBible, ref: string): string {
  const { book, chapter, verseStart, verseEnd } = parseRef(ref);
  const verses = bible.books
    .find((b) => b.code === book.code)!
    .verses.filter((v) => v.chapter === chapter && v.verse >= verseStart && v.verse <= verseEnd);
  if (verses.length !== verseEnd - verseStart + 1) throw new Error(`${ref} is not in the World English Bible`);
  return verses.map((v) => v.text).join(" ");
}

export function loadVariants(): Variant[] {
  if (!existsSync(VARIANTS_FILE)) return [];
  return JSON.parse(readFileSync(VARIANTS_FILE, "utf8")).variants as Variant[];
}

/**
 * Check each quotation against the imported text. Returns one message per
 * quotation that neither matches nor is a recorded, deliberate difference.
 */
export function checkScriptureQuotes(
  episodeSlug: string,
  quotations: Quotation[],
  bible: LoadedBible = loadBible(),
  variants: Variant[] = loadVariants()
): string[] {
  const problems: string[] = [];
  for (const q of quotations) {
    const actual = passageText(bible, q.ref);
    if (matches(actual, q.quoted_text)) continue;
    const recorded = variants.some(
      (v) => v.episode === episodeSlug && v.ref === q.ref && v.quoted_text === q.quoted_text
    );
    if (recorded) continue;
    problems.push(`${q.ref}\n  quoted: ${q.quoted_text}\n  text:   ${actual}`);
  }
  return problems;
}
