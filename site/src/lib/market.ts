// Currency market maths, run at build time. Prices are Exalted Orbs per 1 of the currency.
import readingsJson from '../data/readings.json';
import staticJson from '../data/static.json';
import historyJson from '../data/history.json';
import exchange from '../data/cx-conquerors-of-wraeclast.json';
import names from '../data/cx-names.json';

export type Offer = { r: number; s: number | null };
export type Reading = {
  t: string; src: 'trade' | 'ingame'; scan?: string; cur: string;
  ask: Offer[]; bid: Offer[]; mkt?: number; note?: string; viaDivine?: number;
  time: Date; lowAsk: Offer[]; highBid: Offer[];
};

export const LEAGUE = 'Conquerors of Wraeclast';
export const TRADE_URL = 'https://www.pathofexile.com/trade2/exchange/poe2/' + encodeURIComponent(LEAGUE);
export const TYPICAL_OF = 5; // the fair trade-site price is the median of this many cheapest listings

// ---------- names and icons (from the trade site's static data) ----------
const currencies: Record<string, { name: string; icon: string }> = {};
for (const group of ((staticJson as any).result || [])) {
  if (group.id !== 'Currency') continue;
  for (const e of group.entries) if (e.id !== 'sep') currencies[e.id] = { name: e.text, icon: e.image ? 'https://web.poecdn.com' + e.image : '' };
}
export const name = (id: string) => currencies[id]?.name ?? id;
export const icon = (id: string) => currencies[id]?.icon ?? '';
export const shortName = (id: string) => name(id).replace(/ Orb$/, '').replace(/^Orb of /, '');

// ---------- readings; bait is set aside ----------
// A listing is set aside when it is small (under 5), far past the next offer, and that next price is backed up by real
// stock or a third offer close to it. Big stock is never treated as bait.
const backed = (a: Offer[], far: (c: number, n: number) => boolean) => !!a[1] && ((a[1].s ?? 0) >= 3 || (!!a[2] && !far(a[2].r, a[1].r)));
export const readings: Reading[] = (readingsJson as any[]).map((r) => {
  const x: Reading = { ...r, time: new Date(r.t), ask: [...(r.ask || [])], bid: [...(r.bid || [])], lowAsk: [], highBid: [] };
  if (x.src === 'trade') {
    while (x.ask.length >= 2 && (x.ask[0].s ?? 0) < 5 && x.ask[0].r < x.ask[1].r * 0.5 && backed(x.ask, (c, n) => c > n * 1.5)) x.lowAsk.push(x.ask.shift()!);
    while (x.bid.length >= 2 && (x.bid[0].s ?? 0) < 5 && x.bid[0].r > x.bid[1].r * 2 && backed(x.bid, (c, n) => c < n / 1.5)) x.highBid.push(x.bid.shift()!);
  }
  return x;
});

const lowMedian = (xs: number[]) => { const s = [...xs].sort((a, b) => a - b); return s[(s.length - 1) >> 1]; };
/**
 * The fair trade-site price: the 5 cheapest listings, each counted once however much stock it has; listings more than
 * 3x away from their middle are dropped (troll-cheap AFK listings and junk asks like 5,555 ex); then the middle again,
 * the lower one when the count is even. One AFK seller can't set it, and two listings can't average into nonsense.
 */
export function typical(list: Offer[], n = TYPICAL_OF): number | null {
  const xs = list.slice(0, n).map((o) => o.r);
  if (!xs.length) return null;
  const m = lowMedian(xs), kept = xs.filter((x) => x <= m * 3 && x >= m / 3);
  return lowMedian(kept.length ? kept : xs);
}

// GGG reports completed trades in each UTC hour. Compare the hourly average with
// listings, without adding synthetic order-book entries to the manual history.
type Hour = { h: number; p: Record<string, number[]> };
const hours: Hour[] = (exchange as { hours?: Hour[] }).hours ?? [];
const tracked = new Set(readings.map(r => r.cur));
export const marketHistory = [...readings];
const pairs = Object.entries(names).filter(([, item]) =>
  typeof item !== 'string' && item.id && tracked.has(item.id));
function exchangeRate(p: Hour['p'], key: string, base: string) {
  const direct = p[key + '|' + base], reverse = p[base + '|' + key];
  const units = direct?.[0] ?? reverse?.[1], paid = direct?.[1] ?? reverse?.[0];
  return units > 0 && paid > 0 ? paid / units : undefined;
}
for (const { h, p } of hours) {
  const time = new Date((h + 3600) * 1000);
  const divine = exchangeRate(p, 'currencymodvalues', 'currencyaddmodtorare');
  for (const [key, item] of pairs) {
    if (typeof item === 'string' || !item.id) continue;
    const ex = exchangeRate(p, key, 'currencyaddmodtorare');
    // High-value items often trade only in Divines. Convert using the same hour.
    const viaDivine = !ex && divine ? exchangeRate(p, key, 'currencymodvalues') : undefined;
    const mkt = ex ?? (viaDivine && divine ? viaDivine * divine : undefined);
    if (!mkt) continue;
    marketHistory.push({ t: time.toISOString(), time, src: 'ingame', cur: item.id,
      mkt, viaDivine, note: 'GGG hourly average', ask: [], bid: [], lowAsk: [], highBid: [] });
  }
}
// Keep past readings in charts, but don't mix old prices into the newest snapshot.
const snapshot = marketHistory.reduce((latest, r) => Math.max(latest, +r.time), 0);
function latest(cur: string, src: 'trade' | 'ingame') {
  let b: Reading | null = null;
  for (const r of marketHistory) if (r.cur === cur && r.src === src && (!b || r.time > b.time)) b = r;
  return b && snapshot - +b.time <= 3 * 3600e3 ? b : null;
}
export const gameMid = (g: Reading | null) => !g ? null : g.mkt != null ? +g.mkt
  : g.ask[0] && g.bid[0] ? (g.ask[0].r + g.bid[0].r) / 2 : (g.ask[0] ?? g.bid[0])?.r ?? null;

export type Quote = {
  id: string; t: Reading | null; g: Reading | null;
  cheapest: number | null; buy: number | null; sell: number | null; gm: number | null;
  sellers: number; buyers: number; atBuy: number; value: number | null; time: Date | null; gap: number | null;
};
const Q: Record<string, Quote> = {};
export function quote(id: string): Quote {
  if (Q[id]) return Q[id];
  const t = latest(id, 'trade'), g = latest(id, 'ingame');
  const buy = t ? typical(t.ask) : null, sell = t ? typical(t.bid) : null, gm = gameMid(g);
  const atBuy = t && buy != null ? t.ask.filter((o) => o.r <= buy).reduce((n, o) => n + (o.s ?? 0), 0) : 0;
  const value = id === 'exalted' ? 1 : gm ?? (buy != null && sell != null ? (buy + sell) / 2 : buy ?? sell);
  const time = [t?.time, g?.time].filter(Boolean).sort((a, b) => +b! - +a!)[0] ?? null;
  return (Q[id] = { id, t, g, cheapest: t?.ask[0]?.r ?? null, buy, sell, gm, sellers: t?.ask.length ?? 0, buyers: t?.bid.length ?? 0,
    atBuy, value, time, gap: buy != null && gm != null && !g?.viaDivine ? gm - buy : null });
}
export const ids = [...new Set(readings.map((r) => r.cur))].filter((id) => id !== 'exalted');
/** A gap worth trading: at least 3% and at least 2 ex in total at the typical price. */
export const tradeable = (q: Quote) => q.gap != null && q.buy != null && q.gap > 0 && q.gap >= q.buy * 0.03 && q.gap * Math.max(1, q.atBuy) >= 2;

// ---------- formatting ----------
export function fx(v: number | null | undefined): string {
  if (v == null || isNaN(v)) return '–';
  const a = Math.abs(v);
  if (a >= 100) return Math.round(v).toLocaleString('en-US');
  if (a >= 10) return (+v.toFixed(1)).toLocaleString('en-US');
  if (a >= 1) return String(+v.toFixed(2));
  return String(+v.toPrecision(2));
}
export const signed = (v: number) => (v > 0 ? '+' : v < 0 ? '−' : '') + fx(Math.abs(v));
/** The in-game exchange writes prices as a ratio: "1 : 93" for dear ones, "18 : 1" for cheap ones. */
export const ratio = (v: number | null) => v == null ? '–' : v >= 1 ? `1 : ${fx(v)}` : `${fx(1 / v)} : 1`;

// ---------- trades ----------
export type Trade = { id: string; per: number; qty: number | null; sure: 'ok' | 'maybe' | 'bait'; time: Date; how: string };
export const trades: Trade[] = [];
for (const id of ids) {
  const q = quote(id), t = q.t, g = q.g;
  if (t && g && !g.viaDivine && q.gm != null) {
    const apart = Math.abs(+t.time - +g.time) / 3600e3, note = apart > 1 ? ` Readings are ${apart.toFixed(1)} h apart.` : '';
    const at = new Date(Math.min(+t.time, +g.time));
    if (tradeable(q))
      trades.push({ id, per: q.gap!, qty: q.atBuy || null, sure: q.sellers >= 3 ? 'ok' : 'maybe', time: at,
        how: `Buy on the trade site at about <b>${fx(q.buy)}</b> (typical), sell in-game at <b>${ratio(q.gm)}</b>.${note}` });
    if (!t.bid.length && q.buy != null && q.buy > q.gm * 1.3 && q.buy * 0.95 - q.gm >= 2)
      trades.push({ id, per: q.buy * 0.95 - q.gm, qty: null, sure: 'maybe', time: at,
        how: `Buy in-game at <b>${ratio(q.gm)}</b>, list on the trade site just under <b>${fx(q.buy)}</b>. Nobody there is buying yet, so it pays only if your listing sells.` });
    if (q.sell != null && q.sell > q.gm * 1.03)
      trades.push({ id, per: q.sell - q.gm, qty: t.bid.filter((o) => o.r >= q.sell!).reduce((n, o) => n + (o.s ?? 0), 0) || null, sure: q.buyers >= 3 ? 'ok' : 'maybe', time: at,
        how: `Buy in-game at <b>${ratio(q.gm)}</b>, sell to trade-site buyers paying about <b>${fx(q.sell)}</b>.${note}` });
  }
  for (const a0 of t?.lowAsk ?? [])
    trades.push({ id, per: (q.buy ?? a0.r) - a0.r, qty: a0.s, sure: 'bait', time: t!.time,
      how: `${a0.s} listed at <b>${fx(a0.r)}</b> while sellers typically want ${fx(q.buy)}. Usually bait or price-fixing that won't answer.` });
}
const rank = { ok: 0, maybe: 1, bait: 2 };
trades.sort((a, b) => rank[a.sure] - rank[b.sure] || b.per * (b.qty || 1) - a.per * (a.qty || 1));

export const lastTrade = readings.filter((r) => r.src === 'trade').reduce<Date | null>((m, r) => (!m || r.time > m ? r.time : m), null);
export const lastGame = marketHistory.filter((r) => r.src === 'ingame').reduce<Date | null>((m, r) => (!m || r.time > m ? r.time : m), null);

// ---------- what to hold ----------
export const HOLD: [string, string[], string][] = [
  ['Save in', ['divine', 'chaos', 'annul'], 'Divines are your savings: last league one went from 65 to 543 ex in ten weeks. Chaos and Annulment rose even faster, so keep the ones you find.'],
  ['Spend with', ['exalted'], 'Everyday money. Keep enough for your next upgrades and turn the rest into divines; last league exalted kept about 1/8 of their value against them.'],
  ['Use or sell', ['alch', 'chance', 'artificers', 'vaal', 'regal', 'gcp', 'bauble', 'aug', 'transmute'], 'Common drops that stay cheap. Use them on your gear or sell them while people are still gearing up.'],
  ['Keep, don’t buy', ['fracturing-orb', 'perfect-jewellers-orb', 'perfect-exalted-orb', 'perfect-chaos-orb', 'greater-chaos-orb', 'greater-exalted-orb', 'greater-jewellers-orb', 'perfect-regal-orb', 'greater-regal-orb', 'hinekoras-lock', 'mirror'], 'Some rose a lot last league, but few people buy them, so they are hard to turn back into divines.']
];

// ---------- past leagues ----------
export const history = historyJson as any;
