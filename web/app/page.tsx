import Link from "next/link";
import { assess, DEFAULTS, FLEET, fmtPct, fmtYears } from "@/lib/owner";

const EXAMPLE = assess({ ...DEFAULTS, ageYears: 3, km: 52000, chemistry: "nmc", sohSource: "reported", sohReported: 93, rangeNew: 450, dc: "sometimes", chargeLimit: "90", idleExtreme: "sometimes", climate: "hot", parking: "outdoor" });

const RATES = [
  { label: "Çoğunlukla evde / AC şarj", rate: FLEET.lowDcRate },
  { label: "Tüm araçların ortalaması", rate: FLEET.averageRate },
  { label: "Ağırlıklı 100 kW üstü hızlı şarj", rate: FLEET.highPowerDcRate },
];
const tr = (v: number) => v.toLocaleString("tr-TR", { maximumFractionDigits: 1 });

const FAQ = [
  {
    q: "Kışın menzilim neden bu kadar düşüyor? Batarya mı bozuluyor?",
    a: "Hayır. Soğukta bataryanın içindeki kimyasal tepkimeler yavaşlar ve kabin ısıtması enerji harcar; menzil geçici olarak düşer. Hava ısınınca menzil geri gelir. Kalıcı kapasite kaybını görmek için yaz değerini yaz değeriyle karşılaştırın.",
  },
  {
    q: "Batarya bir gün aniden biter mi?",
    a: "Normalde hayır. Bataryalar yavaş ve kademeli yıpranır. Batarya sağlığı %80'e indiğinde araç çalışmaya devam eder, yalnızca menzil kısalır. Ani arızalar mümkündür ama nadirdir; garanti süresi içindeyse batarya garantisi kapsamındadır.",
  },
  {
    q: "Bataryayı değiştirmem gerekecek mi?",
    a: "Gerçek araç verilerine göre ortalama hızla yıpranan bir batarya 8 yılın sonunda hâlâ kapasitesinin yaklaşık %82'sini korur. Çoğu sürücü için batarya, aracın kullanım ömrü boyunca yeterli kalır.",
  },
  {
    q: "İkinci el elektrikli araç alırken neye bakmalıyım?",
    a: "Satıcıdan güncel bir batarya sağlık (SOH) raporu isteyin, batarya garantisinin ne kadar kaldığını ve garantinin yeni sahibe geçip geçmediğini öğrenin. Aracın yaşına göre SOH'u bu sitedeki değerlendirmeyle karşılaştırabilirsiniz.",
  },
  {
    q: "Buradaki tahmin ne kadar güvenilir?",
    a: "Tahmin, binlerce gerçek aracın ortalama yıpranma hızına ve sizin verdiğiniz bilgilere dayanır. Elinizde ölçülmüş bir SOH değeri varsa sonuç çok daha güvenilir olur. Yine de bu bir teşhis değildir; resmi değerlendirme yetkili serviste yapılır.",
  },
];

export default function Home() {
  return (
    <>
      <section className="hero">
        <div className="hero-text">
          <span className="kicker">Elektrikli araç sahipleri için</span>
          <h1>Aracınızın bataryası ne kadar sağlıklı, daha kaç yıl iyi gider?</h1>
          <p className="lede">Birkaç soruyu yanıtlayın; bataryanızın bugünkü durumunu, menzilinizin nasıl değişeceğini, garantinizin ne söylediğini ve ömrünü uzatmak için neler yapabileceğinizi gösterelim. Ücretsiz, kayıt gerektirmez, yaklaşık 2 dakika sürer.</p>
          <div className="row">
            <Link className="btn" href="/degerlendir">Bataryamı değerlendir</Link>
            <Link className="link" href="/bakim">Bakım rehberini oku</Link>
          </div>
        </div>
        <figure className="hero-card" aria-label="Örnek değerlendirme sonucu">
          <div className="mini-head"><span>Örnek sonuç</span><b>3 yaşında, 52 000 km</b></div>
          <div className="mini-body">
            <div className="gauge"><div className="gauge-cell"><i style={{ height: `${EXAMPLE.soh}%` }} /></div><b>{fmtPct(EXAMPLE.soh)}</b><span>batarya sağlığı</span></div>
            <ul>
              <li><span>Genel durum</span><b className="ok">{EXAMPLE.statusTitle}</b></li>
              <li><span>%80'e kalan süre</span><b>~{fmtYears(EXAMPLE.yearsTo80)}</b></li>
              <li><span>Garanti sonunda</span><b>~{fmtPct(Math.round(EXAMPLE.warranty.sohAtEnd))}</b></li>
              <li><span>Önerilerle kazanç</span><b>+{fmtYears(EXAMPLE.improved?.gainYears ?? 0)}</b></li>
            </ul>
          </div>
          <figcaption>Sizin sonucunuz girdiğiniz bilgilere göre hesaplanır.</figcaption>
        </figure>
      </section>

      <section className="band alt">
        <h2>Önce temel kavram: batarya sağlığı (SOH)</h2>
        <p className="lede narrow">Bataryayı bir su deposu gibi düşünün. Yıllar içinde depo yavaş yavaş küçülür; aynı “doluluk” daha az su demektir. Batarya sağlığı, deponun bugün yeniyken olduğu hacmin yüzde kaçı olduğunu söyler.</p>
        <div className="compare">
          <div>
            <h3>Şarj yüzdesi (SOC)</h3>
            <p className="big">%0–100</p>
            <p>Deponun şu an ne kadar dolu olduğu. Her gün değişir; göstergede gördüğünüz yüzde budur.</p>
          </div>
          <div className="hl">
            <h3>Batarya sağlığı (SOH)</h3>
            <p className="big">%100 → zamanla azalır</p>
            <p>Deponun ne kadar büyük kaldığı. Yavaş değişir; yeni araçta %100'dür. %90 SOH, tam dolu bataryanın yeniye göre %10 daha az enerji tuttuğu ve menzilin kabaca o kadar kısaldığı anlamına gelir.</p>
          </div>
        </div>
      </section>

      <section className="band">
        <h2>Bataryalar neden yıpranır?</h2>
        <div className="ds">
          <div><h3>Zaman (takvim yaşlanması)</h3><p>Araç hiç kullanılmasa da batarya yaşlanır. Sıcaklık ve bataryanın uzun süre çok dolu ya da çok boş beklemesi bu yaşlanmayı hızlandırır.</p></div>
          <div><h3>Kullanım (şarj ve deşarj)</h3><p>Her şarj ve sürüş küçük bir aşınma yaratır. Özellikle yüksek güçlü hızlı şarj, bataryayı ısıttığı ve zorladığı için en etkili faktördür.</p></div>
          <div><h3>Sizin elinizde olanlar</h3><p>Hızlı şarjı ne sıklıkla kullandığınız, şarj sınırınız, aracı nerede park ettiğiniz ve uzun süre nasıl beklettiğiniz yıpranma hızını değiştirir.</p></div>
        </div>
      </section>

      <section className="band alt">
        <h2>Gerçek hayatta ne kadar hızlı?</h2>
        <p className="lede narrow">Filo takip şirketi Geotab, 21 farklı modelden 22 700'den fazla elektrikli aracın verisini inceledi. Bataryalar ortalama yılda %{tr(FLEET.averageRate)} kapasite kaybediyor. Bu hızla 8 yıl sonra batarya hâlâ kapasitesinin yaklaşık %{tr(100 - 8 * FLEET.averageRate)}'ini korur.</p>
        <div className="bars">
          {RATES.map((r) => (
            <div key={r.label} className="bar">
              <span>{r.label}</span>
              <div><i style={{ width: `${(r.rate / 3.2) * 100}%` }} /><b>%{tr(r.rate)} / yıl</b></div>
              <small>8 yıl sonra ≈ %{tr(100 - 8 * r.rate)}</small>
            </div>
          ))}
        </div>
        <p className="muted">Sıcak iklimde kullanılan araçlar yılda yaklaşık %{tr(FLEET.hotClimatePenalty)} daha hızlı yıpranıyor. Kaynak: Geotab EV Battery Health çalışması (2025 analizi, Ocak 2026'da yayımlandı).</p>
      </section>

      <section className="band">
        <h2>Garanti ne söylüyor?</h2>
        <div className="split">
          <div>
            <p className="big">8 yıl / 160 000 km · %70</p>
            <p>Pek çok üretici bataryayı 8 yıl veya 160 000 km (hangisi önce dolarsa) garanti eder. Bu sürede batarya sağlığı %70'in altına inerse batarya onarılır veya değiştirilir. Bazı markalarda süre veya kilometre farklıdır; kendi garanti belgenizi kontrol edin.</p>
          </div>
          <div>
            <h3>SOH değerimi nereden öğrenirim?</h3>
            <ul className="plain">
              <li><b>Araç menüsü veya mobil uygulaması:</b> Bazı markalar batarya sağlığını doğrudan gösterir.</li>
              <li><b>Yetkili servis:</b> Bakım sırasında batarya sağlık raporu isteyin. Bazı üreticiler ikinci el araçlar için SOH sertifikası da verir.</li>
              <li><b>OBD-II okuyucu:</b> Uygun bir okuyucu ve modelinize uyan bir uygulamayla SOH okunabilir.</li>
            </ul>
          </div>
        </div>
      </section>

      <section className="band alt">
        <h2>Değerlendirme nasıl işliyor?</h2>
        <ol className="steps">
          <li><b>1</b><h3>Aracınızı anlatın</h3><p>Tescil tarihi, kilometre ve biliyorsanız batarya tipi.</p></li>
          <li><b>2</b><h3>Batarya durumunu girin</h3><p>Biliyorsanız SOH değeri ya da menzil karşılaştırması. Bilmiyorsanız benzer araçların verisini kullanırız.</p></li>
          <li><b>3</b><h3>Alışkanlıklarınızı seçin</h3><p>Hızlı şarj, şarj sınırı, iklim ve park. Sonuçta bugünkü durumu, geleceği ve size özel önerileri görürsünüz.</p></li>
        </ol>
        <Link className="btn" href="/degerlendir">Değerlendirmeye başla</Link>
      </section>

      <section className="band">
        <h2>Sık sorulan sorular</h2>
        <div className="faq">
          {FAQ.map((f) => <details key={f.q}><summary>{f.q}</summary><p>{f.a}</p></details>)}
        </div>
      </section>
    </>
  );
}
