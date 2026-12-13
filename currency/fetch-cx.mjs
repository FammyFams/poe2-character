// Hourly in-game Currency Exchange history from GGG's public feed (web.poecdn.com/api/currency-exchange/poe2/<hour>).
// Each hour lists, per league and currency pair, how much of each side was traded, the stock range and the ratio range.
// We keep only the pairs priced in Exalted, Divine or Chaos for one league, as a compact file:
//   currency/data/cx-<slug>.json = { league, source, hours: [ { h: <unix hour>, p: { "<other>|<base>": [volOther, volBase, lowStockOther, highStockOther, lowStockBase, highStockBase] } } ] }
// Rate = volBase / volOther (base currency per 1 other). Ids are the last part of GGG's metadata path, lower case.
//
//   node fetch-cx.mjs "Conquerors of Wraeclast" 2026-12-11            (from that UTC date to now, resumes where it stopped)
//   node fetch-cx.mjs "Forbidden Rites" 2026-09-04 14                  (14 days from that date)
// Read-only, one request at a time, 1.2 s apart; stops on HTTP 429.
import { existsSync, readFileSync, writeFileSync, renameSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const [league, startDate, days] = process.argv.slice(2);
if (!league || !startDate) { console.error('usage: node fetch-cx.mjs "<league>" <YYYY-MM-DD> [days]'); process.exit(1); }
const here = dirname(fileURLToPath(import.meta.url));
const slug = league.toLowerCase().replace(/[^a-z0-9]+/g, '-');
const file = join(here, 'data', `cx-${slug}${process.env.CX_PART ? '.' + process.env.CX_PART : ''}.json`);
const BASES = new Set(['currencyaddmodtorare', 'currencymodvalues', 'currencyrerollrare']); // exalted, divine, chaos
const UA = 'poe2-market-notes/0.1 (personal, read-only)';
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
// Windows can hold the file for a moment (antivirus, editors): retry the swap instead of crashing.
async function save(file, data) {
  writeFileSync(file + '.tmp', JSON.stringify(data));
  for (let i = 0; ; i++) { try { renameSync(file + '.tmp', file); return; } catch (e) { if (i >= 20) throw e; await sleep(500); } }
}

const start = Math.floor(Date.parse(startDate + 'T00:00:00Z') / 1000);
const end = days ? start + Number(days) * 86400 : Math.floor(Date.now() / 1000 / 3600) * 3600;
const data = existsSync(file) ? JSON.parse(readFileSync(file, 'utf8'))
  : { league, source: 'https://web.poecdn.com/api/currency-exchange/poe2/<unix hour>', hours: [] };
const have = new Set(data.hours.map((x) => x.h));
const id = (path) => path.split('/').pop().toLowerCase();

let fetched = 0;
for (let h = start; h < end; h += 3600) {
  if (have.has(h)) continue;
  if (h > Date.now() / 1000 - 3600) break; // the current hour is not finished yet
  let res;
  for (let tries = 0; tries < 3; tries++) {
    try { res = await fetch(`https://web.poecdn.com/api/currency-exchange/poe2/${h}`, { headers: { 'User-Agent': UA } }); break; }
    catch (e) { console.warn(`  ${h}: ${e.message}, retrying`); await sleep(5000); }
  }
  if (!res) { console.warn('network down, stopping'); break; }
  if (res.status === 429) { console.warn('HTTP 429: stopping, keeping what we have'); break; }
  if (!res.ok) { console.warn(`  ${h}: HTTP ${res.status}, skipped`); await sleep(1200); continue; }
  const j = await res.json();
  const p = {};
  for (const m of j.markets) {
    if (m.league !== league) continue;
    const [a, b] = m.market_pair.map(id);
    const [pa, pb] = m.market_pair;
    let other, base, po, pbase;
    if (BASES.has(b)) { other = a; base = b; po = pa; pbase = pb; }
    else if (BASES.has(a)) { other = b; base = a; po = pb; pbase = pa; }
    else continue;
    const vo = m.volume_traded[po], vb = m.volume_traded[pbase];
    if (!vo && !vb) continue;
    p[`${other}|${base}`] = [vo, vb, m.lowest_stock[po], m.highest_stock[po], m.lowest_stock[pbase], m.highest_stock[pbase]];
  }
  data.hours.push({ h, p });
  fetched++;
  if (fetched % 12 === 0) {
    data.hours.sort((x, y) => x.h - y.h);
    await save(file, data);
    console.log(`${league}: ${new Date(h * 1000).toISOString().slice(0, 13)}Z, ${Object.keys(p).length} pairs`);
  }
  await sleep(1200);
}
data.hours.sort((x, y) => x.h - y.h);
data.fetched = new Date().toISOString();
await save(file, data);
console.log(`saved ${file}: ${data.hours.length} hours (${fetched} new)`);
