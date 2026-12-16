// Claude Opus 5.5's forecast. Same interface as astra.mjs.
//
// Start from the median move the past leagues made between the same league days (three-day medians, so one odd day
// doesn't count), then keep only part of it: 0.8 x (share of leagues that moved the same way - 1/2).
// Five of five agreeing keeps 40% of the median move, four of five 24%, three of five 8%; a split keeps nothing,
// which is the unchanged price. Why shrink at all: in leave-one-league-out tests the full historical move beat the
// unchanged price on the three older leagues but lost on Runes of Aldur and Forbidden Rites, so the leagues don't
// repeat closely enough to copy. One parameter (0.8), picked from 0.4-1.2 on all five leagues; it beat the
// unchanged price at every horizon (1-30 days) on the exchange rates and on ~50 other currencies, in both blocks.
import { median, move } from './helpers.mjs';

export const meta = { key: 'opus', label: 'Opus 5.5', by: 'Claude Opus 5.5', method: 'Keeps part of the median past-league move, more when the leagues agree on the direction.' };

export function forecast({ live, d, P }, t) {
  const moves = live.map(a => move(a, d, t)).filter(Number.isFinite);
  if (!moves.length) return P;
  const m = median(moves);
  const agree = moves.filter(x => Math.sign(x) === Math.sign(m)).length / moves.length;
  return P * Math.exp(0.8 * Math.max(0, agree - 0.5) * m);
}
