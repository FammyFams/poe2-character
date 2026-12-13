// Puts the measured hour-of-day numbers (data/timing-stats.json, from timing-stats.mjs) into data/timing.json:
// hourProfile is rebuilt from the statistics, and "tested" lists every buy/sell rule that was picked on one past league
// and checked on the other. The analysis prose stays as written; the numbers on the page come from the statistics.
//   node timing-merge.mjs
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = join(dirname(fileURLToPath(import.meta.url)), 'data');
const timing = JSON.parse(readFileSync(join(here, 'timing.json'), 'utf8'));
const stats = JSON.parse(readFileSync(join(here, 'timing-stats.json'), 'utf8'));
const PAST = ['Forbidden Rites', 'Runes of Aldur'], NOW = 'Conquerors of Wraeclast';
const r1 = (x) => x == null || !Number.isFinite(x) ? null : Math.round(x * 10) / 10;
const avg = (xs) => { const v = xs.filter((x) => x != null && Number.isFinite(x)); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null; };
const hh = (h) => `${((h + 11) % 12) + 1} ${h < 12 ? 'am' : 'pm'}`;

const named = stats.currencies.filter((c) => c.named && c.cur);
const namedAll = stats.currencies.filter((c) => c.named);
timing.hourProfile = named.map((c) => {
  const L = PAST.map((l) => c.leagues[l]);
  const byHourPct = Array.from({ length: 24 }, (_, h) => r1(avg(L.map((x) => x?.profile[h]?.median))));
  const byHourNow = Array.from({ length: 24 }, (_, h) => r1(c.leagues[NOW]?.profile[h]?.median ?? null));
  const volumeShareByHour = Array.from({ length: 24 }, (_, h) => r1(avg(L.map((x) => x?.volumeShare[h]))));
  const ranked = byHourPct.map((v, h) => [v, h]).filter(([v]) => v != null).sort((a, b) => a[0] - b[0]);
  const u = L.map((x) => x?.userRule);
  const wins = u.reduce((s, x) => s + (x?.raw.up ?? 0), 0), days = u.reduce((s, x) => s + (x?.raw.n ?? 0), 0);
  const tests = c.outOfSample.map((o) => `${hh(o.buy)} → ${hh(o.sell)}${o.overnight ? ' next day' : ''}: ${o.outOfSample.mean >= 0 ? '+' : ''}${r1(o.outOfSample.mean)}% on ${o.testedOn}`);
  const verdict = c.verdict === 'real edge after costs'
    ? `Held on both past leagues: ${tests.join('; ')} (trading cost about ${c.roundTripCostPct}%).`
    : c.verdict === 'real pattern, smaller than the trading cost'
      ? `A real pattern, but smaller than the trading cost (about ${c.roundTripCostPct}%).`
      : `No buy/sell hours held up on both past leagues. Typical swing between cheapest and dearest hour: ${r1(ranked.at(-1)[0] - ranked[0][0])}%.`;
  return {
    cur: c.cur, name: c.name, unit: 'exalted', byHourPct, byHourNow, volumeShareByHour,
    cheapestHours: ranked.slice(0, 2).map(([, h]) => h), dearestHours: ranked.slice(-2).reverse().map(([, h]) => h),
    swingPct: r1(ranked.at(-1)[0] - ranked[0][0]),
    morningToNight: {
      medianPct: r1(avg(u.map((x) => x?.raw.median))), wins, days,
      medianPctInDivines: c.cur === 'divine' ? null : r1(avg(u.map((x) => x?.inDivines.median))),
      detrendedPct: r1(avg(u.map((x) => x?.detrended.mean))),
      detrendedP: u.map((x) => x?.detrended.p ?? null),
    },
    verdict,
  };
}).sort((a, b) => (a.cur === 'divine' ? -1 : b.cur === 'divine' ? 1 : 0));

timing.tested = namedAll.map((c) => ({
  cur: c.cur, name: c.name, verdict: c.verdict, costPct: c.roundTripCostPct, net: c.netEdgePct,
  rules: c.outOfSample.map((o) => ({ pickedOn: o.pickedOn, testedOn: o.testedOn, buy: o.buy, sell: o.sell, overnight: o.overnight,
    mean: o.outOfSample.mean, p: o.outOfSample.p, up: o.outOfSample.up, n: o.outOfSample.n })),
  userRule: Object.fromEntries(PAST.map((l) => [l, c.leagues[l]?.userRule ?? null])),
}));
// Day-3 curves straight from poe.ninja daily history (bucket i = league day i+1), priced in divines (divine itself in exalted).
const ninja = JSON.parse(readFileSync(join(here, 'ninja-history.json'), 'utf8'));
const daily = (lg, id) => { const p = ninja.leagues[lg]?.items[id]?.pairs.find((x) => x.id === 'exalted');
  return (p?.history || []).slice().sort((a, b) => a.timestamp.localeCompare(b.timestamp)).map((x) => x.rate); };
const nowItems = ninja.leagues[NOW]?.items || {};
timing.curves = Object.entries(nowItems).map(([id, it]) => {
  const pct = (lg, to) => { const c = daily(lg, id), dv = daily(lg, 'divine'); if (!c[to] || !c[2] || !dv[to] || !dv[2]) return null;
    return r1(id === 'divine' ? 100 * (dv[to] / dv[2] - 1) : 100 * ((c[to] / dv[to]) / (c[2] / dv[2]) - 1)); };
  const d7 = Object.fromEntries(PAST.map((l) => [l, pct(l, 6)])), d14 = Object.fromEntries(PAST.map((l) => [l, pct(l, 13)]));
  const v = Object.values(d7); if (v.some((x) => x == null)) return null;
  const verdict = v.every((x) => x > 10) ? 'rises' : v.every((x) => x < -10) ? 'falls' : 'mixed';
  return { cur: id, name: it.name, unit: id === 'divine' ? 'exalted' : 'divine', pastDay3to7Pct: d7, pastDay3to14Pct: d14, verdict,
    note: id === 'divine' ? 'Exalted per divine' : 'Change in divines' };
}).filter(Boolean).sort((a, b) => ({ rises: 0, falls: 1, mixed: 2 }[a.verdict] - { rises: 0, falls: 1, mixed: 2 }[b.verdict]) ||
  (Object.values(b.pastDay3to7Pct).reduce((s, x) => s + x, 0) - Object.values(a.pastDay3to7Pct).reduce((s, x) => s + x, 0)));

// Hand-written advice (headline, do-now list, time-of-day verdict) lives in timing-advice.json so it survives reruns.
try { Object.assign(timing, JSON.parse(readFileSync(join(here, 'timing-advice.json'), 'utf8'))); } catch { /* none yet */ }

timing.statsMethod = 'Hourly executed prices from GGG\'s Currency Exchange feed; 25-hour centred median trend removed; league days 2-14; ' +
  'rules picked on one past league and tested on the other (t-test across days); trading cost from Roll\'s spread estimate.';
writeFileSync(join(here, 'timing.json'), JSON.stringify(timing, null, 2));
console.log(`timing.json: ${timing.hourProfile.length} hour profiles, ${timing.tested.filter((t) => t.verdict === 'real edge after costs').length} rules that held after costs`);
