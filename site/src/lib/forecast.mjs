// Pure functions shared by Astro, the interactive League Clock and the holdout tests.
// Daily observations use one-based league days. Never compress missing dates.
export function daily(history, origin) {
  return (history || []).map(p => ({
    day: 1 + Math.round((Date.parse(p.timestamp) - origin) / 86400000),
    rate: Number(p.rate)
  })).filter(p => p.day >= 1 && Number.isFinite(p.rate) && p.rate > 0).sort((a,b) => a.day-b.day);
}

export function median(values) {
  const a = [...values].sort((x,y) => x-y);
  const i = Math.floor(a.length / 2);
  return (a[i] + a[a.length-1-i]) / 2;
}
const mean = a => a.reduce((x,y) => x+y,0) / a.length;
const clip = (x,k) => Math.max(-k, Math.min(x,k));
const level = (a,i,j=i+2) => median(a.slice(Math.max(1,i),j+1));
const momentum = (a,d) => Math.log(level(a,d-2) / level(a,d-5,d-3)) / 3;

export function project(series, end, anchor, day) {
  const [current,...past] = series.map(points => {
    const a = [];
    for (const p of points) a[p.day] = p.rate;
    return a;
  });
  const d = current.length-1;
  const P = anchor ?? current[d];
  if (!past.length || d < 4 || d >= end || d !== day || !(P > 0 && Number.isFinite(P))) return [];
  const valid = v => Number.isFinite(v) && v > 0;
  for (const a of [current,...past]) {
    for (let t=Math.max(1,d-5); t<=d; t++) if (!valid(a[t])) return [];
  }
  const recent = [0];
  for (let t=Math.max(2,d-3); t<=d; t++) recent.push(Math.log(current[t]/current[t-1]));
  const trend = clip(median(recent), .08);
  const extra = clip(momentum(current,d) - mean(past.map(a=>momentum(a,d))),.10);
  const spike = Math.log(P / level(current,d-2));
  const limit = Math.log(4);
  const points = [{day:d, astra:P, opus:P, low:P, high:P}];
  for (let t=d+1; t<=end; t++) {
    if (past.some(a => !valid(a[t]))) break;
    const h = t-d;
    // GPT-6.3 Astra: equal-weight log returns and a fading momentum adjustment.
    const scenarios = past.map(a => clip(Math.log(level(a,t-2)/level(a,d-2)),limit));
    const astra = P * Math.exp(mean(scenarios) + trend*h*Math.exp(-h/4));
    // Claude Opus 5.5: shrink divergent scenarios and ease away from a spiky anchor.
    const k = 1 + Math.min(2, Math.floor(h/10));
    const moves = past.map(a => Math.log(median(a.slice(t-k,t+k+1).filter(valid))/level(a,d-2)));
    const spread = (Math.max(...moves)-Math.min(...moves))/2;
    const history = mean(moves)*moves.length/(moves.length+1)/(1+(spread/.3)**2);
    const drift = extra*3*(1-Math.exp(-h/3));
    const correction = (spike-clip(spike,.05))*(1-Math.exp(-h/2));
    const opus = P*Math.exp(clip(history+drift-correction,Math.min(limit,.2*Math.sqrt(h))));
    points.push({day:t, astra, opus, low:P*Math.exp(Math.min(...scenarios)), high:P*Math.exp(Math.max(...scenarios))});
  }
  return points.length >= 3 ? points : [];
}

export const peak = (points,key) => points.slice(1).reduce((a,b) => b[key]>a[key]?b:a);
export const dateFor = (start,day) => new Date(Date.parse(start)+(day-1)*86400000)
  .toLocaleDateString('en-US',{month:'short',day:'numeric',year:'numeric',timeZone:'America/Los_Angeles'});
