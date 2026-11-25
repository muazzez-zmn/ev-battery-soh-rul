"use client";

import { useEffect, useState } from "react";
import OwnerChart from "@/components/OwnerChart";
import {
  ASSUMPTIONS, assess, FLEET, fmtKm, fmtPct, fmtYears, fromQuery, projection, toQuery, validate, type Assessment, type OwnerInput,
} from "@/lib/owner";

export const FORM_PATH = "/degerlendir";
export const GUIDE_PATH = "/bakim";

const VERDICT = { good: "İyi", ok: "Orta", bad: "Dikkat" } as const;

function nextSteps(i: OwnerInput, a: Assessment): string[] {
  const out: string[] = [];
  if (a.warranty.belowNow) out.push(`Garantiniz sürüyor ve SOH %${i.warrantySoh} eşiğinin altında görünüyor: yetkili servisten resmi batarya sağlık raporu isteyin.`);
  else if (a.status === "attention") out.push("Yetkili serviste batarya sağlık testi yaptırın; yıpranma beklenenden hızlı görünüyor.");
  if (i.sohSource !== "reported") out.push("Servis raporu, araç menüsü veya OBD uygulamasından gerçek SOH değerini öğrenip bu değerlendirmeyi tekrarlayın; sonuç çok daha güvenilir olur.");
  if (i.dc !== "rare") out.push("Mümkün olduğunda evde veya AC istasyonda şarj edin; hızlı şarjı uzun yolculuklara ve gerçekten acil durumlara bırakın.");
  if (i.chemistry !== "lfp" && i.chargeLimit === "100") out.push("Günlük şarj sınırını %80'e çekin; %100'ü yalnızca uzun yolculuk öncesi kullanın.");
  if (i.chemistry === "lfp" && i.chargeLimit !== "100") out.push("LFP bataryanızı üreticinin önerdiği sıklıkta (genellikle haftada veya ayda bir) %100'e doldurun; kalan şarj göstergesi böylece doğru kalır.");
  if (i.idleExtreme !== "rarely") out.push("Aracı günlerce %100'de veya neredeyse boş bekletmeyin. Uzun süre kullanmayacaksanız yaklaşık %50'de bırakın.");
  if (i.climate === "hot" && i.parking === "outdoor") out.push("Yazın gölgede veya kapalı alanda park edin; güçlü güneş altında batarya çok ısınabilir.");
  if (i.chemistry === "unknown") out.push("Kullanım kılavuzundan batarya tipinizi (NMC veya LFP) öğrenin; şarj önerileri tipe göre değişir.");
  if (out.length === 0) out.push("Alışkanlıklarınız zaten batarya dostu. Yılda bir kez SOH değerini kontrol ederek gidişatı izleyin.");
  return out;
}

export default function OwnerResult() {
  const [input, setInput] = useState<OwnerInput | null | undefined>(undefined);
  useEffect(() => {
    const read = () => setInput(fromQuery(window.location.hash.slice(1)));
    read();
    window.addEventListener("hashchange", read);
    return () => window.removeEventListener("hashchange", read);
  }, []);

  if (input === undefined) return <div className="empty">Hesaplanıyor…</div>;
  const errors = input ? validate(input).filter((x) => x.level === "error") : [];
  if (!input || errors.length) {
    return (
      <div className="empty">
        <h2>Değerlendirilecek bilgi bulunamadı</h2>
        <p>{errors.length ? errors.map((e) => e.message).join(" ") : "Bu sayfa, değerlendirme formunu doldurduktan sonra açılır."}</p>
        <a className="btn" href={FORM_PATH}>Formu doldur</a>
      </div>
    );
  }

  const a = assess(input);
  const p = projection(input, a);
  const now = new Date();
  const startYear = now.getFullYear() + now.getMonth() / 12 - input.ageYears;
  const calYear = (y: number | null) => (y === null ? "" : y <= 0 ? "" : ` (${Math.round(now.getFullYear() + now.getMonth() / 12 + y)} civarı)`);
  const warrantyEndAge = a.warranty.endsBy === "expired" ? null : input.ageYears + a.warranty.remainingYears;
  const faster = a.rate > FLEET.averageRate + 0.2, slower = a.rate < FLEET.averageRate - 0.2;
  const editHref = `${FORM_PATH}#${toQuery(input)}`;

  return (
    <div className="result">
      <section className={`verdict s-${a.status}`}>
        <div>
          <span className="kicker">Genel değerlendirme</span>
          <h2>{a.statusTitle}</h2>
          <p>{a.statusText}</p>
        </div>
        <div className="gauge" aria-label={`Batarya sağlığı yüzde ${a.soh}`}>
          <div className="gauge-cell"><i style={{ height: `${Math.max(4, a.soh)}%` }} /></div>
          <b>{fmtPct(a.soh)}</b>
          <span>batarya sağlığı</span>
        </div>
      </section>

      <div className="cards">
        <div className="card">
          <span>Şu anki sağlık (SOH)</span><b>{fmtPct(a.soh)}</b>
          <small>Güven: {a.sohConfidence}. {a.sohNote}</small>
        </div>
        <div className="card accent">
          <span>%80'e kalan tahmini süre</span><b>{fmtYears(a.yearsTo80)}</b>
          <small>{a.yearsTo80 !== null && a.yearsTo80 > 0
            ? `Aralık: ${fmtYears(a.yearsTo80Low)} – ${fmtYears(a.yearsTo80High)}${calYear(a.yearsTo80)}`
            : "Bataryanız bu düzeye ulaşmış."}</small>
        </div>
        <div className="card">
          <span>Yıllık kayıp hızı</span><b>{fmtPct(a.rate)}</b>
          <small>{faster ? "Ortalamadan hızlı" : slower ? "Ortalamadan yavaş" : "Ortalamaya yakın"} · araç ortalaması %{FLEET.averageRate.toLocaleString("tr-TR")}/yıl</small>
        </div>
        <div className="card">
          <span>Garanti sonunda beklenen</span>
          <b>{a.warranty.endsBy === "expired" ? "—" : fmtPct(a.warranty.sohAtEnd)}</b>
          <small>{a.warranty.endsBy === "expired" ? "Batarya garantisi dolmuş görünüyor." : `${fmtYears(a.warranty.remainingYears)} sonra (${a.warranty.endsBy === "km" ? "kilometre sınırı" : "süre sınırı"}); eşik %${input.warrantySoh}`}</small>
        </div>
      </div>

      <section className="panel">
        <h2>Bataryanızın yıllar içindeki tahmini seyri</h2>
        <OwnerChart startYear={startYear} age={input.ageYears} horizon={p.horizon} history={p.history} mid={p.mid} low={p.low} high={p.high}
          improved={p.improved} warrantyEnd={warrantyEndAge} warrantySoh={input.warrantySoh} />
        <div className="legend">
          <span><i className="l-past" />Geçmiş (yaklaşık)</span>
          <span><i className="l-proj" />Mevcut alışkanlıklarla</span>
          <span><i className="l-band" />Olası aralık</span>
          {p.improved && <span><i className="l-better" />Önerilerle</span>}
        </div>
      </section>

      <section className="split">
        <div className="panel">
          <h2>Bu ne anlama geliyor?</h2>
          <ul className="plain">
            {a.range ? (
              <li>Yeniyken {fmtKm(input.rangeNew!)} olan tam dolu menziliniz bugün aynı koşullarda yaklaşık <b>{fmtKm(a.range.now)}</b>. Batarya %80'e indiğinde bu yaklaşık {fmtKm(a.range.at80)} olur.</li>
            ) : (
              <li>Bataryanız yeniyken depolayabildiği enerjinin yaklaşık <b>{fmtPct(a.soh)}</b>'ini tutuyor. Menziliniz de kabaca aynı oranda azalmıştır.</li>
            )}
            {a.yearsTo80 !== null && a.yearsTo80 > 0 && (
              <li>Mevcut kullanımla batarya sağlığının %80'e inmesi yaklaşık <b>{fmtYears(a.yearsTo80)}</b> sürer; bu, toplamda yaklaşık {fmtKm(a.kmAt80!)} demek. %80 bir arıza sınırı değildir; araç kullanılmaya devam eder, yalnızca menzil kısalır.</li>
            )}
            {a.warranty.endsBy !== "expired" && (
              <li>{a.warranty.claimLikely
                ? <>Kötü senaryoda garanti bitmeden SOH %{input.warrantySoh}'in altına inebilir (en düşük {fmtPct(a.warranty.sohAtEndLow)}). SOH'u yılda bir kontrol ettirin; eşiğin altına inerse garanti kapsamında onarım veya değişim hakkınız olabilir.</>
                : <>Garanti bitene kadar kötü senaryoda bile SOH'un %{input.warrantySoh}'in üzerinde kalması bekleniyor (en düşük {fmtPct(a.warranty.sohAtEndLow)}).</>}</li>
            )}
            {a.observedRate !== null && (
              <li>Bataryanız bugüne kadar yılda ortalama {fmtPct(a.observedRate)} kaybetmiş. İlk yıllardaki kayıp genellikle daha hızlıdır, sonra yavaşlar; tahmin bu yüzden geçmişinizi alışkanlık modeliyle harmanlar.</li>
            )}
          </ul>
        </div>
        <div className="panel">
          <h2>Alışkanlıklarınızla neler kazanabilirsiniz?</h2>
          {a.improved && a.improved.gainYears !== null && a.improved.gainYears > 0.1 ? (
            <>
              <p className="big">+{fmtYears(a.improved.gainYears)}</p>
              <p>Hızlı şarjı azaltır ve aracı uzun süre çok dolu ya da çok boş bekletmezseniz yıllık kayıp {fmtPct(a.rate)}'den yaklaşık {fmtPct(a.improved.rate)}'e iner. %80'e ulaşma süresi {fmtYears(a.yearsTo80)} yerine yaklaşık {fmtYears(a.improved.yearsTo80)} olur.</p>
            </>
          ) : (
            <p>Şarj ve park alışkanlıklarınız zaten batarya dostu; bu konuda yapılacak büyük bir değişiklik yok. Kalan kayıp çoğunlukla zamanın ve kullanımın doğal sonucu.</p>
          )}
          <a className="link" href={GUIDE_PATH}>Batarya bakım rehberini oku</a>
        </div>
      </section>

      <section className="panel">
        <h2>Alışkanlık karneniz</h2>
        <ul className="habits">
          {a.habits.map((h) => (
            <li key={h.key} className={`h-${h.verdict}`}>
              <span className="tag">{VERDICT[h.verdict]}</span>
              <div>
                <h3>{h.title}{h.effect > 0 && <small> · yılda +%{h.effect.toLocaleString("tr-TR")} kayıp</small>}</h3>
                <p>{h.text}</p>
              </div>
            </li>
          ))}
        </ul>
      </section>

      <section className="panel">
        <h2>Size özel sonraki adımlar</h2>
        <ol className="todo">{nextSteps(input, a).map((s) => <li key={s}>{s}</li>)}</ol>
        <div className="row noprint">
          <a className="btn ghost" href={editHref}>Bilgileri düzenle</a>
          <button type="button" className="btn ghost" onClick={() => window.print()}>Yazdır / PDF kaydet</button>
        </div>
      </section>

      <details className="help">
        <summary>Bu tahmin nasıl hesaplandı?</summary>
        <ul>
          <li><b>Kaynak:</b> Geotab'ın 2025 analizi (21 modelden 22 700'den fazla araç). Ortalama kayıp yılda %{FLEET.averageRate.toLocaleString("tr-TR")}; az hızlı şarj edenlerde %{FLEET.lowDcRate.toLocaleString("tr-TR")}, sık hızlı şarj edenlerde %{FLEET.highDcRate.toLocaleString("tr-TR")}, ağırlıklı 100 kW üstü kullananlarda %{FLEET.highPowerDcRate.toLocaleString("tr-TR")}. Sıcak iklim +%{FLEET.hotClimatePenalty.toLocaleString("tr-TR")}, en yoğun kullanım +%{FLEET.highUsePenalty.toLocaleString("tr-TR")}.</li>
          <li><b>Kendi ölçümünüz:</b> SOH veya menzil girdiyseniz bugüne kadarki kayıp hızınız bu ortalamayla harmanlanır. Araç yaşlandıkça kendi geçmişinizin ağırlığı artar (en fazla %70).</li>
          <li><b>Bizim varsayımlarımız (kaynakta sayısal karşılığı yok):</b> yılda 15–25 bin km kullanım için +%{ASSUMPTIONS.midUsePenalty.toLocaleString("tr-TR")}; aracın sık sık uzun süre çok dolu veya çok boş beklemesi için +%{ASSUMPTIONS.idleOftenPenalty.toLocaleString("tr-TR")} (LFP'de yarısı). Olası aralık, hesaplanan hızın %{ASSUMPTIONS.bandLow * 100} ile %{ASSUMPTIONS.bandHigh * 100}'i arasıdır.</li>
          <li><b>Sınırlar:</b> Kayıp doğrusal kabul edilir; gerçekte ilk yıllar daha hızlı, sonrası daha yavaştır. Modelinize özgü farklar ve batarya arızaları hesaba katılmaz. Bu bir teşhis değildir; resmi değerlendirme için yetkili servise başvurun.</li>
        </ul>
      </details>
    </div>
  );
}
