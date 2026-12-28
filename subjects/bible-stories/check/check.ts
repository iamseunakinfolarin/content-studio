/**
 * npm run check:bible -- <episode folder>
 *
 * The Bible subject's check: every quotation in the episode must match the
 * World English Bible exactly. Reads production.json (parts with a "ref"),
 * or episode.json ("verses") when there is no production.json.
 * Costs nothing. Exits with an error when a quotation does not match.
 */
import { existsSync, readFileSync } from "node:fs";
import path from "node:path";
import { checkScriptureQuotes, type Quotation } from "./scripture-check.js";

const folder = process.argv[2];
if (!folder || !existsSync(folder)) {
  console.error("Usage: npm run check:bible -- <episode folder>");
  process.exit(1);
}
const read = (name: string) => JSON.parse(readFileSync(path.join(folder, name), "utf8"));
let slug: string;
let quotations: Quotation[];
if (existsSync(path.join(folder, "production.json"))) {
  const p = read("production.json");
  slug = p.slug;
  quotations = p.lines.flatMap((l: { parts: { text: string; ref?: string }[] }) =>
    l.parts.filter((x) => x.ref).map((x) => ({ ref: x.ref as string, quoted_text: x.text }))
  );
} else {
  const e = read("episode.json");
  slug = e.slug;
  quotations = e.verses;
}
const problems = checkScriptureQuotes(slug, quotations);
if (problems.length) {
  console.error(`${slug}: ${problems.length} of ${quotations.length} quotations do not match the World English Bible\n`);
  console.error(problems.join("\n\n"));
  process.exit(1);
}
console.log(`${slug}: ${quotations.length} quotations, all match the World English Bible.`);
