// Bring finished episodes from the library's store down to this computer.
//
//   npm run episodes:download                  everything not yet here
//   npm run episodes:download -- --app <name>  only what that app may take (the rule every app's pull follows)
//   npm run episodes:download -- --no-layers   only the finished episode, not the layers
//   npm run episodes:download -- --only 007    only episodes whose label contains "007"
//   npm run episodes:download -- --from <dir>  read the zips from a folder instead of the internet
//
// Reads library/index.json, downloads each package, checks it against its recorded
// checksum, and unpacks it into library/<subject>/<series>/episode-NN/. Held episodes
// are skipped. Safe to run again: it skips what is already here. Needs no keys.
// This is also the model for an app's own pull command. Format: docs/formats.md.
import { createHash } from 'node:crypto';
import { createReadStream, createWriteStream, existsSync, mkdirSync, readFileSync, rmSync, writeFileSync, copyFileSync } from 'node:fs';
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
const app = value('--app');
const library = join(root, 'library');
const statePath = join(library, '.downloaded.json');
mkdirSync(join(library, '.tmp'), { recursive: true });
const state = existsSync(statePath) ? JSON.parse(readFileSync(statePath, 'utf8')) : {};
const index = JSON.parse(readFileSync(join(library, 'index.json'), 'utf8'));
if (index.version !== 1) throw new Error('this command reads version 1 of the index');
const mb = (n) => `${(n / 1048576).toFixed(0)} MB`;

async function sha256(path) {
  const hash = createHash('sha256');
  await pipeline(createReadStream(path), hash);
  return hash.digest('hex');
}

async function fetchPackage(ep, pkg) {
  const tmp = join(library, '.tmp', pkg.file);
  if (from) {
    copyFileSync(join(resolve(from), pkg.file), tmp);
  } else {
    if (!pkg.where.url) throw new Error(`store "${pkg.where.store}" gives no address this command can fetch`);
    const res = await fetch(pkg.where.url);
    if (!res.ok || !res.body) throw new Error(`download failed with status ${res.status}`);
    await pipeline(Readable.fromWeb(res.body), createWriteStream(tmp));
  }
  const got = await sha256(tmp);
  if (got !== pkg.sha256) {
    rmSync(tmp);
    throw new Error('the file does not match its checksum; nothing was unpacked');
  }
  // Every path in a package begins with its "root". Whatever is under it goes into the episode's folder.
  const out = join(library, '.tmp', 'unpacked');
  rmSync(out, { recursive: true, force: true });
  execFileSync('unzip', ['-o', '-q', tmp, '-d', out]);
  const inside = join(out, pkg.root);
  if (!existsSync(inside)) throw new Error(`the package has no folder "${pkg.root}"`);
  const dest = join(library, ep.subject, ep.series, `episode-${String(ep.episode).padStart(2, '0')}`);
  mkdirSync(dest, { recursive: true });
  for (const name of ['series.json']) {
    if (existsSync(join(inside, name))) { copyFileSync(join(inside, name), join(dest, '..', name)); rmSync(join(inside, name)); }
  }
  execFileSync('cp', ['-R', inside + '/.', dest]);
  rmSync(out, { recursive: true, force: true });
  rmSync(tmp);
}

let done = 0, skipped = 0, failed = 0, refused = 0;
for (const ep of index.episodes) {
  if (only && !ep.label.includes(only)) continue;
  if (app && !ep.apps.includes(app)) { refused++; continue; }
  if (ep.status !== 'ready') { console.log(`${ep.label}  ${ep.status}, not fetched`); continue; }
  for (const pkg of ep.packages) {
    if (flag('--no-layers') && pkg.kind !== 'episode') continue;
    if (state[pkg.sha256]) { skipped++; continue; }
    process.stdout.write(`${ep.label}  ${pkg.kind}  ${mb(pkg.bytes)} ... `);
    try {
      await fetchPackage(ep, pkg);
      state[pkg.sha256] = { label: ep.label, kind: pkg.kind, at: new Date().toISOString() };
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
if (app) console.log(`Entries "${app}" may not take: ${refused}`);
if (failed) process.exit(1);
