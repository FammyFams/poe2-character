// Shared math for the forecast models. Price arrays are indexed by one-based league day and may have holes.
export const valid = v => Number.isFinite(v) && v > 0;
export const mean = a => a.reduce((x, y) => x + y, 0) / a.length;
export const clip = (x, k) => Math.max(-k, Math.min(x, k));
export function median(values) {
  const a = values.filter(Number.isFinite).sort((x, y) => x - y);
  if (!a.length) return NaN;
  const i = Math.floor(a.length / 2);
  return (a[i] + a[a.length - 1 - i]) / 2;
}
// Median of the valid prices on days i..j (default a three-day window starting at i).
export function level(a, i, j = i + 2) {
  const out = [];
  for (let t = Math.max(1, i); t <= j; t++) if (valid(a[t])) out.push(a[t]);
  return out.length ? median(out) : NaN;
}
// Average daily log move over the last three days, from three-day medians.
export const momentum = (a, d) => Math.log(level(a, d - 2, d) / level(a, d - 5, d - 3)) / 3;
// Log move of a past league from the anchor day d to day t (three-day medians on both ends).
export const move = (a, d, t) => Math.log(level(a, t - 2, t) / level(a, d - 2, d));
