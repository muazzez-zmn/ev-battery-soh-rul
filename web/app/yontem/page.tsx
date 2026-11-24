import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = { title: "Araştırma · Batarya Ömrü" };

const TASKS = [
  { k: "T1", t: "SOH kestirimi", when: "Her döngü", input: "Gerilim, akım, sıcaklık, süre öznitelikleri; kapasite ve türevleri hariç" },
  { k: "T2", t: "Çevrimiçi RUL", when: "Ömür boyunca her döngü", input: "Tahmin anına kadarki tüm geçmiş (kapasite dahil)" },
  { k: "T3", t: "Erken toplam ömür", when: "100. döngüde bir kez", input: "Yalnız ilk 100 döngü" },
];

const MODELS = [
  { m: "Referans: eğri uydurma", s: "Bu uygulamada çalışıyor", d: "Kapasite geçmişine doğrusal veya üstel bozulma eğrisi; şeffaf karşılaştırma noktası." },
  { m: "Random Forest, XGBoost", s: "Gerçek veri bekleniyor", d: "Ortak öznitelikler üzerinde ağaç modelleri." },
  { m: "LSTM", s: "Gerçek veri bekleniyor", d: "Geçmiş döngü pencerelerinden dizi modeli." },
  { m: "Kompakt Transformer", s: "Gerçek veri bekleniyor", d: "LSTM ile aynı parametre bütçesinde adil karşılaştırma." },
];

export default function YontemPage() {
  return (
    <div className="page">
      <span className="kicker">Araştırma</span>
      <h1>Arka plandaki araştırma</h1>
      <div className="note">Bu bölüm teknik okuyucular içindir. Araç sahibiyseniz <Link href="/degerlendir">değerlendirme aracını</Link> kullanın. Laboratuvar hücre verisiyle çalışanlar için <Link href="/tahmin">hücre verisiyle tahmin aracı</Link> ve <Link href="/veri">veri setleri</Link> sayfaları var.</div>
      <p className="lede narrow">Araştırma sorusu: bir veri setinde ölçülen tahmin başarısı, başka bir laboratuvarın hücrelerine aktarıldığında korunur mu? Bunu ölçmek için hedef tanımları ve veri ayrımları deneylerden önce sabitlendi.</p>

      <h2>Hedefler</h2>
      <div className="formula">SOH = 100 × Q / Q<sub>nominal</sub> &nbsp;·&nbsp; EOL: SOH &lt; %80 ve 3 döngü kalıcı &nbsp;·&nbsp; RUL = n<sub>EOL</sub> − n</div>
      <ul className="plain">
        <li>Tek döngülük kapasite düşüşleri (dinlenme sonrası toparlanma, ölçüm hatası) ömür sonu sayılmaz.</li>
        <li>Eşiğe ulaşmadan biten hücreler sağdan sansürlüdür: son kayıt ömür sonu sayılmaz ve RUL eğitiminden çıkarılır.</li>
        <li>SOH tahmininde kapasiteyi doğrudan yeniden üreten girdiler (aynı döngünün kapasitesi, sabit akımda deşarj süresi) kullanılmaz.</li>
      </ul>

      <h2>Görevler</h2>
      <div className="scroll">
        <table className="wide">
          <thead><tr><th>Görev</th><th>Tahmin anı</th><th>Kullanılabilen bilgi</th></tr></thead>
          <tbody>{TASKS.map((t) => <tr key={t.k}><td><b>{t.k}</b> {t.t}</td><td>{t.when}</td><td>{t.input}</td></tr>)}</tbody>
        </table>
      </div>

      <h2>Değerlendirme</h2>
      <ul className="plain">
        <li><b>Hücre bazlı ayrım:</b> bir hücrenin tüm döngüleri yalnız eğitimde, yalnız doğrulamada ya da yalnız testte bulunur.</li>
        <li><b>Veri seti içi:</b> protokol gruplarına göre dengelenmiş 5 katlama; model seçimi ayrı doğrulama hücreleriyle yapılır.</li>
        <li><b>Veri setleri arası:</b> NASA → MIT, CALCE → MIT, NASA + CALCE → MIT ve diğer yönler. Hedef veri seti modele, ölçeklemeye veya model seçimine hiç girmez.</li>
        <li>Test verisi, model ve hiperparametre seçimi dondurulmadan açılamaz; bu kural kodla zorunlu tutulur.</li>
      </ul>

      <h2>Modeller</h2>
      <div className="models">
        {MODELS.map((m) => <div key={m.m}><h3>{m.m}</h3><span className={m.s.startsWith("Bu") ? "ok" : "wait"}>{m.s}</span><p>{m.d}</p></div>)}
      </div>
    </div>
  );
}
