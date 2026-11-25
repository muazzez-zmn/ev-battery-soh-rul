import type { Metadata } from "next";
import Link from "next/link";
import { FLEET } from "@/lib/owner";

export const metadata: Metadata = { title: "Batarya bakım rehberi · Batarya Ömrü" };

const tr = (v: number) => v.toLocaleString("tr-TR", { maximumFractionDigits: 1 });

const RULES = [
  { n: "1", t: "Günlük şarjı kılavuza göre ayarlayın", d: "NMC/NCA bataryalarda günlük %80–90, LFP bataryalarda üreticinin önerdiği gibi %100." },
  { n: "2", t: "Hızlı şarjı ihtiyaç anına saklayın", d: "Gerçek araç verilerinde en büyük yıpranma etkeni yüksek güçlü hızlı şarj." },
  { n: "3", t: "Uzun süre çok dolu ya da çok boş bırakmayın", d: "Kısa süreli %100 sorun değil; günlerce böyle beklemesi sorun." },
  { n: "4", t: "Sıcaktan koruyun", d: "Yazın gölgede park edin; sıcak iklimde yıpranma yılda yaklaşık %0,4 daha hızlı." },
  { n: "5", t: "Kışın ön ısıtmayı şarjdayken yapın", d: "Bataryayı prizden gelen enerjiyle ısıtın, menziliniz korunsun." },
  { n: "6", t: "Yazılımı güncel tutun", d: "Batarya yönetim sistemi güncellemeleri hem ömrü hem menzil hesabını iyileştirir." },
];

const MYTHS = [
  { m: "Her gün %100'e şarj etmek her bataryaya zarar verir.", f: "NMC/NCA bataryalar için günlük %80–90 önerilir. LFP bataryalarda ise üreticiler genellikle %100'e kadar şarjı ve düzenli tam doluluğu öneriyor." },
  { m: "Batarya tamamen bitmeden şarj etmemek gerekir.", f: "Bu eski nikel bataryalar için geçerliydi. Lityum iyon bataryalarda bu gerekmez; kısa ve sık şarj sorun değildir, neredeyse boş bekletmek ise yıpratır." },
  { m: "Hızlı şarj bataryayı kısa sürede bitirir.", f: `Bitirmez ama hızlandırır: ağırlıklı 100 kW üstü kullananlarda yıllık kayıp ortalama %${tr(FLEET.highPowerDcRate)}, az kullananlarda %${tr(FLEET.lowDcRate)}. Yolculukta hızlı şarj kullanmakta sakınca yok.` },
  { m: "Kışın menzil düştüyse batarya bozulmuştur.", f: "Soğukta menzil geçici olarak düşer, bahar gelince geri döner. Kalıcı kaybı anlamak için yazı yazla karşılaştırın." },
  { m: "Elektrikli aracın bataryası 4–5 yılda değiştirilir.", f: `Ortalama yıpranma hızıyla batarya 8 yıl sonra hâlâ kapasitesinin yaklaşık %${tr(100 - 8 * FLEET.averageRate)}'ini korur. Çoğu araçta batarya aracın kullanım ömrü boyunca yeterli kalır.` },
];

const TOC = [
  ["sarj-seviyesi", "Şarj seviyesi"], ["hizli-sarj", "Hızlı şarj"], ["sicak", "Sıcak havada"], ["soguk", "Soğuk havada"],
  ["park", "Uzun süre park"], ["surus", "Sürüş ve yazılım"], ["mitler", "Doğru bilinen yanlışlar"], ["kontrol", "Kontrol listesi"], ["ikinci-el", "İkinci el alırken"],
] as const;

export default function BakimPage() {
  return (
    <div className="page guide">
      <span className="kicker">Rehber</span>
      <h1>Bataryanızı daha uzun ömürlü kullanmanın yolları</h1>
      <p className="lede narrow">İyi haber: modern elektrikli araç bataryaları sanıldığından çok daha dayanıklı ve onları korumak için büyük fedakârlıklar gerekmiyor. Birkaç alışkanlık, yıllar içinde menzilinizi korur ve aracınızın ikinci el değerini yükseltir.</p>

      <div className="rules">
        {RULES.map((r) => <div key={r.n}><b>{r.n}</b><h3>{r.t}</h3><p>{r.d}</p></div>)}
      </div>

      <nav className="toc" aria-label="İçindekiler">
        <h2>Bu rehberde</h2>
        <ol>{TOC.map(([id, t]) => <li key={id}><a href={`#${id}`}>{t}</a></li>)}</ol>
      </nav>

      <section id="sarj-seviyesi">
        <h2>Şarj seviyesi: %80 mi, %100 mü?</h2>
        <p>Cevap bataryanızın kimyasına bağlıdır. Bugünkü elektrikli araçlarda iki ana tip var:</p>
        <div className="compare">
          <div>
            <h3>NMC / NCA (çoğu araç)</h3>
            <ul className="plain">
              <li>Günlük kullanımda şarj sınırını <b>%80–90</b>'a ayarlayın.</li>
              <li>%100'ü uzun yolculuklar için kullanın ve tam dolunca çok bekletmeden yola çıkın.</li>
              <li>Sık sık %70'ten %80'e şarj etmek sorun değildir; NMC bataryalar kısa şarjlara dayanıklıdır.</li>
            </ul>
          </div>
          <div>
            <h3>LFP (lityum demir fosfat)</h3>
            <ul className="plain">
              <li>Üreticiler genellikle <b>%100'e kadar</b> şarjı öneriyor; örneğin Tesla LFP araçlarda haftada en az bir kez, Ford bazı modellerde ayda en az bir kez tam doluluk istiyor.</li>
              <li>Tam doluluk, kalan şarj ve menzil göstergesinin doğru kalması için gereklidir.</li>
              <li>LFP, yüksek doluluğa ve hızlı şarja NMC'den daha toleranslıdır.</li>
            </ul>
          </div>
        </div>
        <div className="note"><b>Batarya tipimi nasıl anlarım?</b> Kullanım kılavuzuna veya araç kataloğuna bakın. Aracınızın şarj ekranı günlük kullanım için %100 öneriyorsa büyük olasılıkla LFP'dir. Kılavuzdaki öneri her zaman genel tavsiyelerden önce gelir.</div>
        <p>Her iki tipte de ortak kural: bataryayı <b>neredeyse boşken uzun süre bekletmeyin</b>. Geotab verilerine göre yıpranma, araçlar zamanlarının çok büyük bölümünü tam doluya ya da tam boşa yakın geçirdiğinde belirgin şekilde hızlanıyor; ara sıra tam dolu ya da düşük olmak sorun yaratmıyor.</p>
      </section>

      <section id="hizli-sarj">
        <h2>Hızlı şarj: yolculuğun dostu, günlük şarjın değil</h2>
        <div className="bars">
          <div className="bar"><span>Şarjların %12'sinden azı hızlı şarj</span><div><i style={{ width: `${(FLEET.lowDcRate / 3.2) * 100}%` }} /><b>%{tr(FLEET.lowDcRate)} / yıl</b></div></div>
          <div className="bar"><span>Şarjların %12'sinden fazlası hızlı şarj</span><div><i style={{ width: `${(FLEET.highDcRate / 3.2) * 100}%` }} /><b>%{tr(FLEET.highDcRate)} / yıl</b></div></div>
          <div className="bar"><span>Ağırlıklı 100 kW üstü hızlı şarj</span><div><i style={{ width: `${(FLEET.highPowerDcRate / 3.2) * 100}%` }} /><b>%{tr(FLEET.highPowerDcRate)} / yıl</b></div></div>
        </div>
        <ul className="plain">
          <li><b>Günlük şarjı evde veya AC istasyonda yapın.</b> Yavaş şarj bataryayı daha az ısıtır ve zorlar.</li>
          <li><b>Hızlı şarjda %80'de durun.</b> %80'den sonra şarj zaten yavaşlar; 80'den 100'e çıkmak kabaca 0'dan 80'e çıkmak kadar sürebilir. Hem zaman kazanırsınız hem bataryayı korursunuz.</li>
          <li><b>Kışın hızlı şarjdan önce bataryayı ısıtın.</b> Birçok araçta navigasyonda şarj istasyonunu hedef seçmek bataryayı otomatik ısıtır; şarj daha hızlı ve daha az zorlayıcı olur.</li>
          <li><b>Yolculukta çekinmeyin.</b> Hızlı şarj bataryayı bozmaz; yalnızca sık ve varsayılan şarj yöntemi olduğunda yıpranmayı hızlandırır.</li>
        </ul>
      </section>

      <section id="sicak">
        <h2>Sıcak havada</h2>
        <p>Sıcaklık, bataryayı yaşlandıran önemli etkenlerden biridir (hızlı şarjın etkisi daha büyüktür). Geotab'ın verisinde günlerinin %35'inden fazlası 25 °C üstünde geçen araçlar yılda yaklaşık %{tr(FLEET.hotClimatePenalty)} daha hızlı yıpranıyor. Akdeniz ve Güneydoğu gibi sıcak bölgelerde bu fark birkaç yılda belirgin hale gelir.</p>
        <ul className="plain">
          <li>Mümkünse <b>gölgede veya kapalı otoparkta</b> park edin. Güçlü güneş altında batarya çok ısınabilir.</li>
          <li>Yazın aracı uzun süre <b>tam dolu bırakmayın</b>; sıcak ve yüksek doluluk birlikte en yıpratıcı ikilidir.</li>
        </ul>
      </section>

      <section id="soguk">
        <h2>Soğuk havada</h2>
        <p>Soğuk, kalıcı yıpranmadan çok <b>geçici menzil kaybı</b> yaratır: kimyasal tepkimeler yavaşlar, ısıtma enerji harcar. Volvo'nun kılavuzunda belirtildiği gibi soğuk bataryada araç performansı geçici olarak sınırlar ve bu durumda sürmek bataryaya zarar vermez.</p>
        <ul className="plain">
          <li><b>Ön ısıtmayı şarjdayken yapın.</b> Yola çıkmadan önce aracı prize bağlıyken kabini ve bataryayı ısıtın; enerji bataryadan değil prizden gelir.</li>
          <li>Koltuk ve direksiyon ısıtması, kabin ısıtmasından çok daha az enerji harcar.</li>
          <li>Soğukta şarj daha yavaş olabilir; bu normaldir.</li>
        </ul>
      </section>

      <section id="park">
        <h2>Uzun süre kullanmayacaksanız</h2>
        <p>Tatil, yurt dışı veya başka bir nedenle aracı haftalarca kullanmayacaksanız:</p>
        <ul className="plain">
          <li>Bataryayı <b>yaklaşık %50</b> civarında bırakın. Ford bir aydan uzun beklemelerde yaklaşık %50, Volvo %40–50 öneriyor.</li>
          <li>Ara sıra kontrol edin; Volvo şarj %20'nin altına inerse yeniden şarj etmeyi öneriyor.</li>
          <li>Serin, gölge bir yer seçin ve aşırı sıcaktan koruyun.</li>
          <li>Küçük 12 V akü de boşalabilir; uzun beklemeler için kılavuzdaki adımları izleyin. Üreticilerin önerileri farklı olduğundan son söz kullanım kılavuzunuzundur.</li>
        </ul>
      </section>

      <section id="surus">
        <h2>Sürüş tarzı ve yazılım</h2>
        <ul className="plain">
          <li><b>Yumuşak hızlanın, erken yavaşlayın.</b> Ani ve sert hızlanmalar bataryadan yüksek akım çeker; rejeneratif frenleme ise enerjiyi geri kazanır.</li>
          <li><b>Yüksek hızda menzil hızla düşer.</b> Otoyolda birkaç km/sa yavaş gitmek menzili belirgin artırır.</li>
          <li><b>Yazılım güncellemelerini atlamayın.</b> Batarya yönetim sistemi güncellemeleri şarj, ısıl yönetim ve menzil hesabını iyileştirebilir.</li>
          <li><b>SOH'u yılda bir kontrol edin.</b> Bakımda batarya sağlık raporu isteyin ve <Link href="/degerlendir">değerlendirmeyi</Link> tekrarlayın; gidişatı böyle izlersiniz.</li>
        </ul>
      </section>

      <section id="mitler">
        <h2>Doğru bilinen yanlışlar</h2>
        <div className="myths">
          {MYTHS.map((x) => (
            <div key={x.m}><p className="myth"><span>Yanlış</span>{x.m}</p><p className="fact"><span>Doğrusu</span>{x.f}</p></div>
          ))}
        </div>
      </section>

      <section id="kontrol">
        <h2>Kontrol listesi</h2>
        <div className="checks">
          <div><h3>Her gün</h3><ul><li>Şarj sınırı kılavuza uygun (NMC: %80–90, LFP: genellikle %100)</li><li>Mümkünse evde veya AC istasyonda şarj</li><li>Kışın ön ısıtma prize bağlıyken</li></ul></div>
          <div><h3>Her ay</h3><ul><li>LFP ise en az bir kez %100'e kadar şarj (kılavuz haftalık diyorsa haftada bir)</li><li>Yazılım güncellemesi var mı?</li><li>Hızlı şarj oranınız şarjların sekizde birini geçti mi?</li></ul></div>
          <div><h3>Her yıl</h3><ul><li>Bakımda batarya sağlık (SOH) raporu</li><li>Bu sitede değerlendirmeyi tekrarlayın</li><li>Garanti bitimine ne kaldığını not edin</li></ul></div>
        </div>
      </section>

      <section id="ikinci-el">
        <h2>İkinci el alırken</h2>
        <ul className="plain">
          <li><b>Güncel SOH raporu isteyin.</b> Yetkili servis raporu en güvenilir kaynaktır; bazı üreticiler ikinci el araçlar için SOH sertifikası verir.</li>
          <li><b>Yaşına göre karşılaştırın.</b> Ortalama araç yılda yaklaşık %{tr(FLEET.averageRate)} kaybeder; 4 yaşındaki bir araçta %90 civarı SOH normaldir. <Link href="/degerlendir">Değerlendirme aracı</Link> bunu sizin için yapar.</li>
          <li><b>Garantiyi kontrol edin.</b> Batarya garantisinin ne kadar kaldığını ve yeni sahibe devredilip devredilmediğini öğrenin.</li>
          <li><b>Şarj geçmişini sorun.</b> Sürekli hızlı şarjla kullanılmış bir araç, aynı yaştaki diğerlerinden daha hızlı yıpranmış olabilir.</li>
        </ul>
      </section>

      <div className="cta">
        <h2>Kendi bataryanız ne durumda?</h2>
        <p>Alışkanlıklarınızı girin; bugünkü durumu, gelecek yılları ve size özel önerileri görün.</p>
        <Link className="btn" href="/degerlendir">Bataryamı değerlendir</Link>
      </div>

      <section className="sources">
        <h2>Kaynaklar</h2>
        <ul>
          <li><a href="https://www.geotab.com/blog/ev-battery-health/">Geotab, How long do electric car batteries last? (2025 analizi)</a></li>
          <li><a href="https://www.geotab.com/press-release/ev-battery-health-degradation-fast-charging-study/">Geotab basın bülteni, 13 Ocak 2026</a></li>
          <li><a href="https://www.ford.com/support/how-tos/more-vehicle-topics/batteries/how-do-i-check-my-electric-vehicles-battery/">Ford: elektrikli araç bataryasının bakımı (LFP ve NCM şarj önerileri)</a></li>
          <li><a href="https://www.ford.com/support/how-tos/vehicle-models/mustang-mach-e/how-can-i-prepare-my-electric-vehicle-for-long-term-storage">Ford: uzun süreli park hazırlığı</a></li>
          <li><a href="https://volvocars.com/en-ca/support/car/xc40-recharge-pure-electric/21w22/article/bd79b9d8f5cb406ec0a801516e61d3b1">Volvo: yüksek gerilim bataryalı araçların uzun süreli park edilmesi</a></li>
          <li><a href="https://volvocars.com/en-ca/support/car/ex30/article/f558786dce01385ec0a8b04a5cd4f99b-64e6c69fb31fe0e7c0a8b05d07769e5b-8664b2fa77a7e089c0a8296870d1a409">Volvo: batarya sağlığı ve performansının yönetimi (sıcak ve soğuk hava)</a></li>
          <li><a href="https://insideevs.com/news/557527/tesla-model3-lfp-charging-recommendations/">InsideEVs: Tesla'nın LFP bataryalar için %100 şarj önerisi</a></li>
          <li><a href="https://www.polestar.com/hk/support/faq/warranty/">Polestar: 8 yıl / 160 000 km, %70 SOH batarya garantisi (garanti koşullarına örnek)</a></li>
        </ul>
        <p className="muted">Bu rehber genel bilgilendirme amaçlıdır. Aracınızın kullanım kılavuzu ve üreticinin önerileri her zaman önceliklidir.</p>
      </section>
    </div>
  );
}
