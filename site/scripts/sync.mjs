// Runs before every build and dev start (npm "prebuild"/"predev").
// Copy the generated build sheets to public/ and market data to src/data/.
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

// Remove old copies from local builds. The original reports stay in the repo.
rmSync(join(pub, 'reports'), { recursive: true, force: true });
rmSync(join(pub, 'latest.html'), { force: true });
copyDir(join(repo, 'build-sheet'), join(pub, 'build-sheet'), (f) => !/\.(py|pyc)$/.test(f));
copyDir(join(repo, 'wiki-data', 'icons'), join(pub, 'wiki-data', 'icons'));

// Capture timestamps are Pacific time even on a UTC build runner.
process.env.TZ = 'America/Los_Angeles';

const data = join(site, 'src', 'data');
mkdirSync(data, { recursive: true });
const strategies = join(repo, 'currency', 'strategies');
for (const file of readdirSync(strategies)) {
  if (file.endsWith('.md')) cpSync(join(strategies, file), join(data, file));
}
for (const f of ['readings.json', 'static.json', 'history.json', 'selling.json', 'expenses.json']) {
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
rmSync(join(data, 'reports.json'), { force: true });

const readJson = (file) => JSON.parse(readFileSync(file, 'utf8').replace(/^\uFEFF/, ''));
const builds = [
  { file: 'stormweaver/character.json', path: 'build-sheet/stormweaver.html' },
  { file: 'titan/character.json', path: 'build-sheet/titan.html' },
  { file: 'character.json', path: 'build-sheet/' },
].map(({ file, path }) => {
  const character = readJson(join(repo, 'build-sheet', file));
  const { name, level, ascendancy, captured } = character;
  const skill = character.build ?? character.skill_bar?.find(entry => entry.main)?.skill;
  return { name, level, ascendancy, path, skill, updated: new Date(captured.replace(' ', 'T')).toISOString() };
});
const meta = { builds };
const metaFile = join(data, 'meta.json');
const serialized = JSON.stringify(meta, null, 2);
if (!existsSync(metaFile) || readFileSync(metaFile, 'utf8') !== serialized) {
  writeFileSync(metaFile, serialized);
}
console.log('sync: build sheets, icons and currency data copied');
