// Gemini 4 Neon's forecast. Same interface as astra.mjs: forecast(ctx, t) -> predicted price on league day t.
// Combines Empirical-Bayes shrunk league-day moves, a lag-free robust IMA(1,1) Kalman anchor denoiser,
// and pair-specific daily + weekly excess persistence.
import { valid, median, clip, move } from './helpers.mjs';

export const meta = {
  key: 'neon',
  label: 'Neon',
  by: 'Gemini 4 Neon',
  method: 'Shrinks league-day moves by cross-league agreement, smooths anchor spikes, and carries weekly pace forward.'
};

const WEEK = 7;     // PoE2 leagues follow a 7-day launch/weekend cycle.
const NU0 = 2;      // Prior df regularizing small-n cross-league variance toward pair diffusion variance.
const EB_C = 2.6;   // Empirical Bayes shrinkage scale: median variance ratio (pi/2) * Student-t factor (~5/3).
const HUBER_K = 3;  // 3-sigma Huber cap on Kalman innovations so single-day outliers do not poison latent level.

const prepCache = new WeakMap();
function prep(a) {
  if (prepCache.has(a)) return prepCache.get(a);
  const n = a.length;
  const raw = new Array(n);
  for (let i = 1; i < n; i++) raw[i] = valid(a[i]) ? Math.log(a[i]) : NaN;
  // 3-day centered median eliminates single-day exchange glitches without shifting timestamps.
  const smooth = new Array(n);
  for (let i = 1; i < n; i++) {
    const c = raw[i];
    if (!Number.isFinite(c)) { smooth[i] = NaN; continue; }
    const l = raw[i - 1], r = raw[i + 1];
    if (Number.isFinite(l) && Number.isFinite(r)) {
      smooth[i] = l <= c ? (c <= r ? c : Math.max(l, r)) : (l <= r ? l : Math.max(c, r));
    } else {
      smooth[i] = c;
    }
  }
  const out = { raw, smooth };
  prepCache.set(a, out);
  return out;
}

// Robust location: exact median for n <= 4, Tukey trimean for n >= 5 (40% breakdown, lower variance).
function robustCenter(values) {
  const a = values.filter(Number.isFinite).sort((x, y) => x - y);
  const n = a.length;
  if (!n) return NaN;
  if (n < 5) {
    const i = Math.floor(n / 2);
    return (a[i] + a[n - 1 - i]) / 2;
  }
  const q1 = a[Math.floor((n - 1) / 4)];
  const q2 = (a[Math.floor(n / 2)] + a[n - 1 - Math.floor(n / 2)]) / 2;
  const q3 = a[n - 1 - Math.floor((n - 1) / 4)];
  return (q1 + 2 * q2 + q3) / 4;
}

const statsCache = new WeakMap();
function pairStats(past) {
  if (statsCache.has(past)) return statsCache.get(past);
  const prepped = past.map(prep);
  const L = prepped.length;
  let maxDay = 0;
  for (const p of prepped) if (p.raw.length - 1 > maxDay) maxDay = p.raw.length - 1;

  // Smooth daily seasonal drift from 3-day-median-filtered past leagues (7-day rolling mean).
  const rawMu = new Array(maxDay + 1).fill(NaN);
  for (let s = 2; s <= maxDay; s++) {
    const rs = [];
    for (const { smooth } of prepped) {
      if (Number.isFinite(smooth[s]) && Number.isFinite(smooth[s - 1])) rs.push(smooth[s] - smooth[s - 1]);
    }
    if (rs.length) rawMu[s] = median(rs);
  }
  const muDay = new Array(maxDay + 1).fill(0);
  for (let s = 2; s <= maxDay; s++) {
    let sum = 0, cnt = 0;
    for (let k = -3; k <= 3; k++) {
      const v = rawMu[s + k];
      if (Number.isFinite(v)) { sum += v; cnt++; }
    }
    muDay[s] = cnt ? sum / cnt : 0;
  }

  // Detrended daily returns (centered per league to prevent league-drift bias in lag-1/lag-2 autocovariances).
  const absDr = [];
  const seriesDr = prepped.map(({ raw }) => {
    const dr = new Array(raw.length).fill(NaN);
    let sum = 0, cnt = 0;
    for (let s = 3; s < raw.length; s++) {
      if (Number.isFinite(raw[s]) && Number.isFinite(raw[s - 1])) {
        const v = (raw[s] - raw[s - 1]) - (muDay[s] || 0);
        dr[s] = v;
        sum += v;
        cnt++;
      }
    }
    const avg = cnt ? sum / cnt : 0;
    for (let s = 3; s < dr.length; s++) {
      if (Number.isFinite(dr[s])) {
        dr[s] -= avg;
        absDr.push(Math.abs(dr[s]));
      }
    }
    return dr;
  });

  const mad = absDr.length ? median(absDr) : 0.05;
  const cap = Math.max(0.05, 6 * mad);

  let sXY1 = 0, sXX1 = 0, n1 = 0;
  let sXY2 = 0, sXX2 = 0, n2 = 0;
  for (const dr of seriesDr) {
    for (let s = 4; s < dr.length; s++) {
      if (Number.isFinite(dr[s - 1]) && Number.isFinite(dr[s])) {
        const x = clip(dr[s - 1], cap), y = clip(dr[s], cap);
        sXY1 += x * y;
        sXX1 += 0.5 * (x * x + y * y);
        n1++;
      }
      if (s >= 5 && Number.isFinite(dr[s - 2]) && Number.isFinite(dr[s])) {
        const x = clip(dr[s - 2], cap), y = clip(dr[s], cap);
        sXY2 += x * y;
        sXX2 += 0.5 * (x * x + y * y);
        n2++;
      }
    }
  }

  // Weekly (7-day) disjoint-block excess persistence betaW estimated leave-one-league-out within past,
  // shrunk by Empirical Bayes using effective independent week count (bN / WEEK).
  let bXY = 0, bXX = 0, bYY = 0, bN = 0;
  const capW = Math.max(0.20, 3 * cap);
  for (let i = 0; i < L; i++) {
    const rw = new Array(maxDay + 1).fill(NaN);
    const ri = prepped[i].raw;
    for (let s = WEEK + 2; s < ri.length; s++) {
      if (!Number.isFinite(ri[s]) || !Number.isFinite(ri[s - WEEK])) continue;
      const others = [];
      for (let j = 0; j < L; j++) {
        if (j === i) continue;
        const sj = prepped[j].smooth;
        if (Number.isFinite(sj[s]) && Number.isFinite(sj[s - WEEK])) others.push(sj[s] - sj[s - WEEK]);
      }
      if (!others.length) continue;
      rw[s] = (ri[s] - ri[s - WEEK]) - median(others);
    }
    for (let s = 2 * WEEK + 3; s < ri.length; s++) {
      if (Number.isFinite(rw[s]) && Number.isFinite(rw[s - WEEK - 1])) {
        const x = clip(rw[s - WEEK - 1], capW), y = clip(rw[s], capW);
        bXY += x * y;
        bXX += x * x;
        bYY += y * y;
        bN++;
      }
    }
  }
  let betaW = 0;
  if (bN >= 2 * WEEK && bXX > 1e-12 && bYY > 1e-12) {
    const r2 = (bXY * bXY) / (bXX * bYY);
    const t2 = (bN / WEEK) * r2;
    const wB = t2 / (t2 + EB_C);
    betaW = clip(wB * (bXY / bXX), 0.5);
  }

  const out = { muDay, cap, capW, sXY1, sXX1, n1, sXY2, sXX2, n2, betaW };
  statsCache.set(past, out);
  return out;
}

const stateCache = new WeakMap();
function currentState(current, past, d, P) {
  const cached = stateCache.get(current);
  if (cached && cached.d === d && cached.P === P && cached.past === past) return cached;

  const st = pairStats(past);
  const { muDay, cap, capW, betaW } = st;

  // Use only observed prices up to day d (no lookahead), with y[d] = log(P).
  const y = new Array(d + 1).fill(NaN);
  for (let s = 1; s < d; s++) if (valid(current[s])) y[s] = Math.log(current[s]);
  y[d] = Math.log(P);

  let sXY1 = st.sXY1, sXX1 = st.sXX1, n1 = st.n1;
  let sXY2 = st.sXY2, sXX2 = st.sXX2, n2 = st.n2;
  const curDr = new Array(d + 1).fill(NaN);
  let curSum = 0, curCnt = 0;
  for (let s = 3; s <= d; s++) {
    if (Number.isFinite(y[s]) && Number.isFinite(y[s - 1])) {
      curDr[s] = (y[s] - y[s - 1]) - (muDay[s] || 0);
      curSum += curDr[s];
      curCnt++;
    }
  }
  if (curCnt >= 4) {
    const curAvg = curSum / curCnt;
    for (let s = 4; s <= d; s++) {
      if (Number.isFinite(curDr[s - 1]) && Number.isFinite(curDr[s])) {
        const a = clip(curDr[s - 1] - curAvg, cap), b = clip(curDr[s] - curAvg, cap);
        sXY1 += a * b;
        sXX1 += 0.5 * (a * a + b * b);
        n1++;
      }
      if (s >= 5 && Number.isFinite(curDr[s - 2]) && Number.isFinite(curDr[s])) {
        const a = clip(curDr[s - 2] - curAvg, cap), b = clip(curDr[s] - curAvg, cap);
        sXY2 += a * b;
        sXX2 += 0.5 * (a * a + b * b);
        n2++;
      }
    }
  }

  const V1 = n1 ? sXX1 / n1 : 0.01;
  const rho1 = n1 ? sXY1 / (sXX1 + 4 * V1) : 0;
  const rho2 = n2 ? sXY2 / (sXX2 + 4 * V1) : 0;
  // Bartlett lag-1 long-run daily diffusion variance (exact permanent innovation variance for IMA(1,1)).
  const sigmaLR2 = Math.max(0.08 * V1, V1 * (1 + 2 * rho1));
  const sig = Math.sqrt(V1);

  // When rho1 < 0, derive exact IMA(1,1) Kalman gain alpha = 1 - theta and AR(1) transient decay psi = rho2/rho1.
  let alpha = 1, psi = 0;
  if (rho1 < 0) {
    const r = Math.max(-0.46, rho1);
    const theta = (-2 * r) / (1 + Math.sqrt(Math.max(0, 1 - 4 * r * r)));
    alpha = 1 - theta;
    if (rho2 < 0) psi = Math.min(0.65, rho2 / rho1);
  }
  let denoiseInf = 0;
  if (alpha < 1) {
    // Masreliez Huber-Kalman filter with a slow internal slope tracker bFilt to avoid lag bias on trending leagues.
    const eCap = Math.max(0.08, HUBER_K * sig);
    let x = y[d], bFilt = 0, init = false, prev = 0;
    const startDay = d >= 4 ? 2 : 1;
    for (let s = startDay; s <= d; s++) {
      if (!Number.isFinite(y[s])) continue;
      if (!init) {
        x = y[s];
        bFilt = 0;
        init = true;
      } else {
        const gap = s - prev;
        let drift = 0;
        for (let u = prev + 1; u <= s; u++) drift += muDay[u] || 0;
        const xPred = x + drift + bFilt * gap;
        const e = y[s] - xPred;
        const aGap = 1 - (1 - alpha) ** gap;
        const eClip = clip(e, eCap * Math.sqrt(gap));
        x = xPred + aGap * eClip;
        bFilt = (0.90 ** gap) * bFilt + (0.12 * alpha) * (eClip / gap);
      }
      prev = s;
    }
    denoiseInf = x - y[d];
  }

  // Recent weekly (up to 7-day) excess move of current league vs past leagues.
  const kBack = Math.min(WEEK, d - 2);
  let exW = 0;
  if (kBack >= 2 && betaW !== 0) {
    const s0 = d - kBack;
    let yStart = y[s0];
    if (s0 - 1 >= 2 && s0 + 1 < d && Number.isFinite(y[s0 - 1]) && Number.isFinite(y[s0]) && Number.isFinite(y[s0 + 1])) {
      yStart = median([y[s0 - 1], y[s0], y[s0 + 1]]);
    }
    if (Number.isFinite(yStart)) {
      const pastMoves = [];
      for (const a of past) {
        const { smooth } = prep(a);
        if (Number.isFinite(smooth[d]) && Number.isFinite(smooth[s0])) {
          pastMoves.push(smooth[d] - smooth[s0]);
        }
      }
      const baseMove = pastMoves.length ? robustCenter(pastMoves) : 0;
      const rawEx = ((y[d] + denoiseInf) - yStart) - baseMove;
      exW = clip(rawEx, capW) * (kBack / WEEK);
    }
  }

  // Short-term 1-day excess surprise when returns are positively autocorrelated (rho1 > 0).
  const rhoPos = Math.max(0, Math.min(0.45, rho1));
  const r1Ex = (rhoPos > 0 && Number.isFinite(y[d - 1]))
    ? clip((y[d] - y[d - 1]) - (muDay[d] || 0), 2.5 * sig)
    : 0;

  const out = { d, P, past, rhoPos, sigmaLR2, denoiseInf, psi, betaW, exW, r1Ex };
  stateCache.set(current, out);
  return out;
}

// Matched-offset average of smoothed log-moves over up to a 7-day window (exact horizon t - d, skips day 1).
function seasonalMove(a, d, t) {
  const { smooth } = prep(a);
  const w = Math.min(3, Math.max(1, Math.floor((d - 1) / 2)));
  let sum = 0, count = 0;
  for (let k = -w; k <= w; k++) {
    const i = d + k, j = t + k;
    if (i < 2) continue;
    const x = smooth[i], y = smooth[j];
    if (Number.isFinite(x) && Number.isFinite(y)) {
      sum += y - x;
      count++;
    }
  }
  return count ? sum / count : move(a, d, t);
}

export function forecast({ current, past, live, d, P }, t) {
  const h = t - d;
  const { sigmaLR2, denoiseInf, psi, betaW, exW, rhoPos, r1Ex } = currentState(current, past, d, P);
  const moves = live.map(a => seasonalMove(a, d, t));
  const mu = robustCenter(moves);
  if (!Number.isFinite(mu)) return P;

  const n = moves.length;
  let ss = 0;
  for (const m of moves) ss += (m - mu) ** 2;
  const tau2 = (NU0 * sigmaLR2 * h + ss) / (NU0 + n - 1);
  const se2 = tau2 / n;
  const w = mu * mu / (mu * mu + EB_C * se2 + 1e-12);

  const denoise = denoiseInf * (1 - psi ** h);
  const momW = betaW > 0
    ? exW * betaW * (1 - betaW ** (h / WEEK)) / (1 - betaW)
    : betaW * exW * (1 - Math.exp(-h / 4));
  const mom1 = rhoPos > 0 ? r1Ex * rhoPos * (1 - rhoPos ** h) / (1 - rhoPos) : 0;

  return P * Math.exp(denoise + w * mu + momW + mom1);
}
