// forecast(ctx, t) predicts the day-t price from day d and anchor P.
// Only historical leagues may contribute observations after d.
import { valid, mean, median, clip, move } from './helpers.mjs';

export const meta = {
  key: 'astra', label: 'Astra 6.3', by: 'GPT-6.3 Astra',
  method: "Use past leagues' typical move for these dates and estimate whether the latest price change will persist or reverse."
};

// A positive lag coefficient implies continuation, a negative one a reversal.
// Cache by series because the caller reuses it across horizons.
const cache = new WeakMap();
function persistence(a) {
  if (cache.has(a)) return cache.get(a);
  const r = a.map((p, i) => valid(p) && valid(a[i - 1]) ? Math.log(p / a[i - 1]) : NaN);
  const limit = 3 * median(r.map(Math.abs));
  let cross = 0, power = 0;
  for (let i = 3; i < r.length; i++) {
    if (!Number.isFinite(r[i]) || !Number.isFinite(r[i - 1])) continue;
    const x = clip(r[i - 1], limit), y = clip(r[i], limit);
    cross += 2 * x * y;
    power += x * x + y * y;
  }
  const rho = power ? cross / power : 0;
  cache.set(a, rho);
  return rho;
}

// Average matched intervals over a week to absorb small shifts in timing.
// Skip missing pairs without shortening the forecast horizon.
function seasonal(a, d, t) {
  const moves = [];
  for (let k = -3; k <= 3; k++) {
    if (valid(a[d + k]) && valid(a[t + k])) moves.push(Math.log(a[t + k] / a[d + k]));
  }
  return moves.length ? mean(moves) : move(a, d, t);
}

export function forecast({ current, live, d, P }, t) {
  const h = t - d;
  const moves = live.map(a => seasonal(a, d, t));
  // Give this league and the historical consensus equal influence. At
  // |rho| <= 1/2 the accumulated response cannot exceed one surprise.
  const observed = current.length === d + 1 ? current : current.slice(0, d + 1);
  const rho = clip((persistence(observed) + median(live.map(persistence))) / 2, .5);

  // A week of evidence earns half weight. Persistent markets start higher.
  const weight = (h + 7 * Math.max(0, rho)) / (h + 7);
  const history = weight * median(moves);
  const surprise = Math.log(P / current[d - 1]) - history / h;
  const drift = rho * (1 - rho ** h) / (1 - rho);
  return P * Math.exp(history + drift * surprise);
}
