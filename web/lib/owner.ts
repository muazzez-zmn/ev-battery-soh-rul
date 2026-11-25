// Araç sahibi için batarya sağlığı değerlendirmesi.
//
// Bu modül laboratuvar hücre verisiyle eğitilen modellerden (lib/battery.ts, src/) ayrıdır:
// araç sahibinin elinde döngü verisi olmadığı için, gerçek araç filolarından derlenmiş yıllık
// kapasite kaybı oranlarını (Geotab 2025 EV Battery Health çalışması) kullanıcının kendi ölçümüyle
// birleştirir. Sonuç bir teşhis değil, şeffaf varsayımlara dayalı bir tahmindir.

export type Chemistry = "nmc" | "lfp" | "unknown";
export type SohSource = "reported" | "range" | "unknown";
export type DcLevel = "rare" | "sometimes" | "often";
export type ChargeLimit = "80" | "90" | "100";
export type IdleExtreme = "rarely" | "sometimes" | "often";
export type Climate = "mild" | "hot" | "cold";
export type Parking = "garage" | "outdoor";

export interface OwnerInput {
  ageYears: number;
  km: number;
  annualKm?: number;
  chemistry: Chemistry;
  sohSource: SohSource;
  sohReported?: number;
  rangeNew?: number;
  rangeNow?: number;
  dc: DcLevel;
  chargeLimit: ChargeLimit;
  idleExtreme: IdleExtreme;
  climate: Climate;
  parking: Parking;
  warrantyYears: number;
  warrantyKm: number;
  warrantySoh: number;
}

export const DEFAULTS: OwnerInput = {
  ageYears: 3, km: 45000, chemistry: "unknown", sohSource: "unknown",
  dc: "sometimes", chargeLimit: "90", idleExtreme: "rarely", climate: "mild", parking: "outdoor",
  warrantyYears: 8, warrantyKm: 160000, warrantySoh: 70,
};

/** Kaynaklı sabitler (Geotab, 2025 analizi; 22 700+ araç, 21 model). */
export const FLEET = {
  averageRate: 2.3,     // %/yıl, tüm araçların ortalaması
  lowDcRate: 1.5,       // %/yıl, oturumların %12'sinden azı DC hızlı şarj
  highDcRate: 2.5,      // %/yıl, oturumların %12'sinden fazlası DC hızlı şarj
  highPowerDcRate: 3.0, // %/yıl, ağırlıklı olarak 100 kW üstü DC
  hotClimatePenalty: 0.4, // %/yıl, günlerin %35'inden fazlası 25 °C üstü
  highUsePenalty: 0.8,  // %/yıl, en yoğun kullanım grubu ile en düşük grup farkı
};

/** Kaynakta sayısal karşılığı olmayan, bizim koyduğumuz varsayımlar. Sonuç sayfasında listelenir. */
export const ASSUMPTIONS = {
  midUsePenalty: 0.4,      // yıllık 15–25 bin km: düşük ve yüksek kullanım arasının ortası
  idleOftenPenalty: 0.3,   // araç sık sık uzun süre çok dolu ya da çok boş bekliyor
  idleSometimesPenalty: 0.1,
  lfpIdleFactor: 0.5,      // LFP yüksek doluluğa NMC'den daha toleranslı
  bandLow: 0.75,           // senaryo aralığı: hızın %75'i ile %135'i
  bandHigh: 1.35,
};

export interface Issue { field: keyof OwnerInput | "general"; level: "error" | "warning"; message: string }

export interface Habit {
  key: "dc" | "chargeLimit" | "idleExtreme" | "climate" | "use" | "parking";
  title: string;
  verdict: "good" | "ok" | "bad";
  text: string;
  effect: number; // %/yıl ek kayıp (0 = etkisiz)
}

export interface Assessment {
  soh: number;
  sohConfidence: "yüksek" | "orta" | "düşük";
  sohNote: string;
  annualKm: number;
  rate: number; rateLow: number; rateHigh: number;
  habitRate: number;
  observedRate: number | null;
  yearsTo80: number | null; yearsTo80Low: number | null; yearsTo80High: number | null;
  yearsTo70: number | null;
  kmAt80: number | null;
  expectedForAge: number;
  status: "excellent" | "good" | "below" | "attention" | "estimated";
  statusTitle: string;
  statusText: string;
  warranty: { remainingYears: number; endsBy: "years" | "km" | "expired"; sohAtEnd: number; sohAtEndLow: number; claimLikely: boolean; belowNow: boolean };
  range: { now: number; at80: number } | null;
  habits: Habit[];
  improved: { rate: number; yearsTo80: number | null; gainYears: number | null } | null;
}

const clamp = (v: number, a: number, b: number) => Math.min(b, Math.max(a, v));
const round1 = (v: number) => Math.round(v * 10) / 10;

export function validate(i: OwnerInput): Issue[] {
  const out: Issue[] = [];
  const bad = (field: Issue["field"], message: string) => out.push({ field, level: "error", message });
  const warn = (field: Issue["field"], message: string) => out.push({ field, level: "warning", message });
  if (!Number.isFinite(i.ageYears) || i.ageYears < 0 || i.ageYears > 25) bad("ageYears", "Araç yaşı 0 ile 25 yıl arasında olmalı.");
  if (!Number.isFinite(i.km)) bad("km", "Toplam kilometreyi girin.");
  else if (i.km < 0 || i.km > 1_000_000) bad("km", "Toplam kilometre 0 ile 1 000 000 arasında olmalı.");
  if (i.annualKm !== undefined && (!Number.isFinite(i.annualKm) || i.annualKm < 0 || i.annualKm > 200_000)) bad("annualKm", "Yıllık kilometre 0 ile 200 000 arasında olmalı.");
  if (i.sohSource === "reported") {
    if (i.sohReported === undefined || !Number.isFinite(i.sohReported)) bad("sohReported", "SOH değerini girin (ör. 94).");
    else if (i.sohReported < 40 || i.sohReported > 105) bad("sohReported", "SOH genellikle %40 ile %105 arasındadır. Değeri kontrol edin; şarj yüzdesi (SOC) ile karışmış olabilir.");
  }
  if (i.sohSource === "range") {
    if (!i.rangeNew || !(i.rangeNew > 0)) bad("rangeNew", "Araç yeniyken tam dolu menzili girin.");
    if (!i.rangeNow || !(i.rangeNow > 0)) bad("rangeNow", "Bugünkü tam dolu menzili girin.");
    if (i.rangeNew && i.rangeNow && i.rangeNow > i.rangeNew * 1.05) warn("rangeNow", "Bugünkü menzil yeniyken olandan yüksek görünüyor. Benzer mevsim ve sürüşte karşılaştırdığınızdan emin olun; hesapta %100 kabul edildi.");
    if (i.rangeNew && i.rangeNow && i.rangeNow < i.rangeNew * 0.5) warn("rangeNow", "Menzil yarıdan fazla düşmüş görünüyor. Kış koşulları veya otoyol hızı menzili geçici olarak çok düşürür; mümkünse servis raporuyla doğrulayın.");
  }
  if (!(i.warrantyYears > 0 && i.warrantyYears <= 15)) bad("warrantyYears", "Garanti süresi 1 ile 15 yıl arasında olmalı.");
  if (!(i.warrantyKm > 0 && i.warrantyKm <= 1_000_000)) bad("warrantyKm", "Garanti kilometresi pozitif olmalı.");
  if (!(i.warrantySoh >= 50 && i.warrantySoh <= 90)) bad("warrantySoh", "Garanti SOH eşiği genellikle %70'tir (50–90 arası girin).");
  if (out.every((x) => x.level !== "error") && i.ageYears > 0.2) {
    const perYear = (i.annualKm ?? i.km / i.ageYears);
    if (perYear > 80_000) warn("km", `Yılda yaklaşık ${Math.round(perYear).toLocaleString("tr-TR")} km görünüyor; bu çok yüksek. Yaş veya kilometreyi kontrol edin.`);
  }
  return out;
}

function annualKmOf(i: OwnerInput) {
  if (i.annualKm !== undefined && i.annualKm > 0) return i.annualKm;
  return i.ageYears >= 0.5 ? i.km / i.ageYears : 15000;
}

/** Alışkanlıklardan beklenen yıllık kayıp (%/yıl) ve alışkanlık karnesi. */
export function habitModel(i: OwnerInput): { rate: number; habits: Habit[] } {
  const habits: Habit[] = [];
  const isLfp = i.chemistry === "lfp";
  const annual = annualKmOf(i);

  const dcRate = i.dc === "rare" ? FLEET.lowDcRate : i.dc === "sometimes" ? FLEET.highDcRate : FLEET.highPowerDcRate;
  habits.push({
    key: "dc", title: "Hızlı şarj (DC)",
    verdict: i.dc === "rare" ? "good" : i.dc === "sometimes" ? "ok" : "bad",
    effect: round1(dcRate - FLEET.lowDcRate),
    text: i.dc === "rare"
      ? "Şarjın çoğunu evde veya AC istasyonda yapıyorsunuz. Gerçek araç verilerinde en yavaş yıpranan grup bu."
      : i.dc === "sometimes"
        ? "Şarjların sekizde birinden fazlası hızlı şarj. Bu gruptaki araçlar yılda ortalama %2,5 kaybediyor; az hızlı şarj edenlerde bu %1,5."
        : "Ağırlıklı olarak 100 kW üstü hızlı şarj kullanıyorsunuz. Bu, gerçek araç verilerinde en büyük yıpranma etkeni: yılda yaklaşık %3, yani iki katı.",
  });

  let idle = i.idleExtreme === "often" ? ASSUMPTIONS.idleOftenPenalty : i.idleExtreme === "sometimes" ? ASSUMPTIONS.idleSometimesPenalty : 0;
  if (isLfp) idle *= ASSUMPTIONS.lfpIdleFactor;
  habits.push({
    key: "idleExtreme", title: "Çok dolu veya çok boş bekletme",
    verdict: i.idleExtreme === "rarely" ? "good" : i.idleExtreme === "sometimes" ? "ok" : "bad",
    effect: round1(idle),
    text: i.idleExtreme === "rarely"
      ? "Araç uzun süre %100'de ya da neredeyse boş beklemiyor. Batarya için en rahat durum budur."
      : "Batarya uzun süre çok dolu ya da çok boş beklediğinde kimyasal yaşlanma hızlanır. Kısa süreli tam dolu olmak sorun değil; sorun saatlerce, günlerce böyle beklemesi.",
  });

  const limitOk = isLfp ? true : i.chargeLimit !== "100";
  habits.push({
    key: "chargeLimit", title: "Günlük şarj sınırı",
    verdict: isLfp ? (i.chargeLimit === "100" ? "good" : "ok") : i.chargeLimit === "80" ? "good" : i.chargeLimit === "90" ? "ok" : "bad",
    effect: 0,
    text: isLfp
      ? i.chargeLimit === "100"
        ? "LFP bataryalarda üreticiler %100'e kadar şarjı ve düzenli tam doluluğu öneriyor; bataryanın yüzde göstergesi bu sayede doğru kalır."
        : "LFP bataryalarda üreticiler genellikle %100'e kadar şarjı ve haftada veya ayda bir tam doluluğu öneriyor. Bu, kalan şarj göstergesinin doğru kalmasını sağlar."
      : limitOk
        ? i.chargeLimit === "80" ? "Günlük kullanımda %80 sınırı NMC/NCA bataryalar için önerilen düzey." : "%90 da kabul edilebilir; uzun ömür için günlük %80 biraz daha iyidir."
        : "Her gün %100'e şarj etmek NMC/NCA bataryalarda yaşlanmayı hızlandırır. %100'ü uzun yolculuklara saklayın ve doldurduktan sonra çok bekletmeden yola çıkın.",
  });

  const climate = i.climate === "hot" ? FLEET.hotClimatePenalty : 0;
  habits.push({
    key: "climate", title: "İklim",
    verdict: i.climate === "hot" ? "ok" : "good",
    effect: climate,
    text: i.climate === "hot"
      ? "Sıcak iklimde batarya yılda yaklaşık %0,4 daha hızlı yaşlanıyor. Gölgede park etmek ve yazın aracı uzun süre tam dolu bırakmamak fark yaratır."
      : i.climate === "cold"
        ? "Soğuk, menzili kışın geçici olarak düşürür ama kalıcı kaybı belirgin artırmaz. Şarjdayken ön ısıtma kullanmak menzili korur."
        : "Ilıman iklim batarya için en uygun koşul.",
  });

  const use = annual > 25000 ? FLEET.highUsePenalty : annual > 15000 ? ASSUMPTIONS.midUsePenalty : 0;
  habits.push({
    key: "use", title: "Yıllık kullanım",
    verdict: use === 0 ? "good" : "ok",
    effect: use,
    text: `Yılda yaklaşık ${fmtKm(annual)}. ` + (use === 0
      ? "Kullanım yoğunluğu yıpranmayı belirgin artırmıyor."
      : "Çok kullanılan araçlar biraz daha hızlı yıpranır; bu, aracı kullanmanın doğal bedelidir ve endişe gerektirmez."),
  });

  habits.push({
    key: "parking", title: "Park yeri",
    verdict: i.parking === "garage" ? "good" : i.climate === "hot" ? "ok" : "good",
    effect: 0,
    text: i.parking === "garage"
      ? "Kapalı otopark bataryayı aşırı sıcak ve soğuktan korur."
      : i.climate === "hot" ? "Açıkta park ediyorsanız yazın gölge seçin; güneş altında batarya çok ısınabilir." : "Açık park ılıman iklimde sorun değil.",
  });

  const rate = dcRate + idle + climate + use;
  return { rate: round1(rate), habits };
}

/** Tahmini SOH (varsa ölçüm, yoksa alışkanlık modeli). */
function currentSoh(i: OwnerInput, habitRate: number): { soh: number; conf: Assessment["sohConfidence"]; note: string; measured: boolean } {
  if (i.sohSource === "reported" && i.sohReported !== undefined)
    return { soh: clamp(i.sohReported, 0, 100), conf: "yüksek", note: "Girdiğiniz SOH değeri kullanıldı.", measured: true };
  if (i.sohSource === "range" && i.rangeNew && i.rangeNow)
    return {
      soh: clamp((100 * i.rangeNow) / i.rangeNew, 0, 100), conf: "orta", measured: true,
      note: "Menzil oranından hesaplandı. Hava, hız ve klima menzili değiştirdiği için yaklaşık bir değerdir.",
    };
  return {
    soh: clamp(100 - habitRate * i.ageYears, 0, 100), conf: "düşük", measured: false,
    note: "Ölçüm olmadığı için yaşınız ve alışkanlıklarınıza göre benzer araçların ortalamasından tahmin edildi.",
  };
}

function yearsTo(soh: number, target: number, rate: number) {
  if (soh <= target) return 0;
  return rate > 0 ? (soh - target) / rate : null;
}

export function assess(i: OwnerInput): Assessment {
  const { rate: habitRate, habits } = habitModel(i);
  const cur = currentSoh(i, habitRate);
  const annualKm = annualKmOf(i);

  // Ölçüm varsa geçmiş hızı alışkanlık modeliyle harmanla. Araç yaşlandıkça kendi geçmişine daha çok güvenilir;
  // ilk yıllardaki hızlı başlangıç düşüşü geleceği abartmasın diye ağırlık %70 ile sınırlı.
  let observed: number | null = null;
  let rate = habitRate;
  if (cur.measured && i.ageYears >= 1) {
    observed = Math.max(0, (100 - cur.soh) / i.ageYears);
    const w = clamp(i.ageYears / 6, 0.2, 0.7);
    rate = w * observed + (1 - w) * habitRate;
  }
  rate = round1(Math.max(0.3, rate));
  const rateLow = rate * ASSUMPTIONS.bandLow, rateHigh = rate * ASSUMPTIONS.bandHigh;

  const yearsTo80 = yearsTo(cur.soh, 80, rate);
  const expectedForAge = clamp(100 - FLEET.averageRate * i.ageYears, 0, 100);

  // Garanti: süre veya km, hangisi önce dolarsa.
  const yLeft = i.warrantyYears - i.ageYears;
  const kLeftYears = annualKm > 0 ? (i.warrantyKm - i.km) / annualKm : Infinity;
  const remaining = Math.min(yLeft, kLeftYears);
  const endsBy: Assessment["warranty"]["endsBy"] = remaining <= 0 ? "expired" : yLeft <= kLeftYears ? "years" : "km";
  const rem = Math.max(0, remaining);
  const sohAtEnd = cur.soh - rate * rem, sohAtEndLow = cur.soh - rateHigh * rem;
  const belowNow = endsBy !== "expired" && cur.soh < i.warrantySoh;

  let status: Assessment["status"], statusTitle: string, statusText: string;
  const delta = cur.soh - expectedForAge;
  if (!cur.measured) {
    status = "estimated"; statusTitle = "Tahmini değerlendirme";
    statusText = "Bataryanızın ölçülmüş sağlık değeri olmadığı için sonuç, benzer kullanımdaki araçların ortalamasına dayanıyor. Servis raporu veya araç menüsündeki SOH değeriyle tekrar değerlendirirseniz sonuç çok daha güvenilir olur.";
  } else if (cur.soh >= 90 && delta >= -3) {
    status = "excellent"; statusTitle = "Çok iyi";
    statusText = "Bataryanız yaşına göre beklenenden iyi ya da beklenen düzeyde. Menzil kaybı günlük kullanımda pek hissedilmez.";
  } else if (delta >= -3) {
    status = "good"; statusTitle = "İyi, yaşına uygun";
    statusText = "Kapasite kaybı aynı yaştaki araçların ortalamasıyla uyumlu. Endişe gerektiren bir durum yok.";
  } else if (delta >= -8) {
    status = "below"; statusTitle = "Ortalamanın biraz altında";
    statusText = "Bataryanız aynı yaştaki araçlara göre biraz daha hızlı yıpranmış. Aşağıdaki alışkanlık önerileri yıpranmayı yavaşlatabilir.";
  } else {
    status = "attention"; statusTitle = "Dikkat: beklenenden hızlı yıpranma";
    statusText = "Kapasite kaybı yaşına göre belirgin şekilde yüksek. Ölçümü yetkili serviste doğrulatmanızı öneririz; garanti süresindeyseniz bu önemlidir.";
  }
  if (belowNow) {
    status = "attention"; statusTitle = "Garanti eşiğinin altında";
    statusText = `Bataryanızın sağlığı garanti eşiği olan %${i.warrantySoh}'in altında görünüyor ve garantiniz sürüyor. Yetkili servise başvurup resmi ölçüm isteyin.`;
  }

  const improvedInput: OwnerInput = { ...i, dc: "rare", idleExtreme: "rarely" };
  const imp = habitModel(improvedInput).rate;
  let improved: Assessment["improved"] = null;
  if (imp < habitRate - 1e-9) {
    const r2 = Math.max(0.3, rate * (imp / habitRate));
    const y2 = yearsTo(cur.soh, 80, r2);
    improved = { rate: round1(r2), yearsTo80: y2, gainYears: y2 !== null && yearsTo80 !== null ? y2 - yearsTo80 : null };
  }

  return {
    soh: round1(cur.soh), sohConfidence: cur.conf, sohNote: cur.note, annualKm,
    rate: round1(rate), rateLow: round1(rateLow), rateHigh: round1(rateHigh), habitRate, observedRate: observed === null ? null : round1(observed),
    yearsTo80, yearsTo80Low: yearsTo(cur.soh, 80, rateHigh), yearsTo80High: yearsTo(cur.soh, 80, rateLow),
    yearsTo70: yearsTo(cur.soh, 70, rate),
    kmAt80: yearsTo80 === null ? null : i.km + annualKm * yearsTo80,
    expectedForAge: round1(expectedForAge),
    status, statusTitle, statusText,
    warranty: { remainingYears: rem, endsBy, sohAtEnd: round1(sohAtEnd), sohAtEndLow: round1(sohAtEndLow), claimLikely: endsBy !== "expired" && sohAtEndLow < i.warrantySoh, belowNow },
    range: i.rangeNew ? { now: Math.round((i.rangeNew * cur.soh) / 100), at80: Math.round(i.rangeNew * 0.8) } : null,
    habits, improved,
  };
}

/** Grafik için yıl bazında eğriler (0 = araç yeni). */
export function projection(i: OwnerInput, a: Assessment) {
  const horizon = Math.min(25, Math.max(i.warrantyYears + 1, i.ageYears + (a.yearsTo80High ?? 10) + 1, i.ageYears + 4));
  const pts = (rate: number) => {
    const out: { t: number; soh: number }[] = [];
    for (let t = i.ageYears; t <= horizon + 1e-9; t += 0.25) out.push({ t, soh: Math.max(40, a.soh - rate * (t - i.ageYears)) });
    return out;
  };
  return {
    horizon,
    history: [{ t: 0, soh: 100 }, { t: i.ageYears, soh: a.soh }],
    mid: pts(a.rate), low: pts(a.rateHigh), high: pts(a.rateLow),
    improved: a.improved ? pts(a.improved.rate) : null,
  };
}

// ------------------------------------------------------------------ URL ile taşıma (kişisel veri yok)

const NUM_KEYS = ["ageYears", "km", "annualKm", "sohReported", "rangeNew", "rangeNow", "warrantyYears", "warrantyKm", "warrantySoh"] as const;
const ENUMS: Record<string, readonly string[]> = {
  chemistry: ["nmc", "lfp", "unknown"], sohSource: ["reported", "range", "unknown"], dc: ["rare", "sometimes", "often"],
  chargeLimit: ["80", "90", "100"], idleExtreme: ["rarely", "sometimes", "often"], climate: ["mild", "hot", "cold"], parking: ["garage", "outdoor"],
};

export function toQuery(i: OwnerInput): string {
  const p = new URLSearchParams();
  for (const k of NUM_KEYS) if (i[k] !== undefined && Number.isFinite(i[k] as number)) p.set(k, String(i[k]));
  for (const k of Object.keys(ENUMS)) p.set(k, String((i as unknown as Record<string, string>)[k]));
  return p.toString();
}

export function fromQuery(q: string): OwnerInput | null {
  const p = new URLSearchParams(q);
  if (!p.has("ageYears") || !p.has("km")) return null;
  const out: Record<string, unknown> = { ...DEFAULTS };
  for (const k of NUM_KEYS) {
    const v = p.get(k);
    if (v !== null && v !== "" && Number.isFinite(Number(v))) out[k] = Number(v);
  }
  for (const [k, allowed] of Object.entries(ENUMS)) {
    const v = p.get(k);
    if (v !== null && allowed.includes(v)) out[k] = v;
  }
  return out as unknown as OwnerInput;
}

// ------------------------------------------------------------------ biçimlendirme

export const fmtYears = (y: number | null) => {
  if (y === null) return "belirsiz";
  if (y <= 0) return "ulaşıldı";
  if (y < 1) return `${Math.max(1, Math.round(y * 12))} ay`;
  return `${(Math.round(y * 2) / 2).toLocaleString("tr-TR")} yıl`;
};
export const fmtPct = (v: number) => `%${v.toLocaleString("tr-TR", { maximumFractionDigits: 1 })}`;
export const fmtKm = (v: number) => `${(v < 10000 ? Math.round(v / 5) * 5 : Math.round(v / 1000) * 1000).toLocaleString("tr-TR")} km`;
