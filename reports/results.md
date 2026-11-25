# Sonuçlar

> Bu dosya `python -m src.results` ile deney çıktılarından otomatik üretilir; elle düzenlenmez.

## 1. Veri

| Veri seti | Hücre | Etiketli döngü | Kimya | Nominal (Ah) | EOL gözlenen | Sansürlü | EOL medyan (döngü) | EOL aralığı |
|---|---|---|---|---|---|---|---|---|
| CALCE | 13 | 7465 | LCO | 1.1 | 12 | 1 | 538 | 36–666 |
| NASA | 34 | 2547 | belirtilmemiş | 2 | 27 | 7 | 2 | 1–184 |

_Kaynak: `reports/benchmark`, `reports/real/features`, `reports/errors`; commit `94f0a35`; üretim 2026-11-25 11:16 UTC._

## 2. SOH: makro MAE (yüzde puan)

Hücre başına MAE'nin hücreler arası ortalaması. Veri seti içi: 5 katlama ortalaması ± std. Köşeli parantez: hücre bootstrap %95 güven aralığı. **Kalın**: senaryodaki en düşük (referans hariç).

| Model | içi: CALCE | içi: NASA | CALCE → NASA | NASA → CALCE |
|---|---|---|---|---|
| ridge / common | 8.84 ± 1.87 [6.52, 11.26] | 13.57 ± 1.95 [11.41, 16.07] | 25.41 [20.21, 31.06] | 41.05 [35.22, 47.08] |
| train_mean / common | 15.24 ± 3.51 [12.71, 17.67] | 15.16 ± 2.01 [12.70, 17.68] | **16.08 [12.45, 20.18]** | 20.48 [17.91, 23.14] |
| random_forest / common | 7.01 ± 0.87 [5.12, 8.98] | 7.63 ± 2.26 [5.38, 10.34] | 26.82 [21.77, 32.41] | 18.55 [15.02, 21.41] |
| random_forest / extended | 7.22 ± 1.60 [5.14, 9.20] | 7.76 ± 1.73 [6.04, 9.64] | 26.12 [21.06, 31.70] | **17.01 [13.89, 19.56]** |
| xgboost / common | **6.96 ± 0.85 [5.32, 8.77]** | **7.23 ± 2.73 [4.96, 9.95]** | 26.55 [21.72, 31.83] | 17.79 [14.42, 20.73] |
| xgboost / extended | 7.19 ± 1.72 [5.43, 8.85] | 7.82 ± 1.43 [5.78, 10.08] | 25.46 [20.50, 30.88] | 27.59 [24.03, 30.65] |
| lstm / common | 7.83 ± 1.74 [5.72, 10.11] | 11.69 ± 2.47 [9.36, 14.56] | 24.57 [19.60, 29.93] | 19.83 [17.15, 22.58] |
| transformer / common | 9.04 ± 2.21 [6.87, 11.53] | 10.89 ± 1.85 [8.58, 13.45] | 27.31 [22.29, 32.73] | 18.78 [15.52, 22.36] |
| soh_persistence_ref / history (T1 dışı, ölçek) | 2.39 ± 2.06 [0.80, 4.89] (kapsama %100) | 1.28 ± 0.28 [0.94, 1.75] (kapsama %99) | 1.29 [0.95, 1.77] (kapsama %99) | 2.38 [0.81, 4.96] (kapsama %100) |

_Kaynak: `reports/benchmark`, `reports/real/features`, `reports/errors`; commit `94f0a35`; üretim 2026-11-25 11:16 UTC._

## 3. RUL: makro MAE (döngü)

Hücre başına MAE'nin hücreler arası ortalaması. Veri seti içi: 5 katlama ortalaması ± std. Köşeli parantez: hücre bootstrap %95 güven aralığı. **Kalın**: senaryodaki en düşük (referans hariç).

| Model | içi: CALCE | içi: NASA | CALCE → NASA | NASA → CALCE |
|---|---|---|---|---|
| mean_life_minus_age / common | 207.96 ± 54.56 [159.07, 272.99] | 32.37 ± 4.78 [23.55, 44.75] | 355.07 [326.57, 377.07] | 192.02 [118.55, 261.48] |
| ridge / history | 138.05 ± 58.41 [97.76, 212.70] | 15.25 ± 6.45 [8.00, 26.36] | 174.30 [116.02, 235.70] | **153.75 [99.93, 201.85]** |
| slope_extrapolation / history | 263.15 ± 37.71 [168.86, 365.44] (kapsama %84) | 35.09 ± 40.21 [11.94, 53.88] (kapsama %91) | **31.52 [11.05, 56.00] (kapsama %94)** | 265.52 [169.15, 361.75] (kapsama %84) |
| train_mean / common | 161.56 ± 15.63 [152.01, 171.92] | 21.30 ± 6.84 [15.78, 32.72] | 177.54 [163.28, 188.54] | 180.87 [113.27, 244.85] |
| random_forest / common | 90.45 ± 28.99 [63.84, 133.24] | 19.81 ± 6.24 [12.89, 31.99] | 237.72 [176.35, 300.91] | 172.35 [109.02, 231.91] |
| random_forest / history | 94.84 ± 62.23 [40.12, 194.27] | **12.96 ± 8.45 [6.91, 25.01]** | 133.38 [86.38, 186.87] | 163.40 [103.19, 220.11] |
| xgboost / common | 104.44 ± 39.29 [66.23, 163.92] | 21.11 ± 9.30 [12.13, 35.35] | 292.83 [225.70, 359.50] | 184.70 [120.23, 243.52] |
| xgboost / history | 99.26 ± 62.32 [44.21, 198.07] | 13.75 ± 7.51 [7.15, 26.12] | 187.64 [143.02, 234.83] | 167.92 [104.90, 227.55] |
| lstm / history | 123.36 ± 44.95 [91.74, 159.73] | 17.56 ± 7.70 [11.34, 27.27] | 200.51 [160.10, 243.27] | 161.24 [102.24, 216.00] |
| transformer / history | **90.25 ± 32.53 [57.84, 141.76]** | 17.75 ± 6.70 [11.17, 29.21] | 168.14 [113.54, 226.97] | 163.58 [103.26, 219.89] |

_Kaynak: `reports/benchmark`, `reports/real/features`, `reports/errors`; commit `94f0a35`; üretim 2026-11-25 11:16 UTC._

## 4. Genelleme açığı

Aynı modelin veri seti içi ve veri setleri arası makro MAE ortalamaları.

| Görev | Model | Veri seti içi (ort.) | Veri setleri arası (ort.) | Oran (arası / içi) |
|---|---|---|---|---|
| RUL | lstm / history | 70.46 | 180.88 | 2.57 |
| RUL | mean_life_minus_age / common | 120.16 | 273.55 | 2.28 |
| RUL | random_forest / common | 55.13 | 205.03 | 3.72 |
| RUL | random_forest / history | 53.90 | 148.39 | 2.75 |
| RUL | ridge / history | 76.65 | 164.03 | 2.14 |
| RUL | slope_extrapolation / history | 149.12 | 148.52 | 1.00 |
| RUL | train_mean / common | 91.43 | 179.20 | 1.96 |
| RUL | transformer / history | 54.00 | 165.86 | 3.07 |
| RUL | xgboost / common | 62.78 | 238.76 | 3.80 |
| RUL | xgboost / history | 56.51 | 177.78 | 3.15 |
| SOH | lstm / common | 9.76 | 22.20 | 2.27 |
| SOH | random_forest / common | 7.32 | 22.68 | 3.10 |
| SOH | random_forest / extended | 7.49 | 21.57 | 2.88 |
| SOH | ridge / common | 11.20 | 33.23 | 2.97 |
| SOH | train_mean / common | 15.20 | 18.28 | 1.20 |
| SOH | transformer / common | 9.96 | 23.04 | 2.31 |
| SOH | xgboost / common | 7.09 | 22.17 | 3.13 |
| SOH | xgboost / extended | 7.51 | 26.52 | 3.53 |

_Kaynak: `reports/benchmark`, `reports/real/features`, `reports/errors`; commit `94f0a35`; üretim 2026-11-25 11:16 UTC._

## 5. Model maliyeti

| model | feature_set | çalıştırma | süre_s_medyan | parametre | en_iyi_epoch_medyan |
|---|---|---|---|---|---|
| lstm | common | 16 | 4.3 | 5921.0 | 11.0 |
| lstm | history | 16 | 2.3 | 7457.0 | 29.5 |
| random_forest | common | 24 | 5.8 | — | — |
| random_forest | extended | 12 | 7.2 | — | — |
| random_forest | history | 12 | 5.6 | — | — |
| transformer | common | 16 | 10.0 | 18497.0 | 11.0 |
| transformer | history | 16 | 3.1 | 18561.0 | 11.5 |
| xgboost | common | 24 | 1.8 | — | — |
| xgboost | extended | 12 | 3.1 | — | — |
| xgboost | history | 12 | 3.0 | — | — |

_Kaynak: `reports/benchmark`, `reports/real/features`, `reports/errors`; commit `94f0a35`; üretim 2026-11-25 11:16 UTC._

## Ortam

numpy 2.5.3, pandas 3.0.5, sklearn 1.9.1, xgboost 3.4.1, torch 2.15.0+cpu; Python 3.13.18; tohum 2024.
