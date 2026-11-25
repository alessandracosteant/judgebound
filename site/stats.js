// judgebound site: exact bounds in plain JavaScript (no dependencies).
// Mirrors src/judgebound/estimators/bounds.py and sampling.expected_upper_count;
// tests/js/stats.test.mjs checks 500 random points against Python (relative error < 1e-9).

const LN_SQRT_2PI = 0.9189385332046728;

/** log Gamma(x), x > 0: Stirling series after shifting x above 15. */
export function lgamma(x) {
  let shift = 0;
  while (x < 15) {
    shift += Math.log(x);
    x += 1;
  }
  const x2 = 1 / (x * x);
  const series =
    (1 / x) *
    (1 / 12 - x2 * (1 / 360 - x2 * (1 / 1260 - x2 * (1 / 1680 - x2 * (1 / 1188 - x2 * (691 / 360360))))));
  return (x - 0.5) * Math.log(x) - x + LN_SQRT_2PI + series - shift;
}

function logChoose(a, b) {
  return lgamma(a + 1) - lgamma(b + 1) - lgamma(a - b + 1);
}

/** Continued fraction for the regularized incomplete beta (modified Lentz). */
function betacf(a, b, x) {
  const TINY = 1e-300;
  let c = 1;
  let d = 1 - ((a + b) * x) / (a + 1);
  if (Math.abs(d) < TINY) d = TINY;
  d = 1 / d;
  let h = d;
  for (let m = 1; m <= 100000; m++) {
    const m2 = 2 * m;
    let aa = (m * (b - m) * x) / ((a + m2 - 1) * (a + m2));
    d = 1 + aa * d;
    if (Math.abs(d) < TINY) d = TINY;
    c = 1 + aa / c;
    if (Math.abs(c) < TINY) c = TINY;
    d = 1 / d;
    h *= d * c;
    aa = (-(a + m) * (a + b + m) * x) / ((a + m2) * (a + m2 + 1));
    d = 1 + aa * d;
    if (Math.abs(d) < TINY) d = TINY;
    c = 1 + aa / c;
    if (Math.abs(c) < TINY) c = TINY;
    d = 1 / d;
    const del = d * c;
    h *= del;
    if (Math.abs(del - 1) < 1e-16) break;
  }
  return h;
}

/** Regularized incomplete beta I_x(a, b) and its complement, each computed directly. */
function ibetaPair(x, a, b) {
  if (x <= 0) return [0, 1];
  if (x >= 1) return [1, 0];
  const front = Math.exp(lgamma(a + b) - lgamma(a) - lgamma(b) + a * Math.log(x) + b * Math.log1p(-x));
  if (x < (a + 1) / (a + b + 2)) {
    const v = (front * betacf(a, b, x)) / a;
    return [v, 1 - v];
  }
  const w = (front * betacf(b, a, 1 - x)) / b;
  return [1 - w, w];
}

/** Upper quantile of Beta(a, b): the x with P(B > x) = alpha, by bisection. */
export function betaIsf(alpha, a, b) {
  let lo = 0;
  let hi = 1;
  for (let i = 0; i < 1100; i++) {
    const mid = 0.5 * (lo + hi);
    if (mid <= lo || mid >= hi) break;
    if (ibetaPair(mid, a, b)[1] > alpha) lo = mid;
    else hi = mid;
  }
  return 0.5 * (lo + hi);
}

/** One-sided Clopper–Pearson upper bound for k positives in n labels. */
export function cpUpper(k, n, alpha) {
  if (k >= n) return 1;
  return betaIsf(alpha, k + 1, n - k);
}

/** P(X <= x) for X ~ Hypergeometric(N, K, n), as in bounds._hyper_tail (lower). */
export function hyperCdf(x, N, K, n) {
  const lo = Math.max(0, n - (N - K));
  const hi = Math.min(K, n);
  if (x >= hi) return 1;
  if (x < lo) return 0;
  let a;
  let b;
  let complement;
  if (x - lo <= hi - x) [a, b, complement] = [lo, x, false];
  else [a, b, complement] = [x + 1, hi, true];
  let lt = logChoose(K, a) + logChoose(N - K, n - a) - logChoose(N, n);
  let total = Math.exp(lt);
  for (let j = a; j < b; j++) {
    lt += Math.log(((K - j) * (n - j)) / ((j + 1) * (N - K - n + j + 1)));
    total += Math.exp(lt);
  }
  return complement ? Math.max(0, 1 - total) : Math.min(total, 1);
}

/** Largest K not rejected by P_K(X <= x) <= alpha (exact hypergeometric upper bound). */
export function hypergeomUpper(x, n, N, alpha) {
  let lo = x;
  let hi = N - (n - x);
  if (alpha <= 0 || hyperCdf(x, N, hi, n) > alpha) return hi;
  while (hi - lo > 1) {
    const mid = Math.floor((lo + hi) / 2);
    if (hyperCdf(x, N, mid, n) > alpha) lo = mid;
    else hi = mid;
  }
  return lo;
}

function hyperPmf(x, N, K, n) {
  return Math.exp(logChoose(K, x) + logChoose(N - K, n - x) - logChoose(N, n));
}

/** E[U] (count) and P(U < target count) at an integer K, terms with pmf <= 1e-12 dropped. */
function atK(N, K, n, alpha, targetCount, cache) {
  let eu = 0;
  let pb = 0;
  for (let x = Math.max(0, n - (N - K)); x <= Math.min(K, n); x++) {
    const w = hyperPmf(x, N, K, n);
    if (!(w > 1e-12)) continue;
    let u = cache.get(x);
    if (u === undefined) {
      u = hypergeomUpper(x, n, N, alpha);
      cache.set(x, u);
    }
    eu += w * u;
    if (u < targetCount) pb += w;
  }
  return [eu, pb];
}

/**
 * Uniform design: expected one-sided upper bound E[U] (as a rate) and P(U < target),
 * with X ~ Hypergeometric(N, pN, n) and linear interpolation for non-integer pN
 * (sampling.expected_upper_count).
 */
export function uniformPlan(p, n, N, target, confidence = 0.95) {
  const alpha = 1 - confidence;
  const K = Math.min(Math.max(p * N, 0), N);
  if (n === 0) return { eu: 1, pBelow: target > 1 ? 1 : 0 };
  if (n === N) return { eu: K / N, pBelow: K / N < target ? 1 : 0 };
  const cache = new Map();
  const k0 = Math.floor(K);
  const frac = K - k0;
  const [e0, p0] = atK(N, k0, n, alpha, target * N, cache);
  if (frac === 0) return { eu: e0 / N, pBelow: p0 };
  const [e1, p1] = atK(N, k0 + 1, n, alpha, target * N, cache);
  return { eu: ((1 - frac) * e0 + frac * e1) / N, pBelow: (1 - frac) * p0 + frac * p1 };
}

/** U_CP(0; n) = 1 - alpha^(1/n): the smallest valid bound when no positive is labeled. */
export function zeroEventBound(n, alpha = 0.05) {
  return -Math.expm1(Math.log(alpha) / n);
}

/** Distribution of the uniform design's upper bound: [{u (rate), w (probability)}]. */
export function uniformDistribution(p, n, N, confidence = 0.95) {
  const alpha = 1 - confidence;
  const K = Math.min(Math.max(p * N, 0), N);
  const k0 = Math.floor(K);
  const frac = K - k0;
  const acc = new Map();
  const add = (k, weight) => {
    if (weight <= 0) return;
    for (let x = Math.max(0, n - (N - k)); x <= Math.min(k, n); x++) {
      const w = hyperPmf(x, N, k, n) * weight;
      if (!(w > 1e-9)) continue;
      const u = hypergeomUpper(x, n, N, alpha) / N;
      acc.set(u, (acc.get(u) || 0) + w);
    }
  };
  add(k0, 1 - frac);
  if (frac > 0) add(k0 + 1, frac);
  return [...acc].map(([u, w]) => ({ u, w })).sort((a, b) => a.u - b.u);
}
