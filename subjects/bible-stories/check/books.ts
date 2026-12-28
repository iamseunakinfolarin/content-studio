/** The 66 books in canonical order, with their permanent three-letter codes. */
export interface BookInfo {
  code: string;
  name: string;
  testament: "OT" | "NT";
  sortOrder: number;
}

const OT: [string, string][] = [
  ["GEN", "Genesis"], ["EXO", "Exodus"], ["LEV", "Leviticus"], ["NUM", "Numbers"],
  ["DEU", "Deuteronomy"], ["JOS", "Joshua"], ["JDG", "Judges"], ["RUT", "Ruth"],
  ["1SA", "1 Samuel"], ["2SA", "2 Samuel"], ["1KI", "1 Kings"], ["2KI", "2 Kings"],
  ["1CH", "1 Chronicles"], ["2CH", "2 Chronicles"], ["EZR", "Ezra"], ["NEH", "Nehemiah"],
  ["EST", "Esther"], ["JOB", "Job"], ["PSA", "Psalms"], ["PRO", "Proverbs"],
  ["ECC", "Ecclesiastes"], ["SNG", "Song of Solomon"], ["ISA", "Isaiah"], ["JER", "Jeremiah"],
  ["LAM", "Lamentations"], ["EZK", "Ezekiel"], ["DAN", "Daniel"], ["HOS", "Hosea"],
  ["JOL", "Joel"], ["AMO", "Amos"], ["OBA", "Obadiah"], ["JON", "Jonah"], ["MIC", "Micah"],
  ["NAM", "Nahum"], ["HAB", "Habakkuk"], ["ZEP", "Zephaniah"], ["HAG", "Haggai"],
  ["ZEC", "Zechariah"], ["MAL", "Malachi"],
];
const NT: [string, string][] = [
  ["MAT", "Matthew"], ["MRK", "Mark"], ["LUK", "Luke"], ["JHN", "John"], ["ACT", "Acts"],
  ["ROM", "Romans"], ["1CO", "1 Corinthians"], ["2CO", "2 Corinthians"], ["GAL", "Galatians"],
  ["EPH", "Ephesians"], ["PHP", "Philippians"], ["COL", "Colossians"],
  ["1TH", "1 Thessalonians"], ["2TH", "2 Thessalonians"], ["1TI", "1 Timothy"],
  ["2TI", "2 Timothy"], ["TIT", "Titus"], ["PHM", "Philemon"], ["HEB", "Hebrews"],
  ["JAS", "James"], ["1PE", "1 Peter"], ["2PE", "2 Peter"], ["1JN", "1 John"],
  ["2JN", "2 John"], ["3JN", "3 John"], ["JUD", "Jude"], ["REV", "Revelation"],
];

export const BOOKS: BookInfo[] = [
  ...OT.map(([code, name]) => ({ code, name, testament: "OT" as const })),
  ...NT.map(([code, name]) => ({ code, name, testament: "NT" as const })),
].map((b, i) => ({ ...b, sortOrder: i + 1 }));

const byName = new Map(BOOKS.map((b) => [b.name, b]));
const byCode = new Map(BOOKS.map((b) => [b.code, b]));

export function bookByName(name: string): BookInfo {
  const info = byName.get(name);
  if (!info) throw new Error(`Unknown book name: ${name}`);
  return info;
}

export function bookByCode(code: string): BookInfo {
  const info = byCode.get(code);
  if (!info) throw new Error(`Unknown book code: ${code}`);
  return info;
}
