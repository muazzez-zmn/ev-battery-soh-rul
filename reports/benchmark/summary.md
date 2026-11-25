# Benchmark özeti (#16)

Makro MAE: önce hücre başına, sonra hücreler arası ortalama. SOH yüzde puan, RUL döngü. Veri seti içi satırlar 5 katlamanın ortalamasıdır; LSTM/Transformer veri setleri arası satırları 3 tohumun ortalamasıdır (± std). `soh_persistence_ref` T1 dışıdır (bir önceki döngünün ölçülen kapasitesini kullanır), yalnız ölçek için verilir.

## Hücreler ve sansür

| dataset_id | cells | eol_observed | censored |
|---|---|---|---|
| calce | 13 | 12 | 1 |
| nasa | 34 | 27 | 7 |

## SOH: makro MAE (yüzde puan)

| model | calce → calce | calce → nasa | nasa → calce | nasa → nasa |
|---|---|---|---|---|
| lstm / common | 7.83 ± 1.74 | 24.57 ± 0.07 | 19.83 ± 0.66 | 11.69 ± 2.47 |
| random_forest / common | 7.01 ± 0.87 | 26.82 | 18.55 | 7.63 ± 2.26 |
| random_forest / extended | 7.22 ± 1.60 | 26.12 | 17.01 | 7.76 ± 1.73 |
| ridge / common | 8.84 ± 1.87 | 25.41 | 41.05 | 13.57 ± 1.95 |
| soh_persistence_ref / history | 2.39 ± 2.06 (kapsama 100%) | 1.29 (kapsama 99%) | 2.38 (kapsama 100%) | 1.28 ± 0.28 (kapsama 99%) |
| train_mean / common | 15.24 ± 3.51 | 16.08 | 20.48 | 15.16 ± 2.01 |
| transformer / common | 9.04 ± 2.21 | 27.31 ± 2.64 | 18.78 ± 0.63 | 10.89 ± 1.85 |
| xgboost / common | 6.96 ± 0.85 | 26.55 | 17.79 | 7.23 ± 2.73 |
| xgboost / extended | 7.19 ± 1.72 | 25.46 | 27.59 | 7.82 ± 1.43 |

### SOH: veri seti içi ve arası (öğrenilen modeller, senaryo ortalaması)

| model | arası | içi | oran (arası/içi) |
|---|---|---|---|
| lstm / common | 22.20 | 9.76 | 2.27 |
| random_forest / common | 22.68 | 7.32 | 3.10 |
| random_forest / extended | 21.57 | 7.49 | 2.88 |
| transformer / common | 23.04 | 9.96 | 2.31 |
| xgboost / common | 22.17 | 7.09 | 3.13 |
| xgboost / extended | 26.52 | 7.51 | 3.53 |

## RUL: makro MAE (döngü)

| model | calce → calce | calce → nasa | nasa → calce | nasa → nasa |
|---|---|---|---|---|
| lstm / history | 123.36 ± 44.95 | 200.51 ± 34.76 | 161.24 ± 4.52 | 17.56 ± 7.70 |
| mean_life_minus_age / common | 207.96 ± 54.56 | 355.07 | 192.02 | 32.37 ± 4.78 |
| random_forest / common | 90.45 ± 28.99 | 237.72 | 172.35 | 19.81 ± 6.24 |
| random_forest / history | 94.84 ± 62.23 | 133.38 | 163.40 | 12.96 ± 8.45 |
| ridge / history | 138.05 ± 58.41 | 174.30 | 153.75 | 15.25 ± 6.45 |
| slope_extrapolation / history | 263.15 ± 37.71 (kapsama 84%) | 31.52 (kapsama 94%) | 265.52 (kapsama 84%) | 35.09 ± 40.21 (kapsama 91%) |
| train_mean / common | 161.56 ± 15.63 | 177.54 | 180.87 | 21.30 ± 6.84 |
| transformer / history | 90.25 ± 32.53 | 168.14 ± 50.26 | 163.58 ± 4.86 | 17.75 ± 6.70 |
| xgboost / common | 104.44 ± 39.29 | 292.83 | 184.70 | 21.11 ± 9.30 |
| xgboost / history | 99.26 ± 62.32 | 187.64 | 167.92 | 13.75 ± 7.51 |

### RUL: veri seti içi ve arası (öğrenilen modeller, senaryo ortalaması)

| model | arası | içi | oran (arası/içi) |
|---|---|---|---|
| lstm / history | 180.88 | 70.46 | 2.57 |
| random_forest / common | 205.03 | 55.13 | 3.72 |
| random_forest / history | 148.39 | 53.90 | 2.75 |
| transformer / history | 165.86 | 54.00 | 3.07 |
| xgboost / common | 238.76 | 62.78 | 3.80 |
| xgboost / history | 177.78 | 56.51 | 3.15 |

