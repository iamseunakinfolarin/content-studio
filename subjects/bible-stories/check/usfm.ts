/**
 * A small USFM reader for the World English Bible files from eBible.org.
 *
 * It keeps: verse text, where paragraphs and poetry lines begin, and Psalm
 * titles (\d). It drops: footnotes, cross-references, word-level study tags,
 * and editorial headings (book titles, introductions, speaker labels).
 * It never rewrites a word of the text.
 */

export interface ParsedVerse {
  chapter: number;
  verse: number;
  text: string;
  /**
   * A title that stands before the verse and is not part of it: a Psalm
   * superscription ("A Psalm by David.") or a Psalm 119 letter ("BETH").
   */
  title: string | null;
  /** True when the verse opens a new paragraph or poetry stanza line. */
  paragraphStart: boolean;
  /** The verse as the source prints it, labels included, whitespace removed. Verification only. */
  check: string;
}

export interface ParsedBook {
  code: string;
  verses: ParsedVerse[];
  chapterCount: number;
  /**
   * Everything the source prints in each chapter, in order, with whitespace
   * removed: verse text, titles and speaker labels. Used only to verify the
   * parse against a second copy of the text.
   */
  chapterStream: Map<number, string>;
}

/** Markers whose whole line is editorial and is skipped. */
const SKIP_LINE = /^\\(id|ide|h|toc\d|mt\d?|ms\d?|mr|is\d?|ip|ili\d?|cl|s\d?|r|rem|sts)\b/;
/** Markers that open a block of running text (prose or poetry). */
const BLOCK = /^\\(p|m|pi\d?|mi|nb|li\d?|q\d?|qm\d?|qr|qc|b|pc)\b ?/;
/** Blocks that start a new visual paragraph when a verse begins inside them. */
const NEW_PARAGRAPH = new Set(["p", "m", "pi", "mi", "li", "q", "pc", "b"]);

/** Remove notes and inline tags, leaving only the words of the text. */
export function cleanInline(s: string): string {
  return s
    .replace(/\\f .*?\\f\*/g, "")
    .replace(/\\x .*?\\x\*/g, "")
    .replace(/\\\+?w ([^|\\]*)(\|[^\\]*)?\\\+?w\*/g, "$1")
    .replace(/\\\+?[a-z]+\d?\*/g, "")
    .replace(/\\\+?(wj|wh|qs|k|bk|nd|add|tl|it|bd|sc|em|qt|pn|ord|sig)\b ?/g, "");
}

export function normalizeSpace(s: string): string {
  return s.replace(/\s+/g, " ").trim();
}

export function parseUsfmBook(source: string): ParsedBook {
  const lines = source.split(/\r?\n/);
  const idMatch = /^\\id (\S+)/.exec(lines[0] ?? "");
  if (!idMatch) throw new Error("USFM file has no \\id line");
  const code = idMatch[1];

  const verses: ParsedVerse[] = [];
  let chapter = 0;
  let current: ParsedVerse | null = null;
  let pendingParagraph = false;
  let pendingTitle: string | null = null;

  const chapterStream = new Map<number, string>();
  const record = (text: string) => {
    const squashed = cleanInline(text).replace(/\s+/g, "");
    if (chapter > 0 && squashed) chapterStream.set(chapter, (chapterStream.get(chapter) ?? "") + squashed);
  };

  let pendingLabel: string | null = null;

  const append = (text: string, startsVerse = false) => {
    // A speaker label only counts when it falls inside a verse.
    if (pendingLabel !== null && !startsVerse && current) {
      record(pendingLabel);
      current.check += cleanInline(pendingLabel).replace(/\s+/g, "");
    }
    pendingLabel = null;
    record(text);
    if (current) current.check += cleanInline(text).replace(/\s+/g, "");
    if (!current) {
      if (normalizeSpace(cleanInline(text)) !== "") {
        throw new Error(`${code} ${chapter}: text outside a verse: "${text.slice(0, 60)}"`);
      }
      return;
    }
    current.text += " " + text;
  };

  for (const raw of lines) {
    let line = raw.trimEnd();
    if (line === "") continue;

    const c = /^\\c (\d+)/.exec(line);
    if (c) {
      chapter = Number(c[1]);
      current = null;
      pendingParagraph = true;
      pendingTitle = null;
      continue;
    }
    if (SKIP_LINE.test(line)) continue;

    const d = /^\\d (.*)$/.exec(line);
    if (d) {
      pendingTitle = normalizeSpace(cleanInline(d[1]));
      record(d[1]);
      continue;
    }

    // Speaker labels in Song of Solomon ("Beloved", "Friends") are editorial
    // headings. They are checked against the second file but not stored.
    const sp = /^\\sp (.*)$/.exec(line);
    if (sp) {
      pendingLabel = sp[1];
      pendingParagraph = true;
      continue;
    }

    const block = BLOCK.exec(line);
    if (block) {
      const kind = block[1].replace(/\d+$/, "");
      // Only the first line of a poetry couplet (\q or \q1) starts a new line.
      const isContinuation = /^q[2-9]/.test(block[1]) || kind === "qm" || kind === "qr" || kind === "qc";
      if (NEW_PARAGRAPH.has(kind) && !isContinuation) pendingParagraph = true;
      line = line.slice(block[0].length);
      if (line === "") continue;
    }

    // A line may hold text, then one or more verses.
    const parts = line.split(/\\v (\d+) ?/);
    if (parts[0] !== "") append(parts[0]);
    for (let i = 1; i < parts.length; i += 2) {
      if (chapter === 0) throw new Error(`${code}: verse before any chapter`);
      current = {
        chapter,
        verse: Number(parts[i]),
        text: "",
        title: pendingTitle,
        paragraphStart: pendingParagraph,
        check: "",
      };
      pendingTitle = null;
      pendingParagraph = false;
      verses.push(current);
      append(parts[i + 1] ?? "", true);
    }
  }

  for (const v of verses) {
    v.text = normalizeSpace(cleanInline(v.text));
    if (/\\/.test(v.text)) throw new Error(`${code} ${v.chapter}:${v.verse} still has markup: ${v.text}`);
  }

  return { code, verses, chapterCount: chapter, chapterStream };
}

/**
 * Read eBible's "verse per line" file: `GEN 1:1 text`.
 * That file uses its own book abbreviations, so books are returned in file
 * order and matched to ours by position.
 */
export function parseVpl(source: string): Map<string, string>[] {
  const books: Map<string, string>[] = [];
  let lastCode = "";
  for (const line of source.split(/\r?\n/)) {
    if (line.trim() === "") continue;
    const m = /^(\S+) (\d+):(\d+) ?(.*)$/.exec(line);
    if (!m) throw new Error(`Unreadable verse-per-line row: ${line.slice(0, 60)}`);
    if (m[1] !== lastCode) {
      books.push(new Map());
      lastCode = m[1];
    }
    books[books.length - 1].set(`${m[2]}:${m[3]}`, normalizeSpace(m[4]));
  }
  return books;
}
