import { test } from "node:test";
import assert from "node:assert/strict";
import { assess, DEFAULTS, FLEET, fromQuery, habitModel, projection, toQuery, validate, type OwnerInput } from "../lib/owner.ts";

const base = (o: Partial<OwnerInput> = {}): OwnerInput => ({ ...DEFAULTS, ...o });

test("alışkanlık oranları kaynak değerleriyle aynı", () => {
  const mild = { climate: "mild" as const, idleExtreme: "rarely" as const, km: 10000, ageYears: 1 };
  assert.equal(habitModel(base({ ...mild, dc: "rare" })).rate, FLEET.lowDcRate);
  assert.equal(habitModel(base({ ...mild, dc: "sometimes" })).rate, FLEET.highDcRate);
  assert.equal(habitModel(base({ ...mild, dc: "often" })).rate, FLEET.highPowerDcRate);
  assert.equal(habitModel(base({ ...mild, dc: "rare", climate: "hot" })).rate, FLEET.lowDcRate + FLEET.hotClimatePenalty);
  assert.equal(habitModel(base({ ...mild, dc: "rare", annualKm: 30000 })).rate, FLEET.lowDcRate + FLEET.highUsePenalty);
});

test("ölçüm yoksa 8 yıllık ortalama araç yaklaşık %80 civarında (Geotab: 8 yılda ~%81,6)", () => {
  const a = assess(base({ ageYears: 8, km: 8 * 12000, dc: "sometimes", climate: "mild", idleExtreme: "rarely" }));
  assert.equal(a.status, "estimated");
  assert.equal(a.sohConfidence, "düşük");
  assert.ok(Math.abs(a.soh - 80) <= 1, String(a.soh));
});

test("bildirilen SOH ile %80'e kalan süre tutarlı", () => {
  const a = assess(base({ ageYears: 3, km: 45000, sohSource: "reported", sohReported: 94 }));
  assert.equal(a.soh, 94);
  assert.ok(a.yearsTo80! > 0);
  assert.ok(Math.abs(a.soh - a.rate * a.yearsTo80! - 80) < 0.2);
  assert.ok(a.yearsTo80Low! <= a.yearsTo80! && a.yearsTo80! <= a.yearsTo80High!);
});

test("menzilden SOH hesaplanır", () => {
  const a = assess(base({ sohSource: "range", rangeNew: 400, rangeNow: 360 }));
  assert.equal(a.soh, 90);
  assert.equal(a.sohConfidence, "orta");
  assert.deepEqual(a.range, { now: 360, at80: 320 });
});

test("durum: yaşına göre hızlı yıpranma uyarısı", () => {
  assert.equal(assess(base({ ageYears: 2, sohSource: "reported", sohReported: 97 })).status, "excellent");
  assert.equal(assess(base({ ageYears: 4, sohSource: "reported", sohReported: 89 })).status, "good");
  assert.equal(assess(base({ ageYears: 3, sohSource: "reported", sohReported: 88 })).status, "below");
  assert.equal(assess(base({ ageYears: 3, sohSource: "reported", sohReported: 80 })).status, "attention");
});

test("garanti: eşiğin altında ve garanti sürüyorsa servise yönlendirir", () => {
  const a = assess(base({ ageYears: 5, km: 80000, sohSource: "reported", sohReported: 68 }));
  assert.ok(a.warranty.belowNow);
  assert.equal(a.statusTitle, "Garanti eşiğinin altında");
  const old = assess(base({ ageYears: 10, km: 150000, sohSource: "reported", sohReported: 68 }));
  assert.equal(old.warranty.endsBy, "expired");
  assert.equal(old.warranty.belowNow, false);
});

test("garanti km ile de dolabilir", () => {
  const a = assess(base({ ageYears: 2, km: 140000 }));
  assert.equal(a.warranty.endsBy, "km");
  assert.ok(a.warranty.remainingYears < 1);
});

test("iyileştirilmiş alışkanlık hiçbir zaman daha kötü değil; iyi alışkanlıkta öneri çıkmaz", () => {
  const a = assess(base({ dc: "often", idleExtreme: "often", sohSource: "reported", sohReported: 92 }));
  assert.ok(a.improved && a.improved.rate < a.rate && a.improved.gainYears! > 0);
  const b = assess(base({ dc: "rare", idleExtreme: "rarely" }));
  assert.equal(b.improved, null);
});

test("LFP'de %100 şarj kötü sayılmaz, NMC'de sayılır", () => {
  const v = (c: "lfp" | "nmc") => habitModel(base({ chemistry: c, chargeLimit: "100" })).habits.find((h) => h.key === "chargeLimit")!.verdict;
  assert.equal(v("lfp"), "good");
  assert.equal(v("nmc"), "bad");
});

test("doğrulama: eksik ve yanlış girdiler", () => {
  assert.ok(validate(base({ sohSource: "reported" })).some((x) => x.field === "sohReported" && x.level === "error"));
  assert.ok(validate(base({ sohSource: "reported", sohReported: 30 })).some((x) => x.field === "sohReported"));
  assert.ok(validate(base({ sohSource: "range", rangeNew: 400 })).some((x) => x.field === "rangeNow"));
  assert.ok(validate(base({ ageYears: -1 })).some((x) => x.field === "ageYears"));
  assert.ok(validate(base({ ageYears: 1, km: 150000 })).some((x) => x.level === "warning"));
  assert.equal(validate(base()).length, 0);
});

test("URL'ye yazılıp geri okunur; bilinmeyen değerler yok sayılır", () => {
  const i = base({ ageYears: 4.5, km: 61000, sohSource: "reported", sohReported: 91.5, chemistry: "lfp", dc: "often", climate: "hot" });
  assert.deepEqual(fromQuery(toQuery(i)), i);
  assert.equal(fromQuery("foo=1"), null);
  assert.equal(fromQuery("ageYears=2&km=1&dc=hack")!.dc, DEFAULTS.dc);
});

test("projeksiyon tutarlı ve sınırlı", () => {
  const i = base({ sohSource: "reported", sohReported: 93 });
  const a = assess(i); const p = projection(i, a);
  assert.equal(p.mid[0].soh, a.soh);
  assert.ok(p.horizon <= 25 && p.horizon >= i.warrantyYears);
  for (let k = 0; k < p.mid.length; k++) assert.ok(p.low[k].soh <= p.mid[k].soh && p.mid[k].soh <= p.high[k].soh);
});

test("km biçimi kısa menzilleri sıfıra yuvarlamaz", async () => {
  const { fmtKm } = await import("../lib/owner.ts");
  assert.equal(fmtKm(450), "450 km");
  assert.equal(fmtKm(131234), "131.000 km");
});
