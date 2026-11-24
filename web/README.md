# Batarya Ömrü — web arayüzü

Elektrikli araç sahiplerine bataryalarının sağlığını anlatan, değerlendiren ve bakım önerileri veren Next.js uygulaması. Ayrıca araştırmacılar için laboratuvar hücre verisiyle SOH/RUL tahmini yapan bir uzman aracı içerir. Sonuçlar bilgilendirme amaçlı tahminlerdir; teşhis, garanti veya ikinci el değerlemesi yerine geçmez.

## Sayfalar

| Yol | İçerik |
|---|---|
| `/` | Araç sahibi için bilgilendirme: SOH nedir, neden yıpranır, gerçek araç verileri, garanti, SSS |
| `/degerlendir` | 3 adımlı form: araç, batarya durumu (SOH / menzil / bilinmiyor), kullanım alışkanlıkları |
| `/sonuc` | Genel değerlendirme, SOH, %80'e kalan süre, garanti sonu beklentisi, yıllara göre grafik, alışkanlık karnesi, kişisel öneriler |
| `/bakim` | Batarya bakım rehberi: şarj seviyesi (NMC/LFP), hızlı şarj, sıcak/soğuk, uzun park, mitler, kontrol listesi, ikinci el; kaynaklı |
| `/tahmin` | Uzman aracı: hücre döngü CSV'si yükleme, kolon/birim kontrolü, SOH/RUL kartları, geçmiş/tahmin/gerçek grafiği |
| `/veri` | Veri setleri, lisans ve atıf koşulları |
| `/yontem` | Hedef tanımları, görevler, değerlendirme protokolü, modeller |
| `POST /api/predict` | Programatik tahmin (aşağıda) |

## Çalıştırma

```bash
cd web
npm install
npm run dev        # http://localhost:3000
npm test           # hesap birim testleri: lib/battery.ts ve lib/owner.ts (Node ≥ 22.18)
npm run build      # üretim derlemesi + tip denetimi
```

## Araç sahibi değerlendirmesi nasıl yapılıyor?

Hesaplar `lib/owner.ts` içindedir ve tarayıcıda çalışır. Form verisi sonuç sayfasına adresin `#` kısmıyla taşınır, bu yüzden sunucuya gitmez ve kaydedilmez.

- **Kaynak oranlar:** Geotab EV Battery Health (2025 analizi; 21 modelden 22 700+ araç). Ortalama yıllık kayıp %2,3; az hızlı şarj (<%12 oturum) %1,5; sık hızlı şarj %2,5; ağırlıklı 100 kW üstü %3,0. Sıcak iklim +%0,4, en yoğun kullanım +%0,8.
- **Kişisel hız:** Kullanıcı SOH ya da menzil verdiyse bugüne kadarki kayıp hızı alışkanlık modeliyle harmanlanır (ağırlık = yaş / 6, en az 0,2, en fazla 0,7). Ölçüm yoksa yalnız alışkanlık modeli kullanılır ve sonuç "tahmini" olarak işaretlenir.
- **Varsayımlar** (kaynakta sayısal karşılığı yok; `ASSUMPTIONS` sabitinde ve sonuç sayfasında açıkça listelenir): yılda 15–25 bin km için +%0,4; aracın sık sık çok dolu/boş beklemesi için +%0,3 (LFP'de yarısı); olası aralık hızın %75–135'i.
- **Sınırlar:** Kayıp doğrusal kabul edilir; model farkları ve arızalar hesaba katılmaz.

## Hücre verisiyle tahmin (uzman aracı) nasıl yapılıyor?

Hesaplar `lib/battery.ts` içindedir ve tarayıcıda çalışır; yüklenen dosya sunucuya gönderilmez.

- **SOH** = 100 × Q / Q<sub>nominal</sub>.
- **EOL**: SOH'un eşiğin (varsayılan %80) altına inip 3 döngü boyunca altında kaldığı ilk döngü. Kural, Python tarafındaki `src/targets.py` (#8) ile aynıdır. `tests/fixtures/eol_golden.json` Python'un ürettiği değerleri içerir ve `npm test` iki tarafın aynı sonucu verdiğini doğrular.
- **RUL (referans model)**: Tahmin anına kadarki geçmişin son %40'ına (en az 30 döngü) doğrusal ve üstel bozulma eğrisi uydurulur. Daha iyi uyan seçilip eşiğe kadar ileri taşınır. Aralık kalıntı bootstrap'ıyla hesaplanır; yalnız uydurma belirsizliğini içerir, modelin yapısal hatasını içermez.
- Tahmin anından sonraki veri modele verilmez; varsa yalnız gerçek değerle karşılaştırma için çizilir.

Referans model bir makine öğrenmesi modeli değildir. Random Forest, XGBoost ve LSTM modelleri (#13–#15) gerçek veriyle eğitildikten sonra FastAPI servisi (#19) üzerinden bağlanacaktır: `MODEL_API_URL` ortam değişkeni tanımlanırsa `/api/predict` istekleri o servise iletilir.

## Dosya biçimi

Döngü başına bir satır, virgül veya noktalı virgül ayraçlı CSV:

| Kolon | Zorunlu | Not |
|---|---|---|
| `cycle` (`cycle_index`, `döngü`) | Evet | Tekrarsız; sırasızsa sıralanır |
| `discharge_capacity_Ah` (`capacity_Ah`) | Evet* | *Ya da `discharge_capacity_mAh` (otomatik çevrilir) |
| `temperature_max_C` | Hayır | |

Reddedilen durumlar ve açıklamaları: eksik kolon, sayı olmayan değerler (%5'ten fazlası), tekrarlanan döngü, sıfır veya negatif kapasite, Ah kolonunda mAh değerleri, 30'dan az döngü, 5 MB / 20 000 satırdan büyük dosya.

Örnek dosya `public/ornek-sentetik-hucre.csv` **sentetiktir** (ölçüm değildir) ve depodaki `src/data/synthetic.py` ile üretilmiştir.

## API

```http
POST /api/predict
Content-Type: application/json

{ "csv": "cycle,discharge_capacity_Ah\n1,1.0974\n…", "nominalAh": 1.1, "thresholdPct": 80, "predictionCycle": 200 }
```

| Durum | Gövde |
|---|---|
| 200 | `{ model, issues, prediction: { status, nowCycle, sohNow, eolCycle, rul, rulLow, rulHigh, actual, … } }` |
| 400 | Geçersiz JSON veya parametre |
| 413 | Dosya çok büyük |
| 422 | `{ issues }`: dosya doğrulamadan geçmedi |
