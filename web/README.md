# Batarya Ömrü — web arayüzü

Döngü verisinden batarya sağlık durumu (SOH) ve kalan faydalı ömür (RUL) tahmini yapan Next.js uygulaması. Araştırma prototipidir; sonuçlar laboratuvar hücrelerine dayanır ve gerçek EV paketleri için güvenlik, garanti veya ikinci ömür onayı değildir.

## Sayfalar

| Yol | İçerik |
|---|---|
| `/` | Proje tanıtımı ve örnek hücre üzerinde canlı tahmin grafiği |
| `/tahmin` | Tahmin aracı: CSV yükleme, kolon/birim kontrolü, önizleme, SOH/RUL kartları, geçmiş/tahmin/gerçek grafiği |
| `/veri` | Veri setleri, lisans ve atıf koşulları |
| `/yontem` | Hedef tanımları, görevler, değerlendirme protokolü, modeller |
| `POST /api/predict` | Programatik tahmin (aşağıda) |

## Çalıştırma

```bash
cd web
npm install
npm run dev        # http://localhost:3000
npm test           # hesap çekirdeği birim testleri (Node ≥ 22.18)
npm run build      # üretim derlemesi + tip denetimi
```

## Tahmin nasıl yapılıyor?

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
