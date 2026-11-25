// judgebound site: interaction and scroll-linked motion. No dependencies, no build step.
import { cpUpper, uniformDistribution, uniformPlan, zeroEventBound } from "./stats.js";

const root = document.documentElement;
root.classList.add("js");
const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
const $ = (s) => document.querySelector(s);
const $$ = (s) => [...document.querySelectorAll(s)];
const pct = (x, d = 2) => `${(100 * x).toFixed(d)}%`;
const cssv = (v) => getComputedStyle(root).getPropertyValue(v).trim();
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const NS = "http://www.w3.org/2000/svg";
function el(tag, attrs, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v);
  if (parent) parent.appendChild(e);
  return e;
}
const logScale = (d0, d1, r0, r1) => (v) => r0 + ((Math.log(v) - Math.log(d0)) / (Math.log(d1) - Math.log(d0))) * (r1 - r0);
const linScale = (d0, d1, r0, r1) => (v) => r0 + ((v - d0) / (d1 - d0)) * (r1 - r0);
const redraws = [];
const tweens = new WeakMap();
/** Slide a number to its new value (500 ms, eased); instant with reduced motion. */
function tween(node, to, fmt) {
  const from = tweens.get(node) ?? to;
  tweens.set(node, to);
  if (reduce || from === to) { node.textContent = fmt(to); return; }
  const t0 = performance.now();
  const step = (t) => {
    const k = clamp((t - t0) / 500), e = 1 - (1 - k) ** 3;
    node.textContent = fmt(from + (to - from) * e);
    if (k < 1 && tweens.get(node) === to) requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
}

// ---------------------------------------------------------------- theme
$(".theme").addEventListener("click", () => {
  const dark = cssv("--bg") === "#0e1116";
  root.dataset.theme = dark ? "light" : "dark";
  try { localStorage.setItem("jb-theme", root.dataset.theme); } catch (e) { /* private mode */ }
  setTimeout(() => redraws.forEach((f) => f()), 30);
});

// ---------------------------------------------------------------- reveals and rail
const io = new IntersectionObserver((es) => es.forEach((e) => e.isIntersecting && e.target.classList.add("in")), { threshold: 0.15 });
$$(".reveal").forEach((r) => io.observe(r));
const rail = new IntersectionObserver((es) => {
  es.forEach((e) => {
    if (!e.isIntersecting) return;
    $$(".rail a").forEach((a) => a.classList.toggle("on", a.getAttribute("href") === `#${e.target.id}`));
    $$(".scene").forEach((s) => s.classList.toggle("lit", s === e.target));
  });
}, { rootMargin: "-45% 0px -45% 0px" });
$$(".scene").forEach((s) => rail.observe(s));

// ---------------------------------------------------------------- 1. the draw
const canvas = $("#field");
const ctx = canvas.getContext("2d");
const N0 = 865, COLS = 35, DRAW = 50;
let positives = new Set(), order = [], shown = 0, animStart = null;
function sample() {
  const K = Math.round(0.01 * N0);
  const idx = [...Array(N0).keys()];
  for (let i = N0 - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [idx[i], idx[j]] = [idx[j], idx[i]]; }
  positives = new Set(idx.slice(0, K));
  const o = [...Array(N0).keys()];
  for (let i = N0 - 1; i > 0; i--) { const j = Math.floor(Math.random() * (i + 1)); [o[i], o[j]] = [o[j], o[i]]; }
  order = o.slice(0, DRAW);
}
function paintField(k) {
  const dpr = window.devicePixelRatio || 1;
  const w = canvas.clientWidth, rows = Math.ceil(N0 / COLS), step = w / COLS, h = step * rows;
  if (canvas.width !== Math.round(w * dpr)) { canvas.width = Math.round(w * dpr); canvas.height = Math.round(h * dpr); }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  ctx.clearRect(0, 0, w, h);
  const drawn = new Set(order.slice(0, k));
  const done = k >= DRAW;
  const [faint, accent, ink, muted] = ["--faint", "--accent", "--ink", "--muted"].map(cssv);
  let found = 0;
  for (let i = 0; i < N0; i++) {
    const x = (i % COLS) * step + step / 2, y = Math.floor(i / COLS) * step + step / 2, r = step * 0.3;
    const isPos = positives.has(i), isDrawn = drawn.has(i);
    ctx.beginPath(); ctx.arc(x, y, r, 0, 2 * Math.PI);
    ctx.fillStyle = isDrawn ? accent : faint; ctx.fill();
    if (isPos && (isDrawn || done)) {
      ctx.beginPath(); ctx.arc(x, y, r + 3, 0, 2 * Math.PI);
      ctx.strokeStyle = isDrawn ? ink : muted; ctx.lineWidth = 1.5; ctx.stroke();
      if (isDrawn) found++;
    }
  }
  const msg = done
    ? `${found === 0 ? "No positive" : found === 1 ? "1 positive" : `${found} positives`} among the ${DRAW} labels; ${positives.size} in all ${N0} transcripts.`
    : `Drawn ${k} of ${DRAW} · positives found ${found}`;
  if ($("#field-count").textContent !== msg) $("#field-count").textContent = msg;
}
const stage = $("#open .stage");
const sticky = () => getComputedStyle(stage).position === "sticky";
function scrollProgress() {
  const r = $("#open").getBoundingClientRect();
  return clamp(-r.top / Math.max(1, r.height - innerHeight));
}
function animateDraw() {
  animStart = performance.now();
  const tick = (t) => {
    shown = reduce ? DRAW : Math.min(DRAW, Math.floor(((t - animStart) / 2200) * DRAW));
    paintField(shown);
    if (shown < DRAW) requestAnimationFrame(tick); else animStart = null;
  };
  requestAnimationFrame(tick);
}
sample();
paintField(reduce ? DRAW : 0);
redraws.push(() => paintField(shown));
$("#redraw").addEventListener("click", () => { sample(); animateDraw(); });
let autoPlayed = false;
new IntersectionObserver((es) => {
  if (es[0].isIntersecting && !sticky() && !autoPlayed) { autoPlayed = true; animateDraw(); }
}, { threshold: 0.4 }).observe(canvas);
addEventListener("scroll", () => {
  if (!sticky() || animStart !== null) return;
  const q = scrollProgress();
  const k = reduce ? DRAW : Math.min(DRAW, Math.floor(q * 1.25 * DRAW));
  if (k !== shown) { shown = k; paintField(k); }
  if (!reduce) $(".hero-num").style.transform = `translateY(${(-24 * q).toFixed(1)}px)`;
}, { passive: true });
addEventListener("resize", () => paintField(shown));

// ---------------------------------------------------------------- shared chart frame
function frame(svg, { x, y, xt, yt, xfmt, yfmt, w, h, m }) {
  svg.textContent = "";
  for (const v of yt) {
    el("line", { class: "gridl", x1: m.l, x2: w - m.r, y1: y(v), y2: y(v) }, svg);
    el("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end" }, svg).textContent = yfmt(v);
  }
  for (const v of xt) el("text", { x: x(v), y: h - m.b + 20, "text-anchor": "middle" }, svg).textContent = xfmt(v);
  el("line", { class: "axis", x1: m.l, x2: w - m.r, y1: h - m.b, y2: h - m.b }, svg);
}
function line(svg, pts, cls, dash) {
  const p = el("path", { class: cls, d: pts.map((q, i) => `${i ? "L" : "M"}${q[0].toFixed(1)},${q[1].toFixed(1)}`).join("") }, svg);
  if (dash) p.setAttribute("stroke-dasharray", dash);
  return p;
}
function drawIn(path) {
  if (reduce || path.getAttribute("stroke-dasharray")) return;
  const L = path.getTotalLength();
  path.style.strokeDasharray = L; path.style.strokeDashoffset = L;
  path.classList.add("draw");
  requestAnimationFrame(() => requestAnimationFrame(() => { path.style.strokeDashoffset = 0; }));
}

// ---------------------------------------------------------------- 2. zero-event floor
const zSvg = $("#zero-chart");
const zMap = (v) => Math.round(5 * 400 ** (v / 1000));
function zero(first) {
  const n = zMap(+$("#zero-slider").value);
  const u = zeroEventBound(n);
  tween($("#zero-u"), u, (v) => pct(v)); $("#zero-n").textContent = n; $("#zero-out").textContent = n;
  const w = 520, h = 300, m = { l: 52, r: 16, t: 10, b: 34 };
  const x = logScale(5, 2000, m.l, w - m.r), y = logScale(0.001, 0.6, h - m.b, m.t);
  frame(zSvg, { x, y, xt: [5, 10, 50, 100, 500, 2000], yt: [0.002, 0.01, 0.05, 0.2], xfmt: String, yfmt: (v) => pct(v, v < 0.01 ? 1 : 0), w, h, m });
  const ns = Array.from({ length: 80 }, (_, i) => 5 * 400 ** (i / 79));
  line(zSvg, ns.map((k) => [x(k), y(3 / k > 0.6 ? 0.6 : 3 / k)]), "mut", "4 5");
  const c = line(zSvg, ns.map((k) => [x(k), y(zeroEventBound(k))]), "acc");
  if (first) drawIn(c);
  el("line", { class: "gridl", x1: x(n), x2: x(n), y1: m.t, y2: h - m.b }, zSvg);
  el("circle", { class: "dot", cx: x(n), cy: y(u), r: 6 }, zSvg);
  el("text", { x: x(2000) - 4, y: y(3 / 2000) - 10, "text-anchor": "end" }, zSvg).textContent = "3/n";
}
$("#zero-slider").addEventListener("input", () => zero(false));
zero(true);
redraws.push(() => zero(false));

// ---------------------------------------------------------------- 3. calculator
const cSvg = $("#calc-chart");
let pending = false;
function calc() {
  pending = false;
  const N = +$("#c-N").value, nIn = $("#c-n");
  nIn.max = N;
  const p = +$("#c-p").value / 1000, n = Math.min(+nIn.value, N), t = +$("#c-t").value / 1000;
  $("#o-p").textContent = pct(p, 1); $("#o-n").textContent = n; $("#o-N").textContent = N; $("#o-t").textContent = pct(t, 1);
  const r = uniformPlan(p, n, N, t);
  tween($("#r-eu"), r.eu, (v) => pct(v)); tween($("#r-pb"), r.pBelow, (v) => v.toFixed(2));
  const dist = uniformDistribution(p, n, N);
  const w = 520, h = 140, m = { l: 8, r: 8, t: 8, b: 26 };
  const umax = Math.max(t * 1.6, ...dist.map((d) => d.u)) * 1.05;
  const x = linScale(0, umax, m.l, w - m.r), wmax = Math.max(...dist.map((d) => d.w));
  const y = linScale(0, wmax, h - m.b, m.t);
  cSvg.textContent = "";
  el("line", { class: "axis", x1: m.l, x2: w - m.r, y1: h - m.b, y2: h - m.b }, cSvg);
  for (const d of dist) {
    el("rect", { x: x(d.u) - 3, y: y(d.w), width: 6, height: h - m.b - y(d.w), rx: 2,
      fill: d.u < t ? cssv("--accent") : cssv("--line") }, cSvg);
  }
  el("line", { class: "ink", x1: x(t), x2: x(t), y1: m.t, y2: h - m.b, "stroke-dasharray": "3 4" }, cSvg);
  const left = x(t) - m.l > 90;
  el("text", { x: x(t) + (left ? -8 : 8), y: m.t + 12, "text-anchor": left ? "end" : "start" }, cSvg).textContent = `target ${pct(t, 1)}`;
  el("text", { x: w - m.r, y: h - 6, "text-anchor": "end" }, cSvg).textContent = "upper bound U →";
}
$(".controls").addEventListener("submit", (e) => e.preventDefault());
$$(".controls input").forEach((i) => i.addEventListener("input", () => { if (!pending) { pending = true; requestAnimationFrame(calc); } }));
calc();
redraws.push(calc);

// ---------------------------------------------------------------- 4. uniform or stratified
const dSvg = $("#design-chart");
const STYLE = { uniform: ["acc", null, "uniform"], neyman: ["ink", "7 5", "Neyman"], "min-upper": ["mut", "2 4", "min-upper"], "uits-greedy": ["mut", "9 4 2 4", "UI-TS greedy"] };
let combo = "ht-bonferroni-exact", metric = "eu", DATA = null;
function designs() {
  if (!DATA) return;
  const M = DATA.main, w = 900, h = 340, m = { l: 60, r: 20, t: 16, b: 36 };
  const x = logScale(22, 440, m.l, w - m.r);
  const y = metric === "eu" ? logScale(0.01, 1, h - m.b, m.t) : linScale(0, 1, h - m.b, m.t);
  frame(dSvg, { x, y, xt: [25, 50, 100, 200, 400], yt: metric === "eu" ? [0.01, 0.03, 0.1, 0.3, 1] : [0, 0.25, 0.5, 0.75, 1],
    xfmt: String, yfmt: (v) => (metric === "eu" ? pct(v, 0) : v.toFixed(2)), w, h, m });
  el("text", { x: w - m.r, y: h - m.b - 8, "text-anchor": "end" }, dSvg).textContent = "labels n →";
  const cx = x(M.crossing);
  el("line", { class: "gridl", x1: cx, x2: cx, y1: m.t, y2: h - m.b, "stroke-dasharray": "2 4" }, dSvg);
  el("text", { class: "long", x: cx - 10, y: m.t + 14, "text-anchor": "end" }, dSvg).textContent = `≈${Math.round(M.crossing)} labels: the best stratified option overtakes uniform →`;
  const sets = [["uniform", M.uniform], ...Object.entries(M.stratified[combo])];
  const tip = el("text", { class: "tip", x: m.l + 10, y: h - m.b - 12 }, dSvg);
  for (const [d, pts] of sets.reverse()) {
    const [cls, dash, label] = STYLE[d];
    const path = line(dSvg, pts.map((q) => [x(q.n), y(Math.max(q[metric], metric === "eu" ? 0.01 : 0))]), cls, dash);
    drawIn(path);
    for (const q of pts) {
      const g = el("g", { class: "pt", tabindex: 0, role: "img", "aria-label": `${label}, n = ${q.n}: ${metric === "eu" ? `E[U] ${pct(q.eu)}` : `P(U < 3%) ${q.pBelow.toFixed(2)}`}` }, dSvg);
      el("circle", { cx: x(q.n), cy: y(Math.max(q[metric], metric === "eu" ? 0.01 : 0)), r: d === "uniform" ? 5 : 4, fill: cssv(cls === "acc" ? "--accent" : cls === "ink" ? "--ink" : "--muted") }, g);
      const show = () => { tip.textContent = g.getAttribute("aria-label"); };
      g.addEventListener("mouseenter", show); g.addEventListener("focus", show);
    }
  }
}
$$(".tabs button").forEach((b) => b.addEventListener("click", () => {
  const key = b.dataset.combo ? "combo" : "metric";
  $$(`.tabs button[data-${key}]`).forEach((o) => o.setAttribute("aria-selected", String(o === b)));
  if (key === "combo") combo = b.dataset.combo; else metric = b.dataset.metric;
  designs();
}));
$(".tabs").addEventListener("keydown", (e) => {
  if (!["ArrowLeft", "ArrowRight"].includes(e.key)) return;
  const bs = $$(".tabs button"), i = bs.indexOf(document.activeElement);
  if (i < 0) return;
  bs[(i + (e.key === "ArrowRight" ? 1 : bs.length - 1)) % bs.length].focus();
});
redraws.push(designs);

// ---------------------------------------------------------------- 5. the H3 theorem region
const hSvg = $("#h3-chart");
const hMap = (v) => Math.round(10 * 100 ** (v / 1000));
function h3(first) {
  const n = hMap(+$("#h3-slider").value);
  const lo = zeroEventBound(n), hi = cpUpper(1, n, 0.05);
  tween($("#h3-band"), hi, () => `${pct(lo)} – ${pct(hi)}`); $("#h3-n").textContent = n; $("#h3-out").textContent = n;
  const w = 520, h = 300, m = { l: 52, r: 16, t: 10, b: 34 };
  const x = logScale(10, 1000, m.l, w - m.r), y = logScale(0.002, 0.5, h - m.b, m.t);
  frame(hSvg, { x, y, xt: [10, 30, 100, 300, 1000], yt: [0.003, 0.01, 0.03, 0.1, 0.3], xfmt: String, yfmt: (v) => pct(v, v < 0.01 ? 1 : 0), w, h, m });
  const ns = Array.from({ length: 60 }, (_, i) => 10 * 100 ** (i / 59));
  const up = ns.map((k) => [x(k), y(cpUpper(1, k, 0.05))]), dn = ns.map((k) => [x(k), y(zeroEventBound(k))]);
  el("path", { class: "band", d: `M${up.map((q) => q.join(",")).join("L")}L${dn.reverse().map((q) => q.join(",")).join("L")}Z` }, hSvg);
  const a = line(hSvg, ns.map((k) => [x(k), y(cpUpper(1, k, 0.05))]), "acc");
  const b = line(hSvg, ns.map((k) => [x(k), y(zeroEventBound(k))]), "acc");
  if (first) { drawIn(a); drawIn(b); }
  el("line", { class: "gridl", x1: x(n), x2: x(n), y1: m.t, y2: h - m.b }, hSvg);
  el("text", { x: x(14), y: y(0.4) }, hSvg).textContent = "conjecture";
  el("text", { x: x(400), y: y(0.0045) }, hSvg).textContent = "vacuous";
  el("text", { x: x(n) + 6, y: y(Math.sqrt(lo * hi)) + 4, fill: cssv("--ink") }, hSvg).textContent = "theorem";
}
$("#h3-slider").addEventListener("input", () => h3(false));
h3(true);
redraws.push(() => h3(false));

// ---------------------------------------------------------------- 6. real data (only if analysed)
function petri() {
  if (!DATA || !DATA.petri) return;
  $("#petri").hidden = false;
  $('.rail a[href="#petri"]').hidden = false;
  const body = $("#petri-body");
  for (const [dim, r] of Object.entries(DATA.petri.dimensions)) {
    const div = document.createElement("div");
    div.className = "petri-dim";
    const b = Object.entries(r.upper_bounds).map(([k, u]) => `${k}: ${pct(u, 1)} (${r.E1_coverage_check[k] || "not checkable"})`).join(" · ");
    const s = r.judge.sens, sp = r.judge.spec;
    const rate = (q) => (q.ci_envelope
      ? `${pct(q.estimate_range[0], 0)}–${pct(q.estimate_range[1], 0)} [${pct(q.ci_envelope[0], 0)}, ${pct(q.ci_envelope[1], 0)}]`
      : "undefined");
    div.innerHTML = `<h3 class="kicker">${dim}</h3><p>${r.n_used} labels, ${r.positives_in_design} positive. ${b}.</p><p class="why">Judge sensitivity ${rate(s)}, specificity ${rate(sp)} (95% CP).</p>`;
    body.appendChild(div);
  }
}

fetch("data.json").then((r) => r.json()).then((d) => { DATA = d; designs(); petri(); }).catch(() => {});
