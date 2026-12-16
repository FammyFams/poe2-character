// Daily exchange rates for past leagues from GGG's public hourly Currency Exchange feed
// (web.poecdn.com/api/currency-exchange/poe2/<unix hour>). poe.ninja only keeps the last two leagues;
// GGG's feed goes back to Dawn of the Hunt (April 2025), so this gives the forecasts five past leagues.
//
// For each league it finds the launch hour (first hour the league trades), then samples SAMPLE hours per
// league day for DAYS days and sums the traded volumes: rate = sum(base volume) / sum(other volume).
// Hardcore versions come in the same hourly files and are kept too.
//
//   node currency/fetch-cx-daily.mjs            (resumes; read-only, one request at a time, 1.2 s apart, stops on 429)
//
// Output: currency/data/cx-daily.json =
//   { source, sampleOffsetsHours, leagues: { "<league>": { start, days: { "<day>": { n, p: { "<other>|<base>": [volOther, volBase] } } } } } }
// Ids are the last part of GGG's metadata path, lower case (currencyaddmodtorare = Exalted, currencymodvalues = Divine,
// currencyrerollrare = Chaos), the same as fetch-cx.mjs.
import { existsSync, readFileSync, writeFileSync, renameSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const LEAGUES = [
  { name: 'Dawn of the Hunt', guess: '2025-04-04T20:00:00Z' },
  { name: 'Rise of the Abyssal', guess: '2025-08-29T20:00:00Z' },
  { name: 'Fate of the Vaal', guess: '2025-12-12T20:00:00Z' },
  { name: 'Runes of Aldur', guess: '2026-05-29T20:00:00Z' },
  { name: 'Forbidden Rites', guess: '2026-09-04T20:00:00Z' },
];
const DAYS = 60;
const OFFSETS = [3, 9, 15, 21]; // hours into each league day
const BASES = new Set(['currencyaddmodtorare', 'currencymodvalues', 'currencyrerollrare']);
const UA = 'poe2-market-notes/0.1 (personal, read-only)';
const here = dirname(fileURLToPath(import.meta.url));
// Optional: league names as arguments fetch only those, into data/cx-daily.<slug>.json, so leagues can run in
// parallel; `node fetch-cx-daily.mjs --merge` then folds every part file into cx-daily.json.
const only = process.argv.slice(2).filter(a => a !== '--merge');
const slug = s => s.toLowerCase().replace(/[^a-z0-9]+/g, '-');
const file = join(here, 'data', only.length ? `cx-daily.${slug(only[0])}.json` : 'cx-daily.json');
if (process.argv.includes('--merge')) {
  const { readdirSync } = await import('node:fs');
  const main = join(here, 'data', 'cx-daily.json');
  const all = existsSync(main) ? JSON.parse(readFileSync(main, 'utf8')) : null;
  for (const f of readdirSync(join(here, 'data')).filter(f => /^cx-daily\..+\.json$/.test(f))) {
    const part = JSON.parse(readFileSync(join(here, 'data', f), 'utf8'));
    for (const [lg, v] of Object.entries(part.leagues)) {
      const have = all.leagues[lg];
      if (!have || Object.keys(v.days).length >= Object.keys(have.days).length) all.leagues[lg] = v;
    }
  }
  writeFileSync(main + '.tmp', JSON.stringify(all)); renameSync(main + '.tmp', main);
  console.log(Object.entries(all.leagues).map(([l, v]) => `${l}: ${Object.keys(v.days).length} days`).join('\n'));
  writeLite(all);
  process.exit(0);
}
if (process.argv.includes('--lite')) { writeLite(JSON.parse(readFileSync(join(here, 'data', 'cx-daily.json'), 'utf8'))); process.exit(0); }

// cx-daily-lite.json (committed, read by the site): softcore leagues only; Divine/Chaos/Exalted cross rates plus
// every item priced in Exalted that traded on 40+ days in 4+ leagues; volumes rounded to 4 significant digits.
function writeLite(all) {
  const EXA = 'currencyaddmodtorare', bases = ['currencyaddmodtorare', 'currencymodvalues', 'currencyrerollrare'];
  const soft = Object.keys(all.leagues).filter(l => !l.startsWith('HC '));
  const count = {};
  for (const l of soft) {
    const seen = {};
    for (const row of Object.values(all.leagues[l].days)) for (const k of Object.keys(row.p)) if (k.endsWith('|' + EXA)) seen[k] = (seen[k] || 0) + 1;
    for (const [k, n] of Object.entries(seen)) if (n >= 40) count[k] = (count[k] || 0) + 1;
  }
  const keep = k => { const [a, b] = k.split('|'); return (bases.includes(a) && bases.includes(b)) || count[k] >= 4; };
  const r4 = v => +v.toPrecision(4);
  const lite = { source: all.source, sampleOffsetsHours: all.sampleOffsetsHours, leagues: {} };
  for (const l of soft) {
    const days = {};
    for (const [d, row] of Object.entries(all.leagues[l].days))
      days[d] = { n: row.n, p: Object.fromEntries(Object.entries(row.p).filter(([k]) => keep(k)).map(([k, v]) => [k, v.map(r4)])) };
    lite.leagues[l] = { start: all.leagues[l].start, days };
  }
  const out = join(here, 'data', 'cx-daily-lite.json');
  writeFileSync(out, JSON.stringify(lite));
  console.log(`cx-daily-lite.json: ${soft.length} leagues, ${(JSON.stringify(lite).length / 1e6).toFixed(1)} MB`);
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const id = (path) => path.split('/').pop().toLowerCase();
const data = existsSync(file) ? JSON.parse(readFileSync(file, 'utf8'))
  : { source: 'https://web.poecdn.com/api/currency-exchange/poe2/<unix hour>', sampleOffsetsHours: OFFSETS, leagues: {} };
function save() {
  writeFileSync(file + '.tmp', JSON.stringify(data));
  for (let i = 0; ; i++) { try { renameSync(file + '.tmp', file); return; } catch (e) { if (i >= 20) throw e; }
  }
}
let requests = 0;
async function hour(h) {
  for (let tries = 0; tries < 3; tries++) {
    try {
      const res = await fetch(`https://web.poecdn.com/api/currency-exchange/poe2/${h}`, { headers: { 'User-Agent': UA } });
      requests++;
      await sleep(1200);
      if (res.status === 429) { console.warn('HTTP 429: stopping, keeping what we have'); save(); process.exit(2); }
      if (!res.ok) return null;
      return await res.json();
    } catch (e) { console.warn(`  ${h}: ${e.message}, retrying`); await sleep(5000); }
  }
  return null;
}
const trades = (j, league) => !!j?.markets?.some((m) => m.league === league);

async function launch(league, guess) {
  let lo = Math.floor(Date.parse(guess) / 1000 / 3600) * 3600 - 10 * 86400; // before launch
  let hi = lo + 20 * 86400; // after launch
  if (trades(await hour(lo), league)) throw new Error(`${league} already trading at ${new Date(lo * 1000).toISOString()}`);
  if (!trades(await hour(hi), league)) throw new Error(`${league} not trading at ${new Date(hi * 1000).toISOString()}`);
  while (hi - lo > 3600) {
    const mid = lo + Math.floor((hi - lo) / 7200) * 3600;
    if (trades(await hour(mid), league)) hi = mid; else lo = mid;
  }
  return hi;
}

for (const { name, guess } of LEAGUES.filter(l => !only.length || only.includes(l.name))) {
  for (const lg of [name, 'HC ' + name]) data.leagues[lg] ??= { start: null, days: {} };
  const L = data.leagues[name];
  if (!L.start) {
    const h = await launch(name, guess);
    L.start = data.leagues['HC ' + name].start = new Date(h * 1000).toISOString();
    console.log(`${name}: first traded hour ${L.start}`);
    save();
  }
  const start = Date.parse(L.start) / 1000;
  for (let d = 1; d <= DAYS; d++) {
    if (L.days[d]?.n === OFFSETS.length) continue;
    const acc = { [name]: {}, ['HC ' + name]: {} };
    let n = 0;
    // The day's sample hours are fetched together (4 requests at once), then the usual pause.
    const hours = OFFSETS.map(off => start + (d - 1) * 86400 + off * 3600).filter(h => h <= Date.now() / 1000 - 3600);
    for (const j of await Promise.all(hours.map(hour))) {
      if (!j) continue;
      n++;
      for (const m of j.markets) {
        const p = acc[m.league];
        if (!p) continue;
        const [a, b] = m.market_pair.map(id);
        let other, base, po, pb;
        if (BASES.has(b)) { other = a; base = b; po = m.market_pair[0]; pb = m.market_pair[1]; }
        else if (BASES.has(a)) { other = b; base = a; po = m.market_pair[1]; pb = m.market_pair[0]; }
        else continue;
        const vo = +m.volume_traded[po] || 0, vb = +m.volume_traded[pb] || 0;
        if (!vo || !vb) continue;
        const key = `${other}|${base}`;
        const v = (p[key] ??= [0, 0]);
        v[0] += vo; v[1] += vb;
      }
    }
    for (const lg of [name, 'HC ' + name]) data.leagues[lg].days[d] = { n, p: acc[lg] };
    save();
    const dv = acc[name]['currencymodvalues|currencyaddmodtorare'];
    console.log(`${name} day ${d}: ${n} hours, ${Object.keys(acc[name]).length} pairs${dv ? `, ${(dv[1] / dv[0]).toFixed(1)} ex/div` : ''} (${requests} requests)`);
  }
}
console.log(`done, ${requests} requests`);
