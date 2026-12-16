// node site/scripts/print-forecasts.mjs
// Prints each model's forecast for the three exchange rates, built the same way as the Market timing page:
// this league and Forbidden Rites / Runes of Aldur from poe.ninja daily, older leagues from GGG (cx-daily.json),
// anchored at the latest GGG hourly rate.
import { readFileSync } from 'node:fs';
import { daily, project, peak, MODELS, dateFor } from '../src/lib/forecast.mjs';
import { PAST, EX, DIV, CHAOS, pairSeries } from '../src/lib/past-leagues.mjs';

const read = f => JSON.parse(readFileSync(new URL('../../currency/data/' + f, import.meta.url), 'utf8').replace(/^﻿/, ''));
const ninja = read('ninja-history.json'), cx = read('cx-conquerors-of-wraeclast.json'), cxDaily = read('cx-daily.json');
const meta = read('history.json');
const league = 'Conquerors of Wraeclast', ninjaPast = ['Forbidden Rites', 'Runes of Aldur'];
const start = meta.leagues.find(l => l.id === 'cow').start;
const origin = l => Math.min(...(ninja.leagues[l].items.divine.pairs.find(p => p.id === 'exalted').history).map(p => Date.parse(p.timestamp)));
const ninjaSeries = (item, quote, l) => daily(ninja.leagues[l]?.items?.[item]?.pairs?.find(p => p.id === quote)?.history, origin(l));
const ids = { divine: DIV, chaos: CHAOS, exalted: EX };
const rows = [
  ['Chaos per Divine', 'divine', 'chaos', 'currencyrerollrare|currencymodvalues', true],
  ['Ex per Divine', 'divine', 'exalted', 'currencymodvalues|currencyaddmodtorare', false],
  ['Ex per Chaos', 'chaos', 'exalted', 'currencyrerollrare|currencyaddmodtorare', false],
];
const day = ninjaSeries('divine', 'exalted', league).at(-1).day;
console.log(`${league}, league day ${day} (daily data through day ${day}); history: ${PAST.join(', ')}`);
for (const [label, item, quote, key, invert] of rows) {
  const series = [league, ...ninjaPast].map(l => ninjaSeries(item, quote, l));
  const hour = cx.hours.slice().reverse().find(h => h.p[key]?.[invert ? 1 : 0] >= 3 && h.p[key][invert ? 0 : 1] > 0);
  const now = hour.p[key][invert ? 0 : 1] / hour.p[key][invert ? 1 : 0];
  const past = [...series.slice(1), ...PAST.filter(l => !ninjaPast.includes(l)).map(l => pairSeries(cxDaily, l, ids[item], ids[quote]))];
  const f = project(series, 60, now, day, past);
  console.log(`\n${label}: now ${now.toFixed(2)} (GGG hour ${new Date(hour.h * 1000).toISOString().slice(0, 16)}Z)`);
  if (!f.length) { console.log('  no forecast'); continue; }
  const at = d => f.find(p => p.day === d);
  console.log('  day       ' + [7, 10, 14, 21, 30, 45, 60].map(d => String(d).padStart(8)).join('') + '   peak');
  for (const m of MODELS) {
    const k = m.meta.key, p = peak(f, k);
    console.log('  ' + k.padEnd(8) + [7, 10, 14, 21, 30, 45, 60].map(d => (at(d) ? at(d)[k].toPrecision(4) : '-').padStart(8)).join('') + `   ${p[k].toPrecision(4)} day ${p.day} (${dateFor(start, p.day)})`);
  }
  console.log('  range   ' + [7, 10, 14, 21, 30, 45, 60].map(d => (at(d) ? at(d).low.toPrecision(3) + '-' + at(d).high.toPrecision(3) : '-').padStart(8)).join(' '));
}
