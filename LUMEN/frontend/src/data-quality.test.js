import { readFileSync } from "node:fs";
import test from "node:test";
import assert from "node:assert/strict";

const app = readFileSync(new URL("./App.tsx", import.meta.url), "utf8");

test("data quality panel identifies the actual data source", () => {
  assert.match(app, /<dt>Readings<\/dt><dd>\{sample \? 'Demo data' : 'Database-backed'\}<\/dd>/);
  assert.doesNotMatch(app, /<dt>Meter connection<\/dt><dd>Not connected<\/dd>/);
});

test("data quality panel reflects whether a tariff estimate is configured", () => {
  assert.match(app, /<dt>Tariff<\/dt><dd>\{summary\.cost_estimate_available \? 'Configured flat rate' : 'Not configured'\}<\/dd>/);
  assert.doesNotMatch(app, /<dt>Tariff<\/dt><dd>Not configured<\/dd>/);
});
