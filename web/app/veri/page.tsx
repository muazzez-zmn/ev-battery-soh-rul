import type { Metadata } from "next";

export const metadata: Metadata = { title: "Veri setleri · Batarya Ömrü" };

const ROWS = [
  {
    name: "NASA PCoE Battery Data Set", src: "NASA Ames Prognostics Center of Excellence",
    url: "https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/",
    cells: "34", chem: "18650 Li-ion, 2 Ah; katot kimyası belirtilmemiş", cond: "4, 24, 43 °C; 1–4 A sabit ve kare dalga yük; EIS",
    license: "Belirtilmemiş", cite: "Saha ve Goebel (2007), NASA Prognostics Data Repository",
  },
  {
    name: "CALCE CS2", src: "University of Maryland, CALCE", url: "https://web.calce.umd.edu/batteries/data/",
    cells: "15", chem: "Prizmatik LiCoO₂, 1,1 Ah", cond: "0,5C ve 1C sabit akım, çok seviyeli, kısmi SOC döngüleri",
    license: "Belirtilmemiş", cite: "CALCE veri tabanı ve en az üç ilgili makale",
  },
  {
    name: "MIT-Stanford-TRI", src: "Severson ve ark., Nature Energy 4, 383–391 (2019)",
    url: "https://data.matr.io/1/projects/5c48dd2bc625d700019f3204",
    cells: "124", chem: "A123 APR18650M1A, LFP/grafit, 1,1 Ah", cond: "30 °C; tek veya iki adımlı hızlı şarj politikaları, 4C deşarj",
    license: "CC BY 4.0", cite: "Severson ve ark. (2019)",
  },
];

export default function VeriPage() {
  return (
    <div className="page">
      <span className="kicker">Araştırma</span>
      <h1>Veri setleri</h1>
      <p className="lede narrow">Üç veri seti hücre tipi, kimya, sıcaklık ve çevrim protokolü bakımından birlikte farklılaşır. Bu yüzden veri setleri arası performans farkı yalnızca kimyaya bağlanamaz; sonuçlar “veri seti kayması” olarak yorumlanır.</p>
      <div className="scroll">
        <table className="wide">
          <thead><tr><th>Veri seti</th><th className="n">Hücre</th><th>Hücre tipi</th><th>Koşullar</th><th>Lisans</th><th>Atıf</th></tr></thead>
          <tbody>
            {ROWS.map((r) => (
              <tr key={r.name}>
                <td><a href={r.url}>{r.name}</a><br /><span className="muted">{r.src}</span></td>
                <td className="n">{r.cells}</td><td>{r.chem}</td><td>{r.cond}</td><td>{r.license}</td><td>{r.cite}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h2>Kullanım ilkeleri</h2>
      <ul className="plain">
        <li>Lisansı belirtilmemiş veri serbest lisanslı kabul edilmez; yalnızca araştırma amaçlı analiz edilir.</li>
        <li>Ham veri bu uygulamada veya kod deposunda yeniden dağıtılmaz. İndirme adımları, dosya boyutları ve SHA-256 özetleri depodaki <code>data_manifest.csv</code> dosyasındadır.</li>
        <li>Severson yazarlarının modelleme kodu akademik lisansa tabidir ve kullanılmaz; okuyucular bağımsız olarak yazılır.</li>
      </ul>
    </div>
  );
}
