# Tahmin servisi (#19)

```bash
pip install -r requirements-api.txt
python -m src.serve.package --features reports/real/features --out models/package   # sunucu tarafında paket
MODEL_DIR=models/package uvicorn app.api:app --port 8000
```

## Model paketi (`src/serve/package.py`)

Paket iki dosyadan oluşur:

- **`<görev>.joblib`:** Eğitimdeki pipeline (imputer, ölçekleyici, model) ve öznitelik sırası. Servis yeniden fit etmez.
- **`<görev>.json`:** Meta veri:
  - sürüm (paket içeriğinin özeti), görev, model, öznitelik kümesi, parametreler, tohum
  - hedef tanımı: Q_ref = nominal, EOL %80, kalıcılık 3
  - en az geçmiş (SOH 5 döngü, RUL 20 döngü)
  - eğitim alanı: veri setleri, kimya, nominal kapasite, özniteliklerin %1–99 aralığı
  - hücre bazlı iç doğrulama skoru ve oluşturma zamanı

Varsayılan modeller SOH için `random_forest/common`, RUL için `random_forest/history`'dir.

> **Not:** İç doğrulama skoru, eğitimle aynı veri setlerindeki *yeni hücreler* içindir. Farklı bir veri setine (başka kimya, protokol) genelleme beklentisi için `reports/benchmark/summary.md`'deki veri setleri arası skorlara bakın.

## Uçlar

| Uç | Açıklama |
|---|---|
| `GET /health` | `{"status": "ok" \| "no_models", "tasks": [...]}` |
| `GET /models` | Sürüm, görev, öznitelikler, birim, hedef tanımı, gerekli geçmiş, eğitim alanı, iç doğrulama |
| `POST /predict` | JSON gövde (aşağıda) |
| `POST /predict/csv` | `file` (CSV, ≤ 2 MB), `nominal_capacity_Ah`, isteğe bağlı `chemistry` form alanları |

### Girdi sözleşmesi

Her satır bir döngüdür ve satırlar zaman sırasıyla verilir. En çok 5000 satır kabul edilir.

| Sütun | Birim | Zorunlu | Kural |
|---|---|---|---|
| `cycle_index` | — | evet | Tam sayı, kesin artan |
| `charge_time_s` | s | evet | 60–36 000 |
| `discharge_capacity_Ah` | Ah | RUL için | 0 – 1,5 × nominal |
| `temperature_mean_C`, `temperature_max_C` | °C | hayır | −40–90 / −40–120 |

İstek düzeyinde `nominal_capacity_Ah` (0,1–500) zorunlu, `chemistry` isteğe bağlıdır.

```json
{"nominal_capacity_Ah": 2.0, "chemistry": "LCO",
 "cycles": [{"cycle_index": 1, "charge_time_s": 10450, "discharge_capacity_Ah": 1.86}, ...]}
```

### Yanıt

```json
{"cycle_index": 60, "n_cycles": 60,
 "results": {
   "soh_pct":    {"value": 86.4, "model_version": "soh-random_forest-common-…", "unit": "SOH yüzde (nominal kapasiteye göre)",
                  "target_config": {...}, "suitability": {"ok": true, "warnings": [], "out_of_domain_features": [], ...}},
   "rul_cycles": {"value": 41.0, ...}}}
```

### Tahmin üretmeme ve uyarı davranışı

| Durum | Davranış |
|---|---|
| Zorunlu sütun yok, birim aralık dışında, sıra bozuk, tanınmayan sütun | `422` ve hata listesi |
| Geçmiş, gereken en az döngüden kısa | `value: null`, `reason: "yetersiz geçmiş…"` |
| RUL isteniyor ama kapasite geçmişi yok | `value: null`, `reason` |
| Kimya veya nominal kapasite eğitim alanında değil; öznitelik %1–99 aralığının dışında | Tahmin verilir; `suitability.ok = false` ve uyarılar listelenir |
| Model paketi yüklü değil | `503` |
| CSV 2 MB'den büyük | `413` |

Servis tahmin aralığı üretmez, bu yüzden yanıtta güven yüzdesi yoktur.

## Doğrulama

`tests/test_serve.py` şunları sınar:

- paket meta verisi
- geçerli ve bozuk istekler
- yetersiz geçmiş ve kapasite yokluğu
- alan dışı uyarıları
- **çevrimdışı tahmin ile API tahmininin eşitliği** (JSON ve CSV)
- boyut sınırı
