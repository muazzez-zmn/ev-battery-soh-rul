import Link from "next/link";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import SohChart from "@/components/SohChart";
import { predictRul, readCellCsv, sohOf } from "@/lib/battery";

const sample = readFileSync(join(process.cwd(), "public", "ornek-sentetik-hucre.csv"), "utf8");

const STEPS = [
  { n: "1", t: "Döngü verisini yükle", d: "Döngü başına deşarj kapasitesi içeren bir CSV. Kolonlar ve birimler otomatik kontrol edilir; mAh/Ah karışıklığı, eksik kolon ve kısa geçmiş açıkça bildirilir." },
  { n: "2", t: "SOH ve ömür sonunu gör", d: "SOH nominal kapasiteye göre hesaplanır. Ömür sonu, kapasitenin %80'in altına inip orada kaldığı ilk döngüdür; tek döngülük düşüşler sayılmaz." },
  { n: "3", t: "Kalan ömrü tahmin et", d: "Seçtiğiniz tahmin anına kadarki geçmişten kalan döngü sayısı ve belirsizlik aralığı hesaplanır. Sonraki veri varsa tahmin gerçek değerle karşılaştırılır." },
];

const DATASETS = [
  { name: "NASA PCoE", cells: "34 hücre", chem: "18650 · kimya belirtilmemiş", note: "4–44 °C, farklı yük profilleri ve EIS" },
  { name: "CALCE CS2", cells: "15 hücre", chem: "Prizmatik LiCoO₂ · 1,1 Ah", note: "6 deşarj protokolü grubu" },
  { name: "MIT-Stanford", cells: "124 hücre", chem: "18650 LFP/grafit · 1,1 Ah", note: "Hızlı şarj politikaları, 30 °C" },
];

export default function Home() {
  const data = readCellCsv(sample, 1.1).data!;
  const p = predictRul(data, 1.1, { predictionCycle: 200 });
  const soh = sohOf(data.capacityAh, 1.1);
  const pts = data.cycles.map((c, i) => ({ cycle: c, soh: soh[i] }));
  return (
    <>
      <section className="hero">
        <div className="hero-text">
          <h1>Bataryanın kalan ömrünü döngü verisinden tahmin edin</h1>
          <p className="lede">Elektrikli araç bataryalarında sağlık durumu (SOH) ve kalan faydalı ömür (RUL) tahmini. Bu proje, bir veri setinde başarılı olan modellerin başka laboratuvar ve kimyalara aktarıldığında başarısını koruyup korumadığını ölçüyor.</p>
          <div className="row">
            <Link className="btn" href="/tahmin">Tahmin aracını aç</Link>
            <Link className="link" href="/yontem">Yöntemi incele</Link>
          </div>
        </div>
        <figure className="hero-fig">
          <SohChart history={pts.filter((d) => d.cycle <= 200)} future={pts.filter((d) => d.cycle > 200)} forecast={p.forecast}
            threshold={80} nowCycle={200} eolCycle={p.eolCycle} actualEol={p.actual?.eolCycle ?? null} />
          <figcaption>Sentetik örnek hücre: 200. döngüde tahmin edilen ömür sonu {p.eolCycle}. döngü, gerçekleşen {p.actual?.eolCycle}. döngü.</figcaption>
        </figure>
      </section>

      <section className="band">
        <h2>Nasıl çalışır</h2>
        <ol className="steps">
          {STEPS.map((s) => <li key={s.n}><b>{s.n}</b><h3>{s.t}</h3><p>{s.d}</p></li>)}
        </ol>
      </section>

      <section className="band alt">
        <h2>Üç laboratuvar, üç farklı hücre</h2>
        <p className="lede narrow">Modeller hücre bazında ayrılmış verilerle değerlendirilir; aynı hücre hiçbir zaman hem eğitimde hem testte bulunmaz. Veri setleri arası testlerde hedef veri modele hiç gösterilmez.</p>
        <div className="ds">
          {DATASETS.map((d) => (
            <div key={d.name}><h3>{d.name}</h3><b>{d.cells}</b><p>{d.chem}</p><p className="muted">{d.note}</p></div>
          ))}
        </div>
        <Link className="link" href="/veri">Veri setleri ve lisanslar</Link>
      </section>
    </>
  );
}
