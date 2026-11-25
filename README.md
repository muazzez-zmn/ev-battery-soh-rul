# Elektrikli Araç Bataryalarında SOH ve RUL Tahmini: Veri Setleri Arası Genelleme

Bilgisayar mühendisliği tasarım çalışması. Laboratuvar yaşlandırma verileriyle eğitilen modellerin, **başka bir laboratuvarın, kimyanın ve protokolün** hücrelerinde ne kadar iyi çalıştığını ölçer:

- **SOH:** sağlık durumu, nominal kapasiteye göre %.
- **RUL:** %80 SOH eşiğine kalan döngü sayısı.

| | |
|---|---|
| **Veri** | NASA PCoE (34 hücre), CALCE CS2 (15 hücre), MIT-Stanford/Severson (124 hücre) |
| **Modeller** | Referanslar (ortalama, ortalama ömür − yaş, eğim ekstrapolasyonu, ridge), Random Forest, XGBoost, LSTM, kompakt Transformer |
| **Protokol** | Hücre bazlı ayrım; kaynakta seçim, test hücreleri tek sefer ve kilitli (`DataAccessGuard`); hedefte hiçbir şey fit edilmez |
| **Sonuçlar** | [`reports/results.md`](https://github.com/muazzez-zmn/ev-battery-soh-rul/blob/sonuclar-tam/reports/results.md) (`sonuclar-tam` dalı; deney çıktılarından otomatik üretilir) |

## Proje yapısı

```
src/
  data/            # edinme (acquire), ortak şema (schema), adaptörler: nasa, calce, severson
  targets.py       # SOH / EOL / RUL tanımları, sansür politikası, sızıntı denetimleri (#8)
  splits.py        # hücre bazlı split'ler ve test kilidi (#9)
  analysis/        # keşifsel analiz (eda, #10) ve hata analizi (errors, #18)
  features/        # yalnız geçmişe bakan öznitelikler ve katalog (#11)
  models/          # referanslar, RF, XGBoost (registry); LSTM ve Transformer (sequence) (#12–#15)
  evaluation/      # makro/mikro metrikler, kapsama (#12)
  benchmark.py     # veri seti içi ve veri setleri arası benchmark (#16)
  serve/           # model paketi ve girdi sözleşmesi (#19)
  results.py       # rapor tabloları (#21)
app/api.py         # FastAPI tahmin servisi (#19)
web/               # Next.js web uygulaması (#20)
configs/           # senaryolar, hedefler, EDA kararları, hücre grupları
splits/v1/         # dondurulmuş split dosyaları
docs/              # yöntem belgeleri (aşağıda)
tests/             # ~200 test (CI'da her PR'da)
```

## Yeniden üretim

### Gerçek veriyle, bilgisayara veri indirmeden (önerilen)

GitHub'da **Actions → real-data → Run workflow** seçilir:

1. **Veri:** NASA, CALCE ve isteğe bağlı olarak Severson GitHub'ın çalıştırıcısına indirilir ve SHA-256 ile doğrulanır.
2. **Akış:** Adaptör raporları → EDA → öznitelikler → benchmark → hata analizi → model paketi → sonuç tabloları.
3. **Sonuçlar:** Küçük çıktılar (Markdown, CSV, PNG) yalnız `reports/` içeren bir dala yazılır (`sonuclar` veya `sonuclar-tam`).

### Yerelde

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install torch --index-url https://download.pytorch.org/whl/cpu   # LSTM/Transformer için
pip install -r requirements-api.txt                                  # servis için

python -m src.data.acquire download --dataset nasa calce severson   # ~10 GB (Severson 8,3 GB)
python -m src.data.acquire extract  --dataset nasa calce
bash scripts/real_data.sh "nasa calce severson" "report eda features benchmark errors package summary" data/raw
```

Veri olmadan hızlı deneme:

```bash
pytest -q
python -m src.analysis.eda smoke --out reports/tmp/eda
```

### Tahmin servisi

```bash
python -m src.serve.package --features reports/real/features --out models/package
MODEL_DIR=models/package uvicorn app.api:app --port 8000
```

Girdi sözleşmesi ve örnekler için [`docs/api.md`](docs/api.md).

## Yöntem belgeleri

| Konu | Belge |
|---|---|
| Araştırma soruları ve kapsam | [`docs/research_scope.md`](docs/research_scope.md) |
| Veri kaynakları, lisans ve atıf | [`docs/data_sources.md`](docs/data_sources.md) |
| Ortak şema ve birimler | [`docs/data_dictionary.md`](docs/data_dictionary.md) |
| Adaptörler | [`docs/adapters/`](docs/adapters) |
| Hedef tanımları ve sansür | [`docs/target_protocol.md`](docs/target_protocol.md) |
| Deney protokolü ve split'ler | [`docs/experiment_protocol.md`](docs/experiment_protocol.md) |
| Keşifsel analiz ve karışık etkenler | [`docs/eda.md`](docs/eda.md) |
| Öznitelikler ve katalog | [`docs/features.md`](docs/features.md) |
| Benchmark, modeller, metrikler, hata analizi | [`docs/benchmark.md`](docs/benchmark.md) |
| Tahmin servisi | [`docs/api.md`](docs/api.md) |

## Bilinen sınırlar

- **Karışık etkenler:** Kimya, hücre biçimi, sıcaklık ve şarj/deşarj rejimi veri setiyle birlikte değişir. Bu yüzden veri setleri arası hata farkı tek bir etkene (ör. "kimya etkisi") atfedilemez ([`docs/eda.md`](docs/eda.md)).
- **Küçük örneklem:** NASA ve CALCE'de hücre sayısı az, birçok hücre sansürlü (EOL'e ulaşmadan bitmiş). Hücre bazlı güven aralıkları bu yüzden geniştir.
- **Laboratuvar hücresi ≠ araç paketi:** Sonuçlar tek hücre laboratuvar testlerinden gelir. Araç paketine doğrudan genellenemez.
- **Belirsizlik:** Model tahmin aralığı üretmez. Servis ve arayüz uydurma güven yüzdesi göstermez.
- **İkinci ömür ve güvenlik:** İkinci ömür veya güvenlik kararları bu modellere dayandırılamaz; ek testler gerekir.

## Lisans ve atıf

Veri setleri kendi lisans ve atıf koşullarıyla kullanılır ([`docs/data_sources.md`](docs/data_sources.md)). Ham veri depoya eklenmez.
