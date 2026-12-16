// Pure functions shared by Astro, the interactive League Clock and the holdout tests.
// Daily observations use one-based league days. Never compress missing dates.
import { valid, median, move, level } from './models/helpers.mjs';
import * as astra from './models/astra.mjs';
import * as opus from './models/opus.mjs';
import * as neon from './models/neon.mjs';

export { median };
export const MODELS = [astra, opus, neon];
export const MODEL_KEYS = MODELS.map(m => m.meta.key);

export function daily(history, origin) {
  return (history || []).map(p => ({
    day: 1 + Math.round((Date.parse(p.timestamp) - origin) / 86400000),
    rate: Number(p.rate)
  })).filter(p => p.day >= 1 && Number.isFinite(p.rate) && p.rate > 0).sort((a,b) => a.day-b.day);
}

const toArray = points => { const a = []; for (const p of points || []) a[p.day] = p.rate; return a; };
// Past leagues moved more than 10x in 60 days (Forbidden Rites: 47 -> 690 Ex per Divine), so the cap is wide.
export const CAP = 10;
const LIMIT = Math.log(CAP);

// series[0] = this league; past = other leagues' daily points (defaults to series.slice(1)).
// Returns [{day, low, high, <model key>...}] from day d (the anchor) to end, or [] when there is too little data.
export function project(series, end, anchor, day, past = series.slice(1), models = MODELS) {
  const current = toArray(series[0]);
  const d = current.length - 1;
  const P = anchor ?? current[d];
  if (d < 4 || d >= end || d !== day || !valid(P)) return [];
  for (let t = Math.max(1, d - 5); t <= d; t++) if (!valid(current[t])) return [];
  // A past league counts if it has prices around the anchor day.
  const pastArrays = past.map(toArray).filter(a => valid(level(a, d - 2, d)) && valid(level(a, d - 5, d - 3)));
  if (pastArrays.length < 2) return [];
  const start = { day: d, low: P, high: P };
  for (const m of models) start[m.meta.key] = P;
  const points = [start];
  for (let t = d + 1; t <= end; t++) {
    const live = pastArrays.filter(a => valid(level(a, t - 2, t)));
    if (live.length < 2) break;
    const scenarios = live.map(a => Math.max(-LIMIT, Math.min(LIMIT, move(a, d, t))));
    const point = { day: t, low: P * Math.exp(Math.min(...scenarios)), high: P * Math.exp(Math.max(...scenarios)), n: live.length };
    const ctx = { current, past: pastArrays, live, d, P };
    // A model that cannot give a number for a day (e.g. 0/0 on a perfectly flat history) shows the unchanged price
    // for that day instead of blanking every model's line.
    for (const m of models) {
      const v = m.forecast(ctx, t);
      point[m.meta.key] = valid(v) ? Math.max(P / CAP, Math.min(P * CAP, v)) : P;
    }
    points.push(point);
  }
  return points.length >= 3 ? points : [];
}

export const peak = (points,key) => points.slice(1).reduce((a,b) => b[key]>a[key]?b:a);
export const dateFor = (start,day) => new Date(Date.parse(start)+(day-1)*86400000)
  .toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric',timeZone:'America/Los_Angeles'});
