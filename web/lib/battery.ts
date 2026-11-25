// Batarya döngü verisi: CSV okuma, doğrulama, SOH/EOL ve referans RUL tahmini.
// Kurallar Python tarafındaki src/targets.py (#8) ile aynıdır; tests/battery.test.ts ve
// Python testleri ikisinin aynı sonucu verdiğini doğrular.

export const LIMITS = { maxBytes: 5_000_000, maxRows: 20_000, minHistory: 30 } as const;

export type Level = "error" | "warning";
export interface Issue { level: Level; code: string; message: string }

export interface CellData {
  cycles: number[];
  capacityAh: number[];
  temperatureC: (number | null)[] | null;
  capacityColumn: string;
  convertedFromMah: boolean;
}

export interface ParseResult { data: CellData | null; issues: Issue[]; headers: string[]; preview: string[][] }

const CYCLE_COLS = ["cycle", "cycle_index", "döngü", "dongu", "label_cycle"];
const CAP_AH_COLS = ["discharge_capacity_ah", "capacity_ah", "kapasite_ah", "qd", "discharge_capacity"];
const CAP_MAH_COLS = ["discharge_capacity_mah", "capacity_mah", "kapasite_mah"];
const TEMP_COLS = ["temperature_c", "temperature_max_c", "temperature_mean_c", "sicaklik_c", "sıcaklık_c"];

const trNum = (x: number, d = 3) => x.toLocaleString("tr-TR", { maximumFractionDigits: d });
const norm = (h: string) => h.trim().toLowerCase().replace(/^\uFEFF/, "").replace(/\s+/g, "_");

/** Virgül veya noktalı virgül ayraçlı CSV. Noktalı virgüllü dosyalarda ondalık virgül de kabul edilir. */
export function parseCsv(text: string): { headers: string[]; rows: string[][]; delimiter: string } {
  const lines = text.replace(/\r\n?/g, "\n").split("\n").filter((l) => l.trim() !== "");
  if (!lines.length) return { headers: [], rows: [], delimiter: "," };
  const delimiter = (lines[0].match(/;/g)?.length ?? 0) > (lines[0].match(/,/g)?.length ?? 0) ? ";" : ",";
  const split = (l: string) => l.split(delimiter).map((c) => c.trim().replace(/^"(.*)"$/, "$1"));
  return { headers: split(lines[0]), rows: lines.slice(1).map(split), delimiter };
}

function toNumber(s: string, delimiter: string): number {
  if (s === "" || s == null) return NaN;
  // Noktalı virgüllü dosyada ondalık virgül varsa noktalar binlik ayraçtır; yoksa nokta ondalıktır.
  const t = delimiter === ";" && s.includes(",") ? s.replace(/\./g, "").replace(",", ".") : s;
  return Number(t);
}

/** CSV metnini okur, kolonları eşler, birimleri kontrol eder. Hata varsa data null döner. */
export function readCellCsv(text: string, nominalAh: number, sizeBytes = text.length): ParseResult {
  const issues: Issue[] = [];
  const err = (code: string, message: string) => issues.push({ level: "error", code, message });
  const warn = (code: string, message: string) => issues.push({ level: "warning", code, message });

  if (sizeBytes > LIMITS.maxBytes) {
    err("file_too_large", `Dosya ${trNum(sizeBytes / 1e6, 1)} MB. En fazla ${LIMITS.maxBytes / 1e6} MB yüklenebilir; döngü özeti (döngü başına bir satır) yeterlidir.`);
    return { data: null, issues, headers: [], preview: [] };
  }
  const { headers, rows, delimiter } = parseCsv(text);
  const preview = rows.slice(0, 8);
  if (!headers.length || !rows.length) {
    err("empty", "Dosyada başlık satırı ve en az bir veri satırı bulunmalı.");
    return { data: null, issues, headers, preview };
  }
  if (rows.length > LIMITS.maxRows) {
    err("too_many_rows", `${rows.length} satır var. Döngü başına bir satır bekleniyor (en fazla ${LIMITS.maxRows}); ham zaman serisi yerine döngü özeti yükleyin.`);
    return { data: null, issues, headers, preview };
  }
  const h = headers.map(norm);
  const find = (names: string[]) => h.findIndex((x) => names.includes(x));
  const iCycle = find(CYCLE_COLS);
  let iCap = find(CAP_AH_COLS);
  const iMah = find(CAP_MAH_COLS);
  const iTemp = find(TEMP_COLS);
  if (iCycle < 0) err("missing_cycle", "Döngü kolonu bulunamadı. Beklenen adlardan biri: cycle, cycle_index, döngü.");
  if (iCap < 0 && iMah < 0) err("missing_capacity", "Kapasite kolonu bulunamadı. Ah için discharge_capacity_Ah veya capacity_Ah; mAh için discharge_capacity_mAh kullanın.");
  if (issues.some((i) => i.level === "error")) return { data: null, issues, headers, preview };

  const fromMah = iCap < 0;
  if (fromMah) iCap = iMah;
  const badRows: number[] = [];
  const recs: { c: number; q: number; t: number | null }[] = [];
  rows.forEach((r, k) => {
    const c = toNumber(r[iCycle], delimiter);
    let q = toNumber(r[iCap], delimiter);
    const t = iTemp >= 0 ? toNumber(r[iTemp], delimiter) : NaN;
    if (!Number.isFinite(c) || !Number.isFinite(q)) { badRows.push(k + 2); return; }
    if (fromMah) q /= 1000;
    recs.push({ c, q, t: Number.isFinite(t) ? t : null });
  });
  if (badRows.length) {
    const msg = `${badRows.length} satırda döngü veya kapasite sayı değil (ör. satır ${badRows.slice(0, 3).join(", ")}).`;
    if (badRows.length > rows.length * 0.05) { err("non_numeric", msg); return { data: null, issues, headers, preview }; }
    warn("non_numeric", msg + " Bu satırlar atlandı.");
  }
  const seen = new Set<number>();
  if (recs.some((r) => (seen.has(r.c) ? true : (seen.add(r.c), false)))) {
    err("duplicate_cycle", "Aynı döngü numarası birden fazla satırda var. Her döngü tek satır olmalı.");
    return { data: null, issues, headers, preview };
  }
  if (recs.some((r, k) => k > 0 && r.c < recs[k - 1].c)) {
    recs.sort((a, b) => a.c - b.c);
    warn("unsorted", "Satırlar döngü sırasında değildi; döngü numarasına göre sıralandı.");
  }
  if (recs.some((r) => r.q <= 0)) {
    err("nonpositive_capacity", "Sıfır veya negatif kapasite var. Deşarj kapasitesi pozitif olmalı.");
    return { data: null, issues, headers, preview };
  }
  const caps = recs.map((r) => r.q);
  const med = median(caps);
  if (!fromMah && med > 20 * nominalAh) {
    err("unit_mah", `Kapasite medyanı ${trNum(med, 0)}; nominal ${trNum(nominalAh)} Ah iken bu değer mAh gibi görünüyor. Kolon adını "discharge_capacity_mAh" yapın veya değerleri Ah'ye çevirin.`);
    return { data: null, issues, headers, preview };
  }
  if (med > 1.3 * nominalAh || med < 0.3 * nominalAh) {
    warn("nominal_mismatch", `Kapasite medyanı ${trNum(med)} Ah, girilen nominal kapasite ${trNum(nominalAh)} Ah. Nominal değeri kontrol edin; SOH buna göre hesaplanır.`);
  }
  if (recs.length < LIMITS.minHistory) {
    err("short_history", `${recs.length} döngü var. Güvenilir bir eğilim için en az ${LIMITS.minHistory} döngü gerekir.`);
    return { data: null, issues, headers, preview };
  }
  const hasTemp = recs.some((r) => r.t !== null);
  return {
    data: {
      cycles: recs.map((r) => r.c), capacityAh: caps, temperatureC: hasTemp ? recs.map((r) => r.t) : null,
      capacityColumn: headers[iCap], convertedFromMah: fromMah,
    },
    issues, headers, preview,
  };
}

// ------------------------------------------------------------------ hedefler (#8 ile aynı)

export function median(a: number[]): number {
  const s = [...a].sort((x, y) => x - y), m = s.length >> 1;
  return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2;
}

/** SOH'un eşiğin altına inip `persistence` geçerli döngü boyunca altında kaldığı ilk konum. */
export function firstSustainedCrossing(soh: number[], threshold: number, persistence: number): { pos: number | null; atEnd: boolean } {
  for (let i = 0; i < soh.length; i++) {
    if (!(soh[i] < threshold)) continue;
    const end = Math.min(soh.length, i + persistence);
    let ok = true;
    for (let j = i; j < end; j++) if (!(soh[j] < threshold)) { ok = false; break; }
    if (ok) return { pos: i, atEnd: end - i < persistence };
  }
  return { pos: null, atEnd: false };
}

export const sohOf = (caps: number[], qref: number) => caps.map((q) => (100 * q) / qref);

// ------------------------------------------------------------------ referans RUL modeli

export interface PredictOptions { thresholdPct?: number; persistence?: number; predictionCycle?: number; draws?: number; seed?: number }

export interface Prediction {
  status: "ok" | "eol_reached" | "no_degradation";
  nowCycle: number;
  sohNow: number;
  model: "linear" | "exponential" | null;
  eolCycle: number | null;            // tahmin edilen (veya gözlenen) EOL döngüsü
  rul: number | null;                  // eolCycle − nowCycle
  rulLow: number | null;               // %10
  rulHigh: number | null;              // %90; Infinity olabilir
  fitRmsePct: number | null;
  forecast: { cycle: number; soh: number }[];
  actual: { eolCycle: number | null; rul: number | null; error: number | null } | null;
  message: string;
}

function lsq(x: number[], y: number[]): { a: number; b: number } {
  const n = x.length, mx = x.reduce((s, v) => s + v, 0) / n, my = y.reduce((s, v) => s + v, 0) / n;
  let sxy = 0, sxx = 0;
  for (let i = 0; i < n; i++) { sxy += (x[i] - mx) * (y[i] - my); sxx += (x[i] - mx) ** 2; }
  const b = sxx === 0 ? 0 : sxy / sxx;
  return { a: my - b * mx, b };
}

/** Deterministik sözde rastgele sayı üreteci (bootstrap tekrarlanabilir olsun diye). */
function lcg(seed: number) { let s = seed % 2147483647 || 1; return () => (s = (s * 16807) % 2147483647) / 2147483647; }

const quantile = (a: number[], p: number) => { const s = [...a].sort((x, y) => x - y); return s[Math.min(s.length - 1, Math.max(0, Math.round(p * (s.length - 1))))]; };

/**
 * Kapasite geçmişine doğrusal ve üstel bozulma eğrisi uydurur, daha iyi uyanı seçer ve
 * SOH'un eşiğe ineceği döngüyü ileri taşır. Belirsizlik, kalıntı bootstrap'ı ile verilir.
 * Bu bir makine öğrenmesi modeli değil, şeffaf bir referans modeldir (#12).
 */
export function predictRul(data: CellData, nominalAh: number, opts: PredictOptions = {}): Prediction {
  const thr = opts.thresholdPct ?? 80, pers = opts.persistence ?? 3, draws = opts.draws ?? 300;
  const lastCycle = data.cycles[data.cycles.length - 1];
  const nowCycle = Math.min(opts.predictionCycle ?? lastCycle, lastCycle);
  const idx = data.cycles.findIndex((c) => c > nowCycle);
  const hEnd = idx < 0 ? data.cycles.length : idx;
  const x = data.cycles.slice(0, hEnd), soh = sohOf(data.capacityAh.slice(0, hEnd), nominalAh);
  const allSoh = sohOf(data.capacityAh, nominalAh);
  const sohNow = median(soh.slice(-5));

  const full = firstSustainedCrossing(allSoh, thr, pers);
  const actualEol = full.pos === null ? null : data.cycles[full.pos];
  const hasFuture = hEnd < data.cycles.length;
  const actual = hasFuture ? { eolCycle: actualEol, rul: actualEol === null ? null : actualEol - nowCycle, error: null as number | null } : null;

  const hist = firstSustainedCrossing(soh, thr, pers);
  if (hist.pos !== null && !hist.atEnd) {
    return { status: "eol_reached", nowCycle, sohNow, model: null, eolCycle: x[hist.pos], rul: 0, rulLow: 0, rulHigh: 0,
      fitRmsePct: null, forecast: [], actual, message: `Hücre ${x[hist.pos]}. döngüde %${thr} eşiğinin altına indi ve orada kaldı; ömür sonuna ulaşılmış.` };
  }

  const w = Math.max(LIMITS.minHistory, Math.round(x.length * 0.4));
  const xs = x.slice(-w), ys = soh.slice(-w);
  const lin = lsq(xs, ys);
  const ex = lsq(xs, ys.map((v) => Math.log(v)));
  const rmse = (f: (c: number) => number) => Math.sqrt(xs.reduce((s, c, i) => s + (f(c) - ys[i]) ** 2, 0) / xs.length);
  const fLin = (c: number) => lin.a + lin.b * c, fExp = (c: number) => Math.exp(ex.a + ex.b * c);
  const useExp = rmse(fExp) < rmse(fLin);
  const model = useExp ? "exponential" : "linear";
  const f = useExp ? fExp : fLin;
  const slope = useExp ? ex.b : lin.b;
  const cross = (a: number, b: number): number => (b >= 0 ? Infinity : useExp ? (Math.log(thr) - a) / b : (thr - a) / b);

  if (slope >= 0) {
    return { status: "no_degradation", nowCycle, sohNow, model, eolCycle: null, rul: null, rulLow: null, rulHigh: null,
      fitRmsePct: rmse(f), forecast: [], actual, message: "Son döngülerde kapasite düşüşü görülmüyor; eşiğe ne zaman ulaşılacağı bu geçmişten kestirilemez." };
  }
  const eol = Math.max(nowCycle, cross(useExp ? ex.a : lin.a, slope));
  const resid = xs.map((c, i) => ys[i] - f(c));
  const rnd = lcg(opts.seed ?? 42);
  const sims: number[] = [];
  for (let d = 0; d < draws; d++) {
    const yb = xs.map((c, i) => f(c) + resid[Math.floor(rnd() * resid.length)]);
    const p = useExp ? lsq(xs, yb.map((v) => Math.log(Math.max(v, 1e-6)))) : lsq(xs, yb);
    sims.push(Math.max(nowCycle, cross(p.a, p.b)) - nowCycle);
  }
  const rul = Math.round(eol - nowCycle);
  const forecast: { cycle: number; soh: number }[] = [];
  const stop = Math.min(eol + Math.max(20, 0.1 * (eol - x[0])), nowCycle + 20 * (x.length + 1));
  const step = Math.max(1, Math.round((stop - nowCycle) / 120));
  for (let c = nowCycle; c <= stop; c += step) forecast.push({ cycle: c, soh: f(c) });
  if (actual && actual.rul !== null) actual.error = rul - actual.rul;
  return {
    status: "ok", nowCycle, sohNow, model, eolCycle: Math.round(eol), rul,
    rulLow: Math.round(quantile(sims, 0.1)), rulHigh: quantile(sims, 0.9) === Infinity ? Infinity : Math.round(quantile(sims, 0.9)),
    fitRmsePct: rmse(f), forecast, actual,
    message: `Son ${xs.length} döngüye ${useExp ? "üstel" : "doğrusal"} bozulma eğrisi uyduruldu ve %${thr} eşiğine kadar ileri taşındı.`,
  };
}
