// Time-of-day statistics from GGG's hourly Currency Exchange feed (data/cx-*.json, made by fetch-cx.mjs).
//   node timing-stats.mjs            -> data/timing-stats.json (+ a readable table on stdout)
//
// Method (all in log prices, so % moves add up and up/down moves are symmetric):
//  1. Hourly price = executed volume-weighted rate: exalted traded / units traded. Hours with fewer than MIN_UNITS units
//     or MIN_EX exalted traded are treated as missing (one tiny fill is not a price).
//  2. Trend = centred 25-hour rolling median of log price; needs >= 18 of the 25 hours. Residual e = 100 * (log p - trend),
//     i.e. % above or below the trend. This strips the league-wide drift (exalted inflation) from the time-of-day effect.
//  3. Pacific clock: past leagues ran in PDT (UTC-7), the current one in PST (UTC-8). League days 2-14 only (day 1 is chaos).
//  4. Hour profile: mean, median and standard error of e per Pacific hour.
//  5. The user's rule, buy 08-10 and sell 20-23 the same day: per-day return as (a) raw % in exalted, (b) raw % in divines,
//     (c) detrended (residual difference). One-sample t-test and two-sided sign test across days.
//  6. Out of sample: choose the best buy hour and sell hour (same day, sell after buy, or overnight to the next morning) on
//     one league, then measure that exact rule on the other league. Only a rule that holds out of sample counts.
//  7. Cost: Roll's spread estimate from the residuals, s = 2 * sqrt(-cov(de_t, de_t-1)) (0 when the covariance is positive).
//     A round trip pays about s. Net edge = out-of-sample mean - s.
import { readFileSync, writeFileSync, existsSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const here = join(dirname(fileURLToPath(import.meta.url)), 'data');
const MIN_UNITS = 3, MIN_EX = 20;
const LEAGUES = [
  { slug: 'forbidden-rites', name: 'Forbidden Rites', tz: -7 },
  { slug: 'runes-of-aldur', name: 'Runes of Aldur', tz: -7 },
  { slug: 'conquerors-of-wraeclast', name: 'Conquerors of Wraeclast', tz: -8 },
];
const EX = 'currencyaddmodtorare', DIV = 'currencymodvalues';

// names: explicit table (tiered orbs share one icon file, so icons can't name them); checked against in-game readings
const names = JSON.parse(readFileSync(join(here, 'cx-names.json'), 'utf8'));

const mean = (a) => a.reduce((s, x) => s + x, 0) / a.length;
const sd = (a) => { const m = mean(a); return Math.sqrt(a.reduce((s, x) => s + (x - m) ** 2, 0) / (a.length - 1)); };
const median = (a) => { const b = [...a].sort((x, y) => x - y), m = b.length >> 1; return b.length % 2 ? b[m] : (b[m - 1] + b[m]) / 2; };
// Student t two-sided p-value (regularized incomplete beta via continued fraction)
function betacf(a, b, x) { let qab = a + b, qap = a + 1, qam = a - 1, c = 1, d = 1 - qab * x / qap; d = 1 / (Math.abs(d) < 1e-30 ? 1e-30 : d); let h = d;
  for (let m = 1; m <= 200; m++) { const m2 = 2 * m; let aa = m * (b - m) * x / ((qam + m2) * (a + m2)); d = 1 + aa * d; d = 1 / (Math.abs(d) < 1e-30 ? 1e-30 : d); c = 1 + aa / c; c = Math.abs(c) < 1e-30 ? 1e-30 : c; h *= d * c;
    aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2)); d = 1 + aa * d; d = 1 / (Math.abs(d) < 1e-30 ? 1e-30 : d); c = 1 + aa / c; c = Math.abs(c) < 1e-30 ? 1e-30 : c; const del = d * c; h *= del; if (Math.abs(del - 1) < 3e-12) break; } return h; }
function lgamma(z) { const g = [676.5203681218851, -1259.1392167224028, 771.32342877765313, -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7];
  if (z < 0.5) return Math.log(Math.PI / Math.sin(Math.PI * z)) - lgamma(1 - z); z -= 1; let x = 0.99999999999980993; for (let i = 0; i < 8; i++) x += g[i] / (z + i + 1); const t = z + 7.5; return 0.5 * Math.log(2 * Math.PI) + (z + 0.5) * Math.log(t) - t + Math.log(x); }
function ibeta(x, a, b) { if (x <= 0) return 0; if (x >= 1) return 1; const bt = Math.exp(lgamma(a + b) - lgamma(a) - lgamma(b) + a * Math.log(x) + b * Math.log(1 - x));
  return x < (a + 1) / (a + b + 2) ? bt * betacf(a, b, x) / a : 1 - bt * betacf(b, a, 1 - x) / b; }
const tP = (t, df) => ibeta(df / (df + t * t), df / 2, 0.5);
function signP(k, n) { let p = 0; const lo = Math.min(k, n - k); for (let i = 0; i <= lo; i++) p += Math.exp(lgamma(n + 1) - lgamma(i + 1) - lgamma(n - i + 1) - n * Math.LN2); return Math.min(1, 2 * p); }
function test(xs) { const n = xs.length; if (n < 3) return { n, mean: null, median: null, t: null, p: null, up: null, signP: null };
  const m = mean(xs), s = sd(xs), t = s > 0 ? m / (s / Math.sqrt(n)) : 0, up = xs.filter((x) => x > 0).length;
  return { n, mean: +m.toFixed(2), median: +median(xs).toFixed(2), t: +t.toFixed(2), p: +tP(t, n - 1).toFixed(4), up, signP: +signP(up, n).toFixed(4) }; }

const cache = {};
function load(league) { const file = join(here, `cx-${league.slug}.json`); if (!existsSync(file)) return null; return (cache[league.slug] ??= JSON.parse(readFileSync(file, 'utf8'))); }
function series(league, cur) {
  const d = load(league); if (!d) return null;
  const big = d.hours.find((x) => Object.keys(x.p).length > 100);
  const t0local = new Date(((big ?? d.hours[0]).h + league.tz * 3600) * 1000); t0local.setUTCHours(0, 0, 0, 0);
  const rows = d.hours.map((x) => {
    const q = x.p[`${cur}|${EX}`], dv = x.p[`${DIV}|${EX}`];
    const ex = q && q[0] >= MIN_UNITS && q[1] >= MIN_EX ? q[1] / q[0] : null;
    const divEx = dv && dv[0] >= MIN_UNITS ? dv[1] / dv[0] : null;
    const local = new Date((x.h + league.tz * 3600) * 1000);
    return { h: x.h, ex, div: ex && divEx ? ex / divEx : null, vol: q ? q[0] : 0, volEx: q ? q[1] : 0,
      hour: local.getUTCHours(), day: Math.floor((local - t0local) / 86400000) + 1, date: local.toISOString().slice(0, 10) };
  });
  // centred trend and residual (in %)
  rows.forEach((r, i) => {
    if (r.ex == null) return;
    const win = rows.slice(Math.max(0, i - 12), i + 13).filter((y) => y.ex != null).map((y) => Math.log(y.ex));
    if (i < 12 || i + 12 >= rows.length || win.length < 18) return;
    r.e = 100 * (Math.log(r.ex) - median(win));
  });
  return rows;
}

function roll(rows) { const de = []; for (let i = 1; i < rows.length; i++) if (rows[i].e != null && rows[i - 1].e != null && rows[i].h - rows[i - 1].h === 3600) de.push(rows[i].e - rows[i - 1].e);
  if (de.length < 20) return null; let c = 0; for (let i = 1; i < de.length; i++) c += (de[i] - mean(de)) * (de[i - 1] - mean(de)); c /= de.length - 2;
  return c < 0 ? +(2 * Math.sqrt(-c)).toFixed(2) : 0; }

// per-day value at an hour window (mean of available hours)
const at = (dayRows, hours, f) => { const v = dayRows.filter((r) => hours.includes(r.hour)).map(f).filter((x) => x != null); return v.length ? mean(v) : null; };
function byDay(rows) { const m = new Map(); for (const r of rows) if (r.day >= 2 && r.day <= 14) { if (!m.has(r.date)) m.set(r.date, []); m.get(r.date).push(r); } return m; }

function rule(rows, buy, sell, overnight) {
  const days = [...byDay(rows).entries()];
  const raw = [], inDiv = [], det = [];
  days.forEach(([date, rs], i) => {
    const sellRows = overnight ? days[i + 1]?.[1] : rs; if (!sellRows) return;
    const b = at(rs, buy, (r) => r.ex), s = at(sellRows, sell, (r) => r.ex);
    const bd = at(rs, buy, (r) => r.div), sd2 = at(sellRows, sell, (r) => r.div);
    const be = at(rs, buy, (r) => r.e), se = at(sellRows, sell, (r) => r.e);
    if (b && s) raw.push(100 * Math.log(s / b));
    if (bd && sd2) inDiv.push(100 * Math.log(sd2 / bd));
    if (be != null && se != null) det.push(se - be);
  });
  return { raw: test(raw), inDivines: test(inDiv), detrended: test(det) };
}

function bestRule(rows) {
  // all (buy, sell) pairs of single hours; same day when sell > buy, overnight (next day) when sell < buy
  const days = [...byDay(rows).entries()]; let best = null;
  for (let b = 0; b < 24; b++) for (let s = 0; s < 24; s++) { if (s === b) continue; const overnight = s < b;
    const xs = []; days.forEach(([, rs], i) => { const sr = overnight ? days[i + 1]?.[1] : rs; if (!sr) return;
      const be = at(rs, [b], (r) => r.e), se = at(sr, [s], (r) => r.e); if (be != null && se != null) xs.push(se - be); });
    if (xs.length < 6) continue; const m = mean(xs); if (!best || m > best.mean) best = { buy: b, sell: s, overnight, mean: m }; }
  return best;
}

const out = { generatedAt: new Date().toISOString(), method: 'see header of currency/timing-stats.mjs', minUnits: MIN_UNITS, minEx: MIN_EX, currencies: [] };
const candidates = new Set();
for (const lg of LEAGUES.slice(0, 2)) { const d = load(lg); if (!d) continue; const vol = {};
  for (const x of d.hours) for (const [k, v] of Object.entries(x.p)) if (k.endsWith('|' + EX)) vol[k.split('|')[0]] = (vol[k.split('|')[0]] || 0) + v[1];
  Object.entries(vol).sort((a, b) => b[1] - a[1]).slice(0, 40).forEach(([k]) => candidates.add(k)); }
candidates.add(DIV);

for (const cur of candidates) {
  const per = {};
  for (const lg of LEAGUES) {
    const rows = cur === DIV ? series(lg, DIV) : series(lg, cur); if (!rows) continue;
    const used = rows.filter((r) => r.e != null && r.day >= 2 && r.day <= 14);
    if (used.length < 48) { per[lg.name] = null; continue; }
    const profile = Array.from({ length: 24 }, (_, h) => { const xs = used.filter((r) => r.hour === h).map((r) => r.e);
      return xs.length >= 3 ? { mean: +mean(xs).toFixed(2), median: +median(xs).toFixed(2), se: +(sd(xs) / Math.sqrt(xs.length)).toFixed(2), n: xs.length } : null; });
    const vol = Array(24).fill(0); rows.filter((r) => r.day >= 2 && r.day <= 14).forEach((r) => { vol[r.hour] += r.volEx; });
    const tot = vol.reduce((a, b) => a + b, 0);
    per[lg.name] = { rows, profile, volumeShare: vol.map((v) => +(100 * v / (tot || 1)).toFixed(1)), spread: roll(rows),
      userRule: rule(rows, [8, 9], [20, 21, 22], false), best: bestRule(rows), hoursUsed: used.length };
  }
  const [A, B] = [per['Forbidden Rites'], per['Runes of Aldur']];
  if (!A || !B || !A.best || !B.best) continue;
  // out of sample: rule picked on one league, measured on the other
  const oos = [[A, B, 'Forbidden Rites', 'Runes of Aldur'], [B, A, 'Runes of Aldur', 'Forbidden Rites']].map(([pick, check, pn, cn]) => ({
    pickedOn: pn, testedOn: cn, buy: pick.best.buy, sell: pick.best.sell, overnight: pick.best.overnight, inSampleMean: +pick.best.mean.toFixed(2),
    outOfSample: rule(check.rows, [pick.best.buy], [pick.best.sell], pick.best.overnight).detrended }));
  const spread = [A.spread, B.spread].filter((x) => x != null);
  const cost = spread.length ? +mean(spread).toFixed(2) : null;
  const holds = oos.every((o) => o.outOfSample.mean != null && o.outOfSample.mean > 0 && o.outOfSample.p != null && o.outOfSample.p < 0.05);
  const net = oos.map((o) => o.outOfSample.mean == null || cost == null ? null : +(o.outOfSample.mean - cost).toFixed(2));
  const info = names[cur] || { id: null, name: null };
  out.currencies.push({ cur: info.id, meta: cur, name: info.name || cur, named: !!info.name,
    leagues: Object.fromEntries(Object.entries(per).filter(([, v]) => v).map(([k, v]) => [k, { profile: v.profile, volumeShare: v.volumeShare, spreadPct: v.spread, userRule: v.userRule, best: v.best && { ...v.best, mean: +v.best.mean.toFixed(2) }, hoursUsed: v.hoursUsed }])),
    outOfSample: oos, roundTripCostPct: cost, netEdgePct: net, holdsOutOfSample: holds,
    verdict: holds && net.every((x) => x > 0) ? 'real edge after costs' : holds ? 'real pattern, smaller than the trading cost' : 'no reliable time-of-day edge' });
}
out.currencies.sort((a, b) => (b.holdsOutOfSample - a.holdsOutOfSample) || a.name.localeCompare(b.name));
writeFileSync(join(here, 'timing-stats.json'), JSON.stringify(out));

const f1 = (x) => x == null ? '   -  ' : (x >= 0 ? '+' : '') + x.toFixed(1);
console.log('currency                         | user rule 8-9am -> 8-10pm (detrended mean %, p, up/n)  FR | RoA     | best rule out-of-sample (FR->RoA, RoA->FR)              | cost | verdict');
for (const c of out.currencies.filter((c) => c.named)) {
  const u = ['Forbidden Rites', 'Runes of Aldur'].map((l) => { const r = c.leagues[l]?.userRule.detrended; return r ? `${f1(r.mean)} p${r.p} ${r.up}/${r.n}` : '-'; }).join(' | ');
  const o = c.outOfSample.map((x) => `${x.buy}h->${x.sell}h${x.overnight ? '+1' : ''} ${f1(x.outOfSample.mean)} p${x.outOfSample.p}`).join(', ');
  console.log(`${c.name.slice(0, 32).padEnd(32)} | ${u.padEnd(52)} | ${o.padEnd(55)} | ${String(c.roundTripCostPct).padStart(4)} | ${c.verdict}`);
}
