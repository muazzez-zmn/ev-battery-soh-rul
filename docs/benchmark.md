# Benchmark protokolü (#12, #13, #16)

Kod: `src/benchmark.py`, modeller: `src/models/registry.py`, metrikler: `src/evaluation/metrics.py`.

```bash
python -m src.features.build --datasets nasa calce --data-root data/raw --out reports/real/features
python -m src.benchmark run --features reports/real/features --out reports/benchmark --save-models
```

Gerçek veriyle CI'da: **Actions → real-data → Run workflow**. Sonuçlar `results` dalındaki `reports/benchmark/` klasörüne yazılır.

## Akış (her senaryo × katlama × görev × model × öznitelik kümesi)

1. **Seçim:** Izgaradaki her yapılandırma kaynak *eğitim* hücreleriyle eğitilir. Kaynak *doğrulama* hücrelerinde makro MAE en düşük olan seçilir.
2. **Dondurma:** `DataAccessGuard.freeze(...)` ile seçim dondurulur ve özeti (`selection_hash`) kaydedilir.
3. **Son model:** Seçilen yapılandırma eğitim + doğrulama hücreleriyle yeniden eğitilir.
4. **Test:** `guard.test(...)` ile hedef hücreler **bir kez** açılır.

Erişim günlüğü her satırda tam olarak `train, validation, freeze, train_final, test` olmalıdır; test bunu denetler.

- **Hedefte fit yok:** İmputer, ölçekleyici ve model yalnız kaynak hücrelerde fit edilir.
- **Hücre ağırlığı:** Öğrenilen modellerde her hücrenin toplam ağırlığı eşittir (`cell_weights`). Böylece uzun ömürlü hücreler (MIT) eğitimi baskılamaz.
- **Eğitimde seyreltme:** Model eğitiminde her hücreden en çok 200 satır, ömür boyunca eşit aralıkla alınır (`thin_per_cell`). MIT hücreleri 2000 döngüye kadar uzadığı için bu, eğitim süresini makul tutar. Doğrulama ve test **tüm satırlarda** yapılır.
- **Split'ler:** Kayıtlı split'ler `splits/v1` dosyalarından gelir. Severson split'leri, veri yüklendiğinde aynı `configs/scenarios.yaml` ve tohumla üretilir. Kaynak `split_source` sütununda yazılır.

## Modeller

| Model | Tür | Görev | Arama uzayı |
|---|---|---|---|
| `train_mean` | referans | SOH, RUL | — |
| `mean_life_minus_age` | referans | RUL | Eğitim hücrelerinin ortalama ömrü − yaş |
| `slope_extrapolation` | referans | RUL | Son 50 (yoksa 20) döngü SOH eğimiyle eşiğe uzaklık; eğim ≥ 0 ise tahmin yok (kapsama düşer) |
| `ridge` | referans | SOH, RUL | alpha ∈ {0,1; 1; 10} |
| `random_forest` | öğrenilen | SOH, RUL | 300 ağaç; max_depth ∈ {∞, 12} × min_samples_leaf ∈ {5, 20} × max_features ∈ {1, 0,5} (8) |
| `xgboost` | öğrenilen | SOH, RUL | 400 ağaç; max_depth ∈ {3, 6} × learning_rate ∈ {0,05; 0,1} × reg_lambda ∈ {1, 10} (8); subsample = colsample = 0,8 |
| `soh_persistence_ref` | yalnız ölçek | SOH | Bir önceki döngünün ölçülen SOH'u. T1 kuralı dışında olduğu için ana karşılaştırmaya girmez. |

Seçilen parametreler, arama bütçesi, tohum ve eğitim süresi `metrics.csv` dosyasında; ızgaralar ve paket sürümleri `run_info.json` dosyasındadır. `--save-models` ile modeller öznitelik sırası ve meta veriyle birlikte `models/*.joblib` olarak kaydedilir. Yeniden yükleme testi aynı tahmini verir.

## Metrikler

- **Ana skor (makro):** Hücre başına MAE, RMSE ve yanlılık hesaplanır, sonra hücreler arasında ortalanır.
- **Mikro skor:** Satır bazlı skor ayrıca verilir. Uzun ömürlü hücreler mikro skoru baskılar.
- **Birimler:** SOH yüzde puan, RUL döngü. Yanlılık = tahmin − gerçek.
- **MAPE:** RUL sıfıra yaklaştıkça patlar; yalnız `|y| ≥ 50` satırlarda ve yardımcı metrik olarak verilir.
- **RUL değerlendirmesi:** Yalnız EOL'ü gözlenen hücrelerde, EOL'e kadarki döngülerde yapılır. Sansürlü hücre sayısı özette yazılır.
- **Geçersiz tahmin:** NaN tahmin geçersizdir ve `coverage` alanına yansır.

## Çıktılar (`reports/benchmark/`)

| Dosya | İçerik |
|---|---|
| `metrics.csv` | Her çalıştırma: senaryo, aile, kaynak → hedef, katlama, görev, model, öznitelik kümesi, hücre sayıları, seçim, metrikler, erişim günlüğü |
| `summary.md`, `summary.csv` | Katlama ortalamaları, model × senaryo tabloları, veri seti içi ve arası karşılaştırma, çalışmayan senaryolar ve gerekçeleri |
| `transfer_matrix__*.csv` | Kaynak × hedef makro MAE |
| `predictions/*.csv.gz` | Hücre ve döngü bazlı tahminler (aynı şema: anahtarlar, `y_true`, `y_pred`) |
| `gap_soh.png`, `gap_rul.png` | Veri seti içi ve arası hata |
| `run_info.json` | Sürümler, ızgaralar, split kaynakları, commit |

## Yorum sınırı

Kimya, biçim, sıcaklık ve rejim veri setiyle birlikte değişir (`docs/eda.md`). Bu nedenle veri setleri arası hata artışı "kimya etkisi" olarak yorumlanmaz; birlikte değişen etkenlerin toplam etkisidir.
