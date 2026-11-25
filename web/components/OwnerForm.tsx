"use client";

import { useEffect, useMemo, useState } from "react";
import { DEFAULTS, fromQuery, toQuery, validate, type OwnerInput } from "@/lib/owner";

export const RESULT_PATH = "/sonuc";

type Opt<T extends string> = { v: T; label: string; hint?: string };

function Choice<T extends string>({ name, value, options, onChange, legend, help }: {
  name: string; value: T; options: Opt<T>[]; onChange: (v: T) => void; legend: string; help?: string;
}) {
  return (
    <fieldset className="choice">
      <legend>{legend}</legend>
      {help && <p className="hint">{help}</p>}
      <div className="opts">
        {options.map((o) => (
          <label key={o.v} className={value === o.v ? "opt on" : "opt"}>
            <input type="radio" name={name} value={o.v} checked={value === o.v} onChange={() => onChange(o.v)} />
            <b>{o.label}</b>
            {o.hint && <span>{o.hint}</span>}
          </label>
        ))}
      </div>
    </fieldset>
  );
}

function Num({ id, label, value, onChange, suffix, help, error, placeholder, step }: {
  id: string; label: string; value: string; onChange: (v: string) => void; suffix?: string; help?: string; error?: string; placeholder?: string; step?: string;
}) {
  return (
    <div className={error ? "field bad" : "field"}>
      <label htmlFor={id}>{label}</label>
      <div className="numwrap">
        <input id={id} type="number" inputMode="decimal" step={step ?? "any"} min="0" value={value} placeholder={placeholder}
          onChange={(e) => onChange(e.target.value)} aria-invalid={!!error} aria-describedby={help ? id + "-h" : undefined} />
        {suffix && <span>{suffix}</span>}
      </div>
      {help && <small id={id + "-h"}>{help}</small>}
      {error && <small className="err" role="alert">{error}</small>}
    </div>
  );
}

const STEPS = ["Aracınız", "Batarya durumu", "Kullanım alışkanlıkları"];
const MONTHS = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"];

type Draft = {
  year: string; month: string; km: string; annualKm: string; rangeNew: string; rangeNow: string; sohReported: string;
  warrantyYears: string; warrantyKm: string; warrantySoh: string;
} & Pick<OwnerInput, "chemistry" | "sohSource" | "dc" | "chargeLimit" | "idleExtreme" | "climate" | "parking">;

function draftFrom(i: OwnerInput, now: Date): Draft {
  const start = new Date(now.getTime() - i.ageYears * 365.25 * 864e5);
  const s = (v: number | undefined) => (v === undefined ? "" : String(v));
  return {
    year: String(start.getFullYear()), month: String(start.getMonth()), km: s(i.km), annualKm: s(i.annualKm),
    rangeNew: s(i.rangeNew), rangeNow: s(i.rangeNow), sohReported: s(i.sohReported),
    warrantyYears: s(i.warrantyYears), warrantyKm: s(i.warrantyKm), warrantySoh: s(i.warrantySoh),
    chemistry: i.chemistry, sohSource: i.sohSource, dc: i.dc, chargeLimit: i.chargeLimit, idleExtreme: i.idleExtreme, climate: i.climate, parking: i.parking,
  };
}

function inputFrom(d: Draft, now: Date): OwnerInput {
  const n = (v: string) => (v.trim() === "" ? undefined : Number(v.replace(",", ".")));
  const start = new Date(Number(d.year), Number(d.month), 15);
  const ageYears = d.year === "" || d.month === "" ? NaN
    : Math.max(0, Math.round(((now.getTime() - start.getTime()) / (365.25 * 864e5)) * 100) / 100);
  return {
    ageYears, km: n(d.km) ?? NaN, annualKm: n(d.annualKm), chemistry: d.chemistry, sohSource: d.sohSource,
    sohReported: d.sohSource === "reported" ? n(d.sohReported) : undefined,
    rangeNew: n(d.rangeNew), rangeNow: d.sohSource === "range" ? n(d.rangeNow) : undefined,
    dc: d.dc, chargeLimit: d.chargeLimit, idleExtreme: d.idleExtreme, climate: d.climate, parking: d.parking,
    warrantyYears: n(d.warrantyYears) ?? NaN, warrantyKm: n(d.warrantyKm) ?? NaN, warrantySoh: n(d.warrantySoh) ?? NaN,
  };
}

const STEP_FIELDS: (keyof OwnerInput | "general")[][] = [
  ["ageYears", "km", "annualKm"],
  ["sohReported", "rangeNew", "rangeNow"],
  ["warrantyYears", "warrantyKm", "warrantySoh"],
];

const SAMPLE: Partial<Draft> = {
  km: "52000", annualKm: "", chemistry: "nmc", sohSource: "reported", sohReported: "93", rangeNew: "450",
  dc: "sometimes", chargeLimit: "90", idleExtreme: "sometimes", climate: "hot", parking: "outdoor",
};

export default function OwnerForm() {
  const now = useMemo(() => new Date(), []);
  const [d, setD] = useState<Draft>(() => ({ ...draftFrom(DEFAULTS, now), year: "", month: "", km: "" }));
  const [step, setStep] = useState(0);
  const [tried, setTried] = useState<boolean[]>([false, false, false]);

  useEffect(() => {
    const q = fromQuery(window.location.hash.slice(1));
    if (q) setD(draftFrom(q, now));
  }, [now]);

  const set = <K extends keyof Draft>(k: K) => (v: Draft[K]) => setD((x) => ({ ...x, [k]: v }));
  const input = inputFrom(d, now);
  const issues = validate(input);
  const stepIssues = (s: number) => issues.filter((x) => STEP_FIELDS[s].includes(x.field));
  const err = (f: keyof OwnerInput) => (tried[step] ? issues.find((x) => x.field === f && x.level === "error")?.message : undefined);
  const warnings = stepIssues(step).filter((x) => x.level === "warning");

  const next = () => {
    setTried((t) => t.map((v, i) => (i === step ? true : v)));
    if (stepIssues(step).some((x) => x.level === "error")) return;
    if (step < 2) { setStep(step + 1); window.scrollTo({ top: 0, behavior: "smooth" }); }
    else window.location.assign(`${RESULT_PATH}#${toQuery(input)}`);
  };

  const years = Array.from({ length: now.getFullYear() - 2009 }, (_, k) => String(now.getFullYear() - k));

  return (
    <div className="wizard">
      <ol className="progress" aria-label="Adımlar">
        {STEPS.map((s, k) => (
          <li key={s} className={k === step ? "cur" : k < step ? "done" : ""}>
            <button type="button" onClick={() => k < step && setStep(k)} disabled={k > step} aria-current={k === step ? "step" : undefined}>
              <b>{k + 1}</b><span>{s}</span>
            </button>
          </li>
        ))}
      </ol>

      <form className="panel form" onSubmit={(e) => { e.preventDefault(); next(); }} noValidate>
        {step === 0 && (
          <>
            <h2>Aracınız</h2>
            <div className="row2">
              <div className={err("ageYears") ? "field bad" : "field"}>
                <label htmlFor="year">İlk tescil (veya satın alma) tarihi</label>
                <div className="pair">
                  <select id="month" aria-label="Ay" value={d.month} onChange={(e) => set("month")(e.target.value)}>
                    <option value="" disabled>Ay</option>
                    {MONTHS.map((m, k) => <option key={m} value={k}>{m}</option>)}
                  </select>
                  <select id="year" aria-label="Yıl" value={d.year} onChange={(e) => set("year")(e.target.value)}>
                    <option value="" disabled>Yıl</option>
                    {years.map((y) => <option key={y}>{y}</option>)}
                  </select>
                </div>
                <small>Ruhsatta yazar.{Number.isFinite(input.ageYears) && ` Aracınız yaklaşık ${input.ageYears.toLocaleString("tr-TR", { maximumFractionDigits: 1 })} yaşında.`}</small>
                {err("ageYears") && <small className="err" role="alert">{Number.isFinite(input.ageYears) ? err("ageYears") : "İlk tescil ayını ve yılını seçin."}</small>}
              </div>
              <Num id="km" label="Toplam kilometre" value={d.km} onChange={set("km")} suffix="km" placeholder="ör. 45000" error={err("km")}
                help="Göstergedeki kilometre." />
            </div>
            <div className="row2">
              <Num id="annualKm" label="Yıllık ortalama kilometre (isteğe bağlı)" value={d.annualKm} onChange={set("annualKm")} suffix="km/yıl"
                placeholder={input.ageYears > 0.5 && input.km >= 0 ? `otomatik: ${Math.round(input.km / input.ageYears)}` : "ör. 15000"} error={err("annualKm")}
                help="Boş bırakırsanız toplam kilometre ve yaştan hesaplanır." />
              <Num id="rangeNew" label="Yeniyken tam dolu menzil (isteğe bağlı)" value={d.rangeNew} onChange={set("rangeNew")} suffix="km" placeholder="ör. 420"
                help="Katalogdaki WLTP değeri ya da yeniyken kendi gözleminiz. Sonuçta menzil karşılığını gösterir." />
            </div>
            <Choice name="chemistry" legend="Batarya tipi" value={d.chemistry} onChange={set("chemistry")}
              help="Bilmiyorsanız sorun değil. İpucu: aracınız günlük şarjı %100'e ayarlamanızı öneriyorsa büyük olasılıkla LFP'dir."
              options={[
                { v: "nmc", label: "NMC / NCA", hint: "Çoğu elektrikli araç" },
                { v: "lfp", label: "LFP", hint: "Lityum demir fosfat; bazı standart menzilli modeller" },
                { v: "unknown", label: "Bilmiyorum", hint: "Genel öneriler kullanılır" },
              ]} />
          </>
        )}

        {step === 1 && (
          <>
            <h2>Bataryanızın şu anki durumu</h2>
            <p className="hint">Ölçülmüş bir değer sonucu çok daha güvenilir yapar. Hiçbiri yoksa “Bilmiyorum”u seçin; benzer araçların verisinden tahmin ederiz.</p>
            <Choice name="sohSource" legend="Elinizde hangisi var?" value={d.sohSource} onChange={set("sohSource")}
              options={[
                { v: "reported", label: "SOH değeri", hint: "Servis raporu, araç menüsü veya OBD uygulaması" },
                { v: "range", label: "Menzil karşılaştırması", hint: "Yeniyken ve bugün %100 dolu menzil" },
                { v: "unknown", label: "Bilmiyorum", hint: "Ortalama araç verisiyle tahmin" },
              ]} />
            {d.sohSource === "reported" && (
              <Num id="sohReported" label="Batarya sağlığı (SOH)" value={d.sohReported} onChange={set("sohReported")} suffix="%" placeholder="ör. 94"
                error={err("sohReported")} help="Şarj yüzdesiyle (SOC) karıştırmayın. SOH, bataryanın yeniye göre ne kadar enerji tutabildiğidir." />
            )}
            {d.sohSource === "range" && (
              <div className="row2">
                <Num id="rangeNew2" label="Yeniyken %100 dolu menzil" value={d.rangeNew} onChange={set("rangeNew")} suffix="km" error={err("rangeNew")}
                  help="Mümkünse aynı mevsimde ve benzer sürüşte gözlediğiniz değer." />
                <Num id="rangeNow" label="Bugün %100 dolu menzil" value={d.rangeNow} onChange={set("rangeNow")} suffix="km" error={err("rangeNow")}
                  help="Kışın menzil geçici olarak %20–30 düşebilir; yaz değerini yaz değeriyle karşılaştırın." />
              </div>
            )}
            {d.sohSource === "unknown" && (
              <div className="note">SOH değerinizi nereden öğrenebileceğinizi <a href="#nereden">aşağıda</a> anlattık. Sonra formu güncelleyip tekrar değerlendirebilirsiniz.</div>
            )}
            <details className="help" id="nereden">
              <summary>SOH değerimi nereden öğrenirim?</summary>
              <ul>
                <li><b>Araç menüsü veya uygulaması:</b> Bazı markalar batarya sağlığını doğrudan gösterir.</li>
                <li><b>Yetkili servis:</b> Bakımda batarya sağlık raporu isteyebilirsiniz; ikinci el satışta da işe yarar.</li>
                <li><b>OBD-II okuyucu ve uygulama:</b> Uygun bir okuyucu ve modelinize uyan uygulamayla SOH okunabilir.</li>
              </ul>
            </details>
          </>
        )}

        {step === 2 && (
          <>
            <h2>Kullanım alışkanlıklarınız</h2>
            <Choice name="dc" legend="Hızlı şarj (DC istasyon) ne sıklıkla?" value={d.dc} onChange={set("dc")}
              options={[
                { v: "rare", label: "Nadiren", hint: "Şarjların çoğu evde veya AC istasyonda" },
                { v: "sometimes", label: "Ara sıra", hint: "Yaklaşık her 8 şarjdan 1'inden fazlası" },
                { v: "often", label: "Çoğunlukla", hint: "Genellikle 100 kW üstü hızlı şarj" },
              ]} />
            <Choice name="chargeLimit" legend="Günlük şarjı yüzde kaça kadar yapıyorsunuz?" value={d.chargeLimit} onChange={set("chargeLimit")}
              options={[{ v: "80", label: "%80 civarı" }, { v: "90", label: "%90 civarı" }, { v: "100", label: "%100" }]} />
            <Choice name="idleExtreme" legend="Araç uzun süre (saatlerce, günlerce) çok dolu ya da çok boş bekler mi?" value={d.idleExtreme} onChange={set("idleExtreme")}
              options={[
                { v: "rarely", label: "Nadiren" },
                { v: "sometimes", label: "Bazen" },
                { v: "often", label: "Sık sık", hint: "Ör. her gece %100'e doldurup ertesi akşama kadar bekletmek" },
              ]} />
            <Choice name="climate" legend="Aracı çoğunlukla nerede kullanıyorsunuz?" value={d.climate} onChange={set("climate")}
              options={[
                { v: "mild", label: "Ilıman", hint: "ör. Marmara, İç Anadolu" },
                { v: "hot", label: "Sıcak", hint: "Yazları uzun süre 25 °C üstü; ör. Akdeniz, Güneydoğu" },
                { v: "cold", label: "Soğuk", hint: "Uzun, sert kışlar; ör. Doğu Anadolu" },
              ]} />
            <Choice name="parking" legend="Genelde nereye park ediyorsunuz?" value={d.parking} onChange={set("parking")}
              options={[{ v: "garage", label: "Kapalı otopark / garaj" }, { v: "outdoor", label: "Açık alan" }]} />
            <details className="help">
              <summary>Garanti koşullarım farklı (varsayılan: 8 yıl, 160 000 km, %70)</summary>
              <div className="row3">
                <Num id="wy" label="Garanti süresi" value={d.warrantyYears} onChange={set("warrantyYears")} suffix="yıl" error={err("warrantyYears")} />
                <Num id="wk" label="Garanti kilometresi" value={d.warrantyKm} onChange={set("warrantyKm")} suffix="km" error={err("warrantyKm")} />
                <Num id="ws" label="Garanti SOH eşiği" value={d.warrantySoh} onChange={set("warrantySoh")} suffix="%" error={err("warrantySoh")} />
              </div>
            </details>
          </>
        )}

        {warnings.length > 0 && (
          <div className="alert warn" role="status"><ul>{warnings.map((w) => <li key={w.message}>{w.message}</li>)}</ul></div>
        )}

        <div className="actions">
          {step > 0 ? <button type="button" className="btn ghost" onClick={() => setStep(step - 1)}>Geri</button>
            : <button type="button" className="link plainbtn" onClick={() => { setD((x) => ({ ...x, ...SAMPLE, year: String(now.getFullYear() - 3), month: "2" })); }}>Örnek bir araçla doldur</button>}
          <button type="submit" className="btn">{step < 2 ? "Devam" : "Sonuçları gör"}</button>
        </div>
      </form>
      <p className="privacy">Girdiğiniz bilgiler kaydedilmez ve sunucuya gönderilmez: sonuç sayfasına adresin # sonrası kısmıyla taşınır ve hesap tarayıcınızda yapılır.</p>
    </div>
  );
}
