// Bring finished episodes down to this computer.
//
//   npm run episodes:download                 everything not yet here
//   npm run episodes:download -- --no-sources only what the app needs (skip stills, clips, voice lines, music)
//   npm run episodes:download -- --only 007   only episodes whose label contains "007"
//   npm run episodes:download -- --from <dir> read the zips from a folder instead of the internet
//
// Reads library/archive.json, downloads each zip, checks it against its recorded
// checksum, and unpacks it into library/<subject>/<series>/episode-NN/.
// Zips made in bible-shorts-app hold paths that begin content/series/; those are
// placed under library/bible-stories/. Safe to run again: it skips
// what is already here. Needs no keys.
import { createHash } from 'node:crypto';
import { createReadStream, createWriteStream, existsSync, mkdirSync, readFileSync, rmSync, symlinkSync, writeFileSync, copyFileSync, lstatSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { Readable } from 'node:stream';
import { pipeline } from 'node:stream/promises';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const args = process.argv.slice(2);
const flag = (name) => args.includes(name);
const value = (name) => (args.includes(name) ? args[args.indexOf(name) + 1] : undefined);
const only = value('--only');
const from = value('--from');
const library = join(root, 'library');
const statePath = join(library, '.downloaded.json');
mkdirSync(join(library, '.tmp'), { recursive: true });
const state = existsSync(statePath) ? JSON.parse(readFileSync(statePath, 'utf8')) : {};
const archive = JSON.parse(readFileSync(join(root, 'library', 'archive.json'), 'utf8'));
const mb = (n) => `${(n / 1048576).toFixed(0)} MB`;

async function sha256(path) {
  const hash = createHash('sha256');
  await pipeline(createReadStream(path), hash);
  return hash.digest('hex');
}

async function fetchZip(zip) {
  const tmp = join(library, '.tmp', zip.file);
  if (from) {
    copyFileSync(join(resolve(from), zip.file), tmp);
  } else {
    const res = await fetch(zip.url);
    if (!res.ok || !res.body) throw new Error(`download failed with status ${res.status}`);
    await pipeline(Readable.fromWeb(res.body), createWriteStream(tmp));
  }
  const got = await sha256(tmp);
  if (got !== zip.sha256) {
    rmSync(tmp);
    throw new Error('the file does not match its checksum; nothing was unpacked');
  }
  const out = join(library, '.tmp', 'unpacked');
  rmSync(out, { recursive: true, force: true });
  execFileSync('unzip', ['-o', '-q', tmp, '-d', out]);
  const old = join(out, 'content', 'series');
  if (existsSync(old)) {
    mkdirSync(join(library, 'bible-stories'), { recursive: true });
    execFileSync('cp', ['-R', old + '/.', join(library, 'bible-stories')]);
  } else {
    execFileSync('cp', ['-R', out + '/.', root]);
  }
  rmSync(out, { recursive: true, force: true });
  rmSync(tmp);
}

let done = 0, skipped = 0, failed = 0;
for (const ep of archive.episodes) {
  if (only && !ep.label.includes(only)) continue;
  const wanted = [['episode', ep.episode_zip]];
  if (!flag('--no-sources')) wanted.push(['sources', ep.sources_zip]);
  for (const [kind, zip] of wanted) {
    if (!zip || !zip.url) continue;
    if (state[zip.sha256]) { skipped++; continue; }
    process.stdout.write(`${ep.label}  ${kind}  ${mb(zip.bytes)} ... `);
    try {
      await fetchZip(zip);
      state[zip.sha256] = { label: ep.label, kind, at: new Date().toISOString() };
      writeFileSync(statePath, JSON.stringify(state, null, 1));
      console.log('ok');
      done++;
    } catch (err) {
      console.log(`FAILED: ${err.cause?.code ?? err.message}`);
      failed++;
    }
  }
}
console.log(`\nDownloaded ${done}, already here ${skipped}, failed ${failed}. Episodes are in ${relative(process.cwd(), library) || 'library'}/`);
if (failed) process.exit(1);
