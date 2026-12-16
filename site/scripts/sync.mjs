// Runs before every build and dev start (npm "prebuild"/"predev").
// The coach reports and the build sheet are made by their own tools (coach/analyze.ps1, build-sheet/build.py), so they
// are copied into public/ unchanged. The currency data the pages read at build time is copied into src/data/.
import { cpSync, existsSync, mkdirSync, readdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const site = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const repo = resolve(site, '..');
const pub = join(site, 'public');

function copyDir(from, to, filter = () => true) {
  if (!existsSync(from)) { console.warn(`sync: ${from} not found, skipped`); return; }
  rmSync(to, { recursive: true, force: true });
  cpSync(from, to, { recursive: true, filter: (src) => statSync(src).isDirectory() || filter(src) });
}

copyDir(join(repo, 'reports'), join(pub, 'reports'));
copyDir(join(repo, 'build-sheet'), join(pub, 'build-sheet'), (f) => !/\.(py|pyc)$/.test(f));
copyDir(join(repo, 'wiki-data', 'icons'), join(pub, 'wiki-data', 'icons'));

// latest.html keeps its old address: it forwards to the newest report
// This standalone Node process parses the PC's local timestamps in Pacific time,
// including daylight saving time, even when the Actions runner uses UTC.
process.env.TZ = 'America/Los_Angeles';
const pattern = /^(.+)-(\d{4}-\d{2}-\d{2})_(\d{2})(\d{2})\.html$/;
const reports = existsSync(join(repo, 'reports'))
  ? readdirSync(join(repo, 'reports')).filter((f) => pattern.test(f))
      .sort((a, b) => b.slice(-20).localeCompare(a.slice(-20))) : [];
if (reports[0]) {
  writeFileSync(join(pub, 'latest.html'),
    `<!DOCTYPE html><meta charset="utf-8"><title>Latest coach report</title><meta http-equiv="refresh" content="0; url=reports/${reports[0]}"><a href="reports/${reports[0]}">Latest coach report</a>`);
}

const data = join(site, 'src', 'data');
mkdirSync(data, { recursive: true });
const strategies = join(repo, 'currency', 'strategies');
for (const file of readdirSync(strategies)) {
  if (file.endsWith('.md')) cpSync(join(strategies, file), join(data, file));
}
for (const f of ['readings.json', 'static.json', 'history.json']) {
  const from = join(repo, 'currency', 'data', f);
  if (existsSync(from)) cpSync(from, join(data, f));
  else if (f === 'readings.json') writeFileSync(join(data, f), '[]');
  else throw new Error(`sync: currency/data/${f} is missing; the currency page needs it`);
}
// Timing is an additive analysis: collectors can arrive independently, so a missing
// feed must leave the page quietly empty rather than stop Pages from building.
for (const f of ['timing.json', 'timing-stats.json', 'cx-names.json', 'ninja-history.json', 'ninja-overview.json', 'cx-conquerors-of-wraeclast.json', 'cx-daily-lite.json']) {
  const from = join(repo, 'currency', 'data', f);
  if (existsSync(from)) cpSync(from, join(data, f));
  else {
    console.warn(`sync: currency/data/${f} not found; timing page will omit it`);
    writeFileSync(join(data, f), f === 'timing.json' ? '{}' : '{}');
  }
}
const timingNote = join(strategies, 'timing.md');
if (existsSync(timingNote)) cpSync(timingNote, join(data, 'timing.md'));
else {
  console.warn('sync: currency/strategies/timing.md not found; timing prose omitted');
  writeFileSync(join(data, 'timing.md'), '');
}
writeFileSync(join(data, 'reports.json'), JSON.stringify(reports));

const readJson = (file) => JSON.parse(readFileSync(file, 'utf8').replace(/^\uFEFF/, ''));
const sheet = join(repo, 'build-sheet', 'character.json');
const character = existsSync(sheet) ? readJson(sheet) : {};
const [, who, date, hour, minute] = reports[0]?.match(pattern) ?? [];
const report = date ? new Date(`${date}T${hour}:${minute}`).toISOString() : null;
const captured = [character.captured, character.updated, character.updatedAt]
  .filter((value) => typeof value === 'string')
  .map((value) => Date.parse(value.replace(' ', 'T')))
  .find(Number.isFinite);
const newest = readJson(join(data, 'readings.json')).reduce((latest, { t }) => {
  const time = Date.parse(t);
  return time > latest ? time : latest;
}, -Infinity);
const meta = {
  report,
  currency: Number.isFinite(newest) ? new Date(newest).toISOString() : null,
  build: captured == null ? report : new Date(captured).toISOString(),
  name: character.name ?? who,
  level: character.level,
  skill: character.skill_bar?.find((entry) => entry.main)?.skill,
  ascendancy: character.ascendancy,
};
const metaFile = join(data, 'meta.json');
const serialized = JSON.stringify(meta, null, 2);
if (!existsSync(metaFile) || readFileSync(metaFile, 'utf8') !== serialized) {
  writeFileSync(metaFile, serialized);
}
console.log(`sync: ${reports.length} reports, build sheet, icons and currency data copied`);
