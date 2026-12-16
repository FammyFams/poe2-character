// node site/scripts/score-models.mjs [modelKey ...]
// Scores the forecast models (site/src/lib/models/*.mjs) against unchanged price on five past leagues.
// "tune" = targets Dawn of the Hunt, Rise of the Abyssal, Fate of the Vaal. "check" = Runes of Aldur, Forbidden Rites.
// Tune on the first block only; read the check block once at the end.
import { readFileSync } from 'node:fs';
import { MODELS } from '../src/lib/forecast.mjs';
import { holdouts, scores, beatsFlat, HORIZONS } from '../src/lib/forecast-backtest.mjs';
import { RATES, broadItems, EX } from '../src/lib/past-leagues.mjs';
import { median } from '../src/lib/models/helpers.mjs';

const cx = JSON.parse(readFileSync(new URL('../../currency/data/cx-daily.json', import.meta.url)));
const want = process.argv.slice(2);
const models = want.length ? MODELS.filter(m => want.includes(m.meta.key)) : MODELS;
const keys = [...models.map(m => m.meta.key), 'flat'];
const TUNE = ['Dawn of the Hunt', 'Rise of the Abyssal', 'Fate of the Vaal'];
const names = { currencymodvalues: 'Divine', currencyrerollrare: 'Chaos', currencyaddmodtorare: 'Exalted' };
const pad = (s, n) => String(s).padEnd(n);
function table(title, rows) {
  console.log(`\n${title}  (median absolute % error, lower is better; "beats" = share closer than unchanged)`);
  console.log(pad('', 22) + pad('n', 7) + keys.map(k => pad(k, 9)).join('') + models.map(m => pad('beats ' + m.meta.key, 14)).join('') + 'bias(log) ' + models.map(m => m.meta.key).join('/'));
  const line = (label, r) => {
    const s = scores(r, keys);
    const bias = models.map(m => median(r.map(x => x.log[m.meta.key])).toFixed(3)).join(' / ');
    console.log(pad(label, 22) + pad(r.length, 7) + keys.map(k => pad(s[k], 9)).join('') + models.map(m => pad(beatsFlat(r, m.meta.key) + '%', 14)).join('') + bias);
  };
  for (const h of HORIZONS) line(`${h} days`, rows.filter(r => r.h === h));
  line('ALL', rows);
}
const t0 = Date.now();
const rates = holdouts(cx, { models });
const broad = holdouts(cx, { models, pairs: broadItems(cx).map(id => [id, EX]), minQuote: 20 });
for (const [label, rows] of [['EXCHANGE RATES', rates], ['ALL CURRENCIES vs EXALTED', broad]]) {
  table(`${label} · tune leagues`, rows.filter(r => TUNE.includes(r.league)));
  table(`${label} · check leagues`, rows.filter(r => !TUNE.includes(r.league)));
}
console.log('\nPer exchange rate, all leagues:');
for (const [item, quote] of RATES) {
  const r = rates.filter(x => x.item === item && x.quote === quote);
  const s = scores(r, keys);
  console.log(pad(`${names[quote]} per ${names[item]}`, 22) + pad(r.length, 7) + keys.map(k => pad(s[k], 9)).join(''));
}
console.log(`\n${broadItems(cx).length} currencies in the broad set · ${((Date.now() - t0) / 1000).toFixed(1)} s`);
