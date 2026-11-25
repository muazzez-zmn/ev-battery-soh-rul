// node --test tests/  (Node ≥ 22.18; TypeScript tipleri doğrudan çalıştırılır)
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { firstSustainedCrossing, LIMITS, predictRul, readCellCsv, sohOf } from "../lib/battery.ts";

const SAMPLE = readFileSync(new URL("../public/ornek-sentetik-hucre.csv", import.meta.url), "utf8");
const csv = (rows: string[]) => rows.join("\n");
const linear = (n: number, fadePerCycle: number, start = 1.1) =>
  ["cycle,discharge_capacity_Ah", ...Array.from({ length: n }, (_, i) => `${i + 1},${(start * (1 - fadePerCycle * i)).toFixed(6)}`)];

// ------------------------------------------------------------------ okuma ve doğrulama

test("örnek dosya hatasız okunur", () => {
  const r = readCellCsv(SAMPLE, 1.1);
  assert.equal(r.issues.filter((i) => i.level === "error").length, 0);
  assert.ok(r.data && r.data.cycles.length > 400 && r.data.temperatureC);
});

test("eksik kapasite kolonu açıklamalı hata verir", () => {
  const r = readCellCsv(csv(["cycle,voltage_V", "1,3.3"]), 1.1);
  assert.equal(r.data, null);
  assert.equal(r.issues[0].code, "missing_capacity");
});

test("Ah kolonunda mAh değerleri yakalanır", () => {
  const rows = linear(50, 0.001).map((l, i) => (i === 0 ? l : l.replace(/,(.*)$/, (_, q) => "," + (Number(q) * 1000).toFixed(1))));
  const r = readCellCsv(csv(rows), 1.1);
  assert.equal(r.data, null);
  assert.equal(r.issues.at(-1)!.code, "unit_mah");
});

test("_mAh adlı kolon Ah'ye çevrilir", () => {
  const rows = ["cycle,discharge_capacity_mAh", ...Array.from({ length: 40 }, (_, i) => `${i + 1},${1100 - i}`)];
  const r = readCellCsv(csv(rows), 1.1);
  assert.ok(r.data?.convertedFromMah);
  assert.equal(r.data!.capacityAh[0], 1.1);
});

test("yetersiz geçmiş yanlış sonuç yerine açıklama verir", () => {
  const r = readCellCsv(csv(linear(LIMITS.minHistory - 1, 0.001)), 1.1);
  assert.equal(r.data, null);
  assert.equal(r.issues.at(-1)!.code, "short_history");
});

test("noktalı virgül ve ondalık virgül (Türkçe Excel) okunur", () => {
  const rows = ["döngü;kapasite_Ah", ...Array.from({ length: 35 }, (_, i) => `${i + 1};${(1.1 - i * 0.001).toFixed(3).replace(".", ",")}`)];
  const r = readCellCsv(csv(rows), 1.1);
  assert.ok(r.data);
  assert.equal(r.data!.capacityAh[1], 1.099);
});

test("noktalı virgüllü ama ondalık noktalı dosya da doğru okunur", () => {
  const rows = ["cycle;discharge_capacity_Ah", ...Array.from({ length: 35 }, (_, i) => `${i + 1};${(1.1 - i * 0.001).toFixed(4)}`)];
  const r = readCellCsv(csv(rows), 1.1);
  assert.equal(r.data!.capacityAh[1], 1.099);
});

test("tekrarlanan döngü hata, sırasız döngü uyarı", () => {
  const dup = linear(40, 0.001); dup.push("40,1.0");
  assert.equal(readCellCsv(csv(dup), 1.1).issues.at(-1)!.code, "duplicate_cycle");
  const uns = linear(40, 0.001); [uns[1], uns[2]] = [uns[2], uns[1]];
  const r = readCellCsv(csv(uns), 1.1);
  assert.ok(r.data && r.issues.some((i) => i.code === "unsorted"));
  assert.deepEqual(r.data!.cycles.slice(0, 3), [1, 2, 3]);
});

test("büyük dosya reddedilir", () => {
  assert.equal(readCellCsv("cycle,capacity_Ah\n1,1", 1.1, LIMITS.maxBytes + 1).issues[0].code, "file_too_large");
});

// ------------------------------------------------------------------ EOL kuralı: Python ile aynı

test("EOL kuralı src/targets.py ile birebir aynı (altın değerler)", () => {
  const g = JSON.parse(readFileSync(new URL("./fixtures/eol_golden.json", import.meta.url), "utf8"));
  for (const k of g.cases) {
    const r = firstSustainedCrossing(sohOf(g.curves[k.cell], 1.1), k.threshold, k.persistence);
    assert.equal(r.pos === null ? null : r.pos + 1, k.eol, JSON.stringify(k));
    assert.equal(r.atEnd, k.atEnd, JSON.stringify(k));
  }
  assert.ok(g.cases.some((k: { eol: number | null }) => k.eol === null), "sansürlü vaka da kapsanmalı");
});

// ------------------------------------------------------------------ referans RUL modeli

test("doğrusal bozulmada EOL doğru ileri taşınır ve aralık nokta tahmini kapsar", () => {
  // SOH = 100·(1 − 0,0005·i) → %80'e i = 400'de (döngü 401) iner
  const data = readCellCsv(csv(linear(200, 0.0005)), 1.1).data!;
  const p = predictRul(data, 1.1);
  assert.equal(p.status, "ok");
  assert.ok(Math.abs(p.eolCycle! - 401) <= 2, `eol=${p.eolCycle}`);
  assert.equal(p.rul, p.eolCycle! - 200);
  assert.ok(p.rulLow! <= p.rul! && p.rul! <= p.rulHigh!);
});

test("geçmiş tahmin anında kesilir; sonrası gerçek değerle karşılaştırılır", () => {
  const data = readCellCsv(SAMPLE, 1.1).data!;
  const p = predictRul(data, 1.1, { predictionCycle: 200 });
  assert.equal(p.nowCycle, 200);
  assert.ok(p.actual && p.actual.eolCycle !== null);
  assert.equal(p.actual!.error, p.rul! - p.actual!.rul!);
});

test("ömür sonuna ulaşmış hücre", () => {
  const data = readCellCsv(csv(linear(500, 0.0005)), 1.1).data!;
  const p = predictRul(data, 1.1);
  assert.equal(p.status, "eol_reached");
  assert.equal(p.rul, 0);
});

test("bozulma yoksa tahmin uydurulmaz", () => {
  const rows = ["cycle,capacity_Ah", ...Array.from({ length: 60 }, (_, i) => `${i + 1},${(1.05 + (i % 3) * 0.001).toFixed(4)}`)];
  const p = predictRul(readCellCsv(csv(rows), 1.1).data!, 1.1);
  assert.equal(p.status, "no_degradation");
  assert.equal(p.rul, null);
});

test("tahmin deterministiktir", () => {
  const data = readCellCsv(SAMPLE, 1.1).data!;
  assert.deepEqual(predictRul(data, 1.1, { predictionCycle: 250 }), predictRul(data, 1.1, { predictionCycle: 250 }));
});
