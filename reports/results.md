# Sonuçlar

> Bu dosya `python -m src.results` ile deney çıktılarından otomatik üretilir; elle düzenlenmez.

## 1. Veri

| Veri seti | Hücre | Etiketli döngü | Kimya | Nominal (Ah) | EOL gözlenen | Sansürlü | EOL medyan (döngü) | EOL aralığı | Başlangıçta EOL altı | RUL etiketli hücre |
|---|---|---|---|---|---|---|---|---|---|---|
| CALCE | 13 | 7465 | LCO | 1.1 | 12 | 1 | 538 | 36–666 | 0 | 12 |
| NASA | 34 | 2547 | belirtilmemiş | 2 | 27 | 7 | 2 | 1–184 | 13 | 14 |
| MIT | 124 | 100456 | LFP | 1.1 | 43 | 81 | 481 | 148–713 | 0 | 43 |

EOL, nominal kapasitenin %80'idir. "Başlangıçta EOL altı" hücreler ilk geçerli döngüde bu eşiğin altındadır (ör. NASA'nın 4 °C hücreleri). Bu hücrelerde RUL tanımsızdır; SOH görevinde kullanılırlar.

_Kaynak: `reports/benchmark`, `reports/real/features`, `reports/errors`; commit `1350100`; üretim 2026-11-25 14:46 UTC._

## 2. SOH: makro MAE (yüzde puan)

Hücre başına MAE'nin hücreler arası ortalaması. Veri seti içi: 5 katlama ortalaması ± std. Köşeli parantez: hücre bootstrap %95 güven aralığı. **Kalın**: senaryodaki en düşük (referans hariç).

| Model | içi: CALCE | içi: MIT | içi: NASA | CALCE → MIT | CALCE → NASA | CALCE+NASA → MIT | NASA → CALCE | NASA → MIT | CALCE+MIT → NASA | MIT → CALCE | MIT → NASA | NASA+MIT → CALCE |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ridge / common | 8.84 ± 1.87 [6.52, 11.26] | 2.15 ± 0.10 [1.99, 2.31] | 13.57 ± 1.95 [11.41, 16.07] | 8.85 [7.85, 9.91] | 25.41 [20.21, 31.06] | 20.36 [19.92, 20.78] | 41.05 [35.22, 47.08] | 35.83 [32.88, 38.84] | 26.34 [21.44, 31.55] | 16.94 [13.75, 19.81] | 27.26 [22.46, 32.38] | 17.42 [15.31, 19.67] |
| train_mean / common | 15.24 ± 3.51 [12.71, 17.67] | 3.83 ± 0.21 [3.69, 3.96] | 15.16 ± 2.01 [12.70, 17.68] | 11.92 [11.69, 12.13] | **16.08 [12.45, 20.18]** | 20.08 [19.83, 20.32] | 20.48 [17.91, 23.14] | 23.29 [23.04, 23.52] | **22.22 [17.36, 27.39]** | 15.08 [12.73, 17.52] | **23.31 [18.45, 28.47]** | **14.20 [11.99, 16.44]** |
| random_forest / common | 7.01 ± 0.87 [5.12, 8.98] | 0.89 ± 0.11 [0.79, 1.00] | 7.63 ± 2.26 [5.38, 10.34] | 7.22 [6.90, 7.57] | 26.82 [21.77, 32.41] | 26.23 [24.61, 27.97] | 18.55 [15.02, 21.41] | 30.73 [29.57, 31.99] | 26.82 [22.05, 31.98] | 15.97 [13.21, 18.52] | 27.03 [22.27, 32.13] | 15.88 [12.76, 18.53] |
| random_forest / extended | 7.22 ± 1.60 [5.14, 9.20] | **0.81 ± 0.11 [0.72, 0.92]** | 7.76 ± 1.73 [6.04, 9.64] | 7.42 [7.14, 7.71] | 26.12 [21.06, 31.70] | **16.52 [15.91, 17.10]** | **17.01 [13.89, 19.56]** | **20.08 [19.59, 20.55]** | 26.56 [21.62, 31.89] | 15.33 [12.67, 17.79] | 27.04 [22.21, 32.17] | 16.36 [13.45, 18.93] |
| xgboost / common | **6.96 ± 0.85 [5.32, 8.77]** | 0.91 ± 0.07 [0.80, 1.03] | **7.23 ± 2.73 [4.96, 9.95]** | 8.42 [8.04, 8.81] | 26.55 [21.72, 31.83] | 23.13 [21.63, 24.73] | 17.79 [14.42, 20.73] | 27.95 [26.75, 29.24] | 27.01 [22.22, 32.17] | 16.25 [13.42, 18.81] | 27.08 [22.30, 32.17] | 15.91 [13.10, 18.84] |
| xgboost / extended | 7.19 ± 1.72 [5.43, 8.85] | 0.83 ± 0.12 [0.74, 0.94] | 7.82 ± 1.43 [5.78, 10.08] | 8.23 [7.74, 8.77] | 25.46 [20.50, 30.88] | 22.23 [21.58, 22.86] | 27.59 [24.03, 30.65] | 20.35 [19.48, 21.19] | 24.74 [19.93, 29.99] | **14.61 [12.42, 16.82]** | 23.43 [18.55, 28.52] | 14.55 [11.81, 17.42] |
| lstm / common | — | — | — | 4.22 [4.00, 4.48] | 24.57 [19.60, 29.93] | 22.28 [21.69, 22.87] | 19.83 [17.15, 22.58] | 22.49 [22.21, 22.76] | — | — | — | — |
| transformer / common | — | — | — | **3.85 [3.61, 4.12]** | 27.31 [22.29, 32.73] | 19.87 [19.33, 20.41] | 18.78 [15.52, 22.36] | 22.86 [22.38, 23.33] | — | — | — | — |
| soh_persistence_ref / history (T1 dışı, ölçek) | 2.39 ± 2.06 [0.80, 4.89] (kapsama %100) | 0.04 ± 0.01 [0.04, 0.05] (kapsama %100) | 1.28 ± 0.28 [0.94, 1.75] (kapsama %99) | 0.04 [0.04, 0.05] (kapsama %100) | 1.29 [0.95, 1.77] (kapsama %99) | 0.04 [0.04, 0.05] (kapsama %100) | 2.38 [0.81, 4.96] (kapsama %100) | 0.04 [0.04, 0.05] (kapsama %100) | 1.29 [0.95, 1.77] (kapsama %99) | 2.38 [0.81, 4.96] (kapsama %100) | 1.29 [0.95, 1.77] (kapsama %99) | 2.38 [0.81, 4.96] (kapsama %100) |

_Kaynak: `reports/benchmark`, `reports/real/features`, `reports/errors`; commit `1350100`; üretim 2026-11-25 14:46 UTC._

## 3. RUL: makro MAE (döngü)

Hücre başına MAE'nin hücreler arası ortalaması. Veri seti içi: 5 katlama ortalaması ± std. Köşeli parantez: hücre bootstrap %95 güven aralığı. **Kalın**: senaryodaki en düşük (referans hariç).

| Model | içi: CALCE | içi: MIT | içi: NASA | CALCE → MIT | CALCE → NASA | CALCE+NASA → MIT | NASA → CALCE | NASA → MIT | CALCE+MIT → NASA | MIT → CALCE | MIT → NASA | NASA+MIT → CALCE |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| mean_life_minus_age / common | 207.96 ± 54.56 [159.07, 272.99] | 44.47 ± 14.10 [26.78, 62.39] | 32.37 ± 4.78 [23.55, 44.75] | 86.81 [75.42, 100.69] | 355.07 [326.57, 377.07] | 193.07 [179.73, 204.94] | 192.02 [118.55, 261.48] | 234.79 [221.64, 245.97] | 415.44 [386.93, 437.44] | 198.47 [110.87, 290.47] | 432.28 [403.78, 454.28] | 215.72 [174.58, 259.45] |
| ridge / history | 138.05 ± 58.41 [97.76, 212.70] | 52.68 ± 16.79 [38.35, 62.45] | 15.25 ± 6.45 [8.00, 26.36] | 239.53 [219.70, 257.89] | 174.30 [116.02, 235.70] | 109.20 [99.11, 119.21] | **153.75 [99.93, 201.85]** | **151.43 [141.03, 160.62]** | 213.72 [178.57, 248.91] | 259.49 [196.32, 330.10] | 371.71 [270.90, 471.31] | 193.24 [144.78, 244.23] |
| slope_extrapolation / history | 263.15 ± 37.71 [168.86, 365.44] (kapsama %84) | 1082.05 ± 55.52 [933.71, 1218.53] (kapsama %87) | 35.09 ± 40.21 [11.94, 53.88] (kapsama %91) | 1078.73 [936.55, 1220.48] (kapsama %87) | **31.52 [11.05, 56.00] (kapsama %94)** | 1078.73 [936.55, 1220.48] (kapsama %87) | 265.52 [169.15, 361.75] (kapsama %84) | 1078.73 [936.55, 1220.48] (kapsama %87) | **31.52 [11.05, 56.00] (kapsama %94)** | 265.52 [169.15, 361.75] (kapsama %84) | **31.52 [11.05, 56.00] (kapsama %94)** | 265.52 [169.15, 361.75] (kapsama %84) |
| train_mean / common | 161.56 ± 15.63 [152.01, 171.92] | 124.85 ± 7.82 [118.84, 128.23] | 21.30 ± 6.84 [15.78, 32.72] | 124.99 [119.87, 130.79] | 177.54 [163.28, 188.54] | 157.31 [147.03, 166.76] | 180.87 [113.27, 244.85] | 217.03 [204.22, 228.03] | 207.72 [193.47, 218.72] | 168.17 [150.19, 187.03] | 216.14 [201.89, 227.14] | 159.57 [151.82, 169.12] |
| random_forest / common | **90.45 ± 28.99 [63.84, 133.24]** | 33.27 ± 13.51 [22.80, 40.63] | 19.81 ± 6.24 [12.89, 31.99] | 93.10 [77.87, 112.91] | 237.72 [176.35, 300.91] | 167.13 [158.32, 174.91] | 172.35 [109.02, 231.91] | 207.94 [195.12, 218.67] | 297.52 [251.31, 341.27] | 153.53 [103.36, 208.28] | 333.67 [304.08, 366.36] | 154.06 [115.18, 188.65] |
| random_forest / history | 94.84 ± 62.23 [40.12, 194.27] | 28.18 ± 10.73 [19.35, 33.26] | **12.96 ± 8.45 [6.91, 25.01]** | 101.27 [87.88, 118.66] | 133.38 [86.38, 186.87] | 74.58 [64.99, 85.15] | 163.40 [103.19, 220.11] | 171.17 [159.17, 181.84] | 228.73 [146.28, 313.49] | 119.19 [99.51, 138.25] | 243.96 [157.38, 333.55] | **113.24 [76.95, 146.10]** |
| xgboost / common | 104.44 ± 39.29 [66.23, 163.92] | 34.62 ± 12.82 [24.01, 42.35] | 21.11 ± 9.30 [12.13, 35.35] | 97.05 [87.03, 110.14] | 292.83 [225.70, 359.50] | 155.07 [146.49, 163.68] | 184.70 [120.23, 243.52] | 215.67 [202.16, 226.80] | 292.26 [237.46, 342.64] | 163.13 [126.60, 201.25] | 305.05 [255.21, 353.25] | 173.41 [120.92, 219.93] |
| xgboost / history | 99.26 ± 62.32 [44.21, 198.07] | **28.01 ± 10.02 [19.69, 32.65]** | 13.75 ± 7.51 [7.15, 26.12] | **76.64 [61.15, 97.72]** | 187.64 [143.02, 234.83] | **71.75 [65.24, 80.37]** | 167.92 [104.90, 227.55] | 183.17 [170.84, 193.90] | 262.94 [181.29, 344.97] | **106.47 [84.78, 127.15]** | 280.09 [155.83, 405.97] | 127.44 [84.27, 165.71] |
| lstm / history | — | — | — | 129.13 [118.57, 143.54] | 200.38 [160.02, 243.04] | 77.56 [72.38, 83.88] | 161.24 [102.24, 216.00] | 179.09 [167.22, 189.61] | — | — | — | — |
| transformer / history | — | — | — | 87.44 [76.26, 101.87] | 168.14 [113.54, 226.97] | 72.85 [65.44, 82.25] | 163.58 [103.26, 219.89] | 178.10 [166.32, 188.65] | — | — | — | — |

_Kaynak: `reports/benchmark`, `reports/real/features`, `reports/errors`; commit `1350100`; üretim 2026-11-25 14:46 UTC._

## 4. Genelleme açığı

Aynı modelin veri seti içi ve veri setleri arası makro MAE ortalamaları.

| Görev | Model | Veri seti içi (ort.) | Veri setleri arası (ort.) | Oran (arası / içi) |
|---|---|---|---|---|
| RUL | lstm / history | — | 149.48 | — |
| RUL | mean_life_minus_age / common | 94.93 | 258.19 | 2.72 |
| RUL | random_forest / common | 47.84 | 201.89 | 4.22 |
| RUL | random_forest / history | 45.33 | 149.88 | 3.31 |
| RUL | ridge / history | 68.66 | 207.37 | 3.02 |
| RUL | slope_extrapolation / history | 460.10 | 458.59 | 1.00 |
| RUL | train_mean / common | 102.57 | 178.81 | 1.74 |
| RUL | transformer / history | — | 134.02 | — |
| RUL | xgboost / common | 53.39 | 208.80 | 3.91 |
| RUL | xgboost / history | 47.01 | 162.67 | 3.46 |
| SOH | lstm / common | — | 18.68 | — |
| SOH | random_forest / common | 5.18 | 21.69 | 4.19 |
| SOH | random_forest / extended | 5.26 | 19.16 | 3.64 |
| SOH | ridge / common | 8.18 | 24.38 | 2.98 |
| SOH | train_mean / common | 11.41 | 18.52 | 1.62 |
| SOH | transformer / common | — | 18.54 | — |
| SOH | xgboost / common | 5.03 | 21.12 | 4.20 |
| SOH | xgboost / extended | 5.28 | 20.13 | 3.81 |

_Kaynak: `reports/benchmark`, `reports/real/features`, `reports/errors`; commit `1350100`; üretim 2026-11-25 14:46 UTC._

## 5. Model maliyeti

| model | feature_set | çalıştırma | süre_s_medyan | parametre | en_iyi_epoch_medyan |
|---|---|---|---|---|---|
| lstm | common | 15 | 3.3 | 5921.0 | 10.0 |
| lstm | history | 15 | 1.8 | 7457.0 | 29.0 |
| random_forest | common | 48 | 5.8 | — | — |
| random_forest | extended | 24 | 9.1 | — | — |
| random_forest | history | 24 | 8.3 | — | — |
| transformer | common | 15 | 6.9 | 17857.0 | 14.0 |
| transformer | history | 15 | 2.1 | 18241.0 | 6.0 |
| xgboost | common | 48 | 1.8 | — | — |
| xgboost | extended | 24 | 3.1 | — | — |
| xgboost | history | 24 | 3.0 | — | — |

_Kaynak: `reports/benchmark`, `reports/real/features`, `reports/errors`; commit `1350100`; üretim 2026-11-25 14:46 UTC._

## 6. Çalışmayan senaryolar ve gerekçeleri

| status | adet | örnek |
|---|---|---|
| atlandı: hesaplama bütçesi (--sequence-families) | 76 | cross_domain_mit_source__calce+severson__to__nasa, cross_domain_mit_source__nasa+severson__to__calce, cross_domain_mit_source__severson__to__calce |

_Kaynak: `reports/benchmark`, `reports/real/features`, `reports/errors`; commit `1350100`; üretim 2026-11-25 14:46 UTC._

## Ortam

numpy 2.5.3, pandas 3.0.5, sklearn 1.9.1, xgboost 3.4.1, torch 2.15.0+cpu; Python 3.13.18; tohum 2024.
