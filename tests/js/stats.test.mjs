// node --test tests/js: the site's JavaScript against Python reference values.
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { cpUpper, hypergeomUpper, uniformPlan, zeroEventBound } from "../../site/stats.js";

const ref = JSON.parse(readFileSync(new URL("./reference.json", import.meta.url)));
const close = (got, want, what) => {
  const err = want === 0 ? Math.abs(got) : Math.abs(got - want) / Math.abs(want);
  assert.ok(err < 1e-9, `${what}: got ${got}, want ${want}, relative error ${err}`);
};

test("Clopper-Pearson upper bound: 500 random points", () => {
  assert.equal(ref.cp.length, 500);
  for (const r of ref.cp) close(cpUpper(r.k, r.n, r.alpha), r.upper, `cp(${r.k}, ${r.n}, ${r.alpha})`);
});

test("exact hypergeometric upper bound: 500 random points", () => {
  assert.equal(ref.hypergeom.length, 500);
  for (const r of ref.hypergeom) {
    assert.equal(hypergeomUpper(r.x, r.n, r.N, r.alpha), r.upper, `hyp(${r.x}, ${r.n}, ${r.N}, ${r.alpha})`);
  }
});

test("uniform design E[U] and P(U < target): 500 random points", () => {
  assert.equal(ref.plan.length, 500);
  for (const r of ref.plan) {
    const out = uniformPlan(r.p, r.n, r.N, r.target);
    close(out.eu, r.eu, `E[U](${r.p}, ${r.n}, ${r.N})`);
    close(out.pBelow, r.pBelow, `P(U<t)(${r.p}, ${r.n}, ${r.N}, ${r.target})`);
  }
});

test("zero-event bound equals CP with k = 0", () => {
  for (const n of [1, 7, 50, 400, 5000]) close(zeroEventBound(n), cpUpper(0, n, 0.05), `n=${n}`);
});
