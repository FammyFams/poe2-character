// Leave-one-league-out backtest. For each past league, forecast it from days 4..55 using only its own prices up to
// the forecast day and the other past leagues as history, then compare with what happened 1, 3, 7, 14 and 30 days later.
import { project, median, MODELS } from './forecast.mjs';
import { PAST, RATES, pairSeries } from './past-leagues.mjs';

export const HORIZONS = [1, 3, 7, 14, 30];

export function holdouts(cxDaily, { pairs = RATES, leagues = PAST, models = MODELS, from = 4, to = 55, minQuote = 0 } = {}) {
  const keys = models.map(m => m.meta.key);
  const rows = [];
  for (const [item, quote] of pairs) {
    const all = Object.fromEntries(leagues.map(l => [l, pairSeries(cxDaily, l, item, quote, minQuote)]));
    for (const target of leagues) {
      const series = all[target];
      const others = leagues.filter(l => l !== target).map(l => all[l]).filter(s => s.length);
      if (series.length < 10 || others.length < 2) continue;
      const byDay = new Map(series.map(p => [p.day, p.rate]));
      for (let d = from; d <= to; d++) {
        if (!byDay.has(d)) continue;
        const observed = series.filter(p => p.day <= d);
        const last = byDay.get(d);
        const result = project([observed], 60, last, d, others, models);
        if (!result.length) continue;
        for (const h of HORIZONS) {
          const actual = byDay.get(d + h);
          const p = result.find(p => p.day === d + h);
          if (!actual || !p) continue;
          const log = {};
          for (const k of keys) log[k] = Math.log(p[k] / actual);
          log.flat = Math.log(last / actual);
          rows.push({ item, quote, league: target, d, h, log });
        }
      }
    }
  }
  return rows;
}

// Median absolute percentage error per model (and 'flat' = unchanged price), as strings with one decimal.
export function scores(rows, keys = [...MODELS.map(m => m.meta.key), 'flat']) {
  return Object.fromEntries(keys.map(k => [k, rows.length ? (100 * median(rows.map(r => Math.abs(Math.exp(r.log[k]) - 1)))).toFixed(1) : '–']));
}
// Share of forecasts closer to the actual price than the unchanged price was.
export function beatsFlat(rows, key) {
  const n = rows.filter(r => Math.abs(r.log[key]) < Math.abs(r.log.flat)).length;
  return rows.length ? Math.round(100 * n / rows.length) : 0;
}
