# Benchmark özeti (#16)

Makro MAE: önce hücre başına, sonra hücreler arası ortalama. SOH yüzde puan, RUL döngü. Veri seti içi satırlar 5 katlamanın ortalamasıdır; LSTM/Transformer veri setleri arası satırları 3 tohumun ortalamasıdır (± std). `soh_persistence_ref` T1 dışıdır (bir önceki döngünün ölçülen kapasitesini kullanır), yalnız ölçek için verilir.

## Hücreler ve sansür

| dataset_id | cells | eol_observed | censored |
|---|---|---|---|
| calce | 13 | 12 | 1 |
| nasa | 34 | 27 | 7 |
| severson | 124 | 43 | 81 |

## SOH: makro MAE (yüzde puan)

| model | calce → calce | calce → nasa | calce → severson | calce+nasa → severson | calce+severson → nasa | nasa → calce | nasa → nasa | nasa → severson | nasa+severson → calce | severson → calce | severson → nasa | severson → severson |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| lstm / common |  | 24.57 ± 0.07 | 4.22 ± 0.29 | 22.28 ± 5.65 |  | 19.83 ± 0.66 |  | 22.49 ± 3.23 |  |  |  |  |
| random_forest / common | 7.01 ± 0.87 | 26.82 | 7.22 | 26.23 | 26.82 | 18.55 | 7.63 ± 2.26 | 30.73 | 15.88 | 15.97 | 27.03 | 0.89 ± 0.11 |
| random_forest / extended | 7.22 ± 1.60 | 26.12 | 7.42 | 16.52 | 26.56 | 17.01 | 7.76 ± 1.73 | 20.08 | 16.36 | 15.33 | 27.04 | 0.81 ± 0.11 |
| ridge / common | 8.84 ± 1.87 | 25.41 | 8.85 | 20.36 | 26.34 | 41.05 | 13.57 ± 1.95 | 35.83 | 17.42 | 16.94 | 27.26 | 2.15 ± 0.10 |
| soh_persistence_ref / history | 2.39 ± 2.06 (kapsama 100%) | 1.29 (kapsama 99%) | 0.04 (kapsama 100%) | 0.04 (kapsama 100%) | 1.29 (kapsama 99%) | 2.38 (kapsama 100%) | 1.28 ± 0.28 (kapsama 99%) | 0.04 (kapsama 100%) | 2.38 (kapsama 100%) | 2.38 (kapsama 100%) | 1.29 (kapsama 99%) | 0.04 ± 0.01 (kapsama 100%) |
| train_mean / common | 15.24 ± 3.51 | 16.08 | 11.92 | 20.08 | 22.22 | 20.48 | 15.16 ± 2.01 | 23.29 | 14.20 | 15.08 | 23.31 | 3.83 ± 0.21 |
| transformer / common |  | 27.31 ± 2.64 | 3.85 ± 0.27 | 19.87 ± 3.11 |  | 18.78 ± 0.63 |  | 22.86 ± 0.67 |  |  |  |  |
| xgboost / common | 6.96 ± 0.85 | 26.55 | 8.42 | 23.13 | 27.01 | 17.79 | 7.23 ± 2.73 | 27.95 | 15.91 | 16.25 | 27.08 | 0.91 ± 0.07 |
| xgboost / extended | 7.19 ± 1.72 | 25.46 | 8.23 | 22.23 | 24.74 | 27.59 | 7.82 ± 1.43 | 20.35 | 14.55 | 14.61 | 23.43 | 0.83 ± 0.12 |

### SOH: veri seti içi ve arası (öğrenilen modeller, senaryo ortalaması)

| model | arası | içi | oran (arası/içi) |
|---|---|---|---|
| lstm / common | 18.68 |  |  |
| random_forest / common | 21.69 | 5.18 | 4.19 |
| random_forest / extended | 19.16 | 5.26 | 3.64 |
| transformer / common | 18.54 |  |  |
| xgboost / common | 21.12 | 5.03 | 4.20 |
| xgboost / extended | 20.13 | 5.28 | 3.81 |

## RUL: makro MAE (döngü)

| model | calce → calce | calce → nasa | calce → severson | calce+nasa → severson | calce+severson → nasa | nasa → calce | nasa → nasa | nasa → severson | nasa+severson → calce | severson → calce | severson → nasa | severson → severson |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| lstm / history |  | 200.38 ± 34.99 | 129.13 ± 14.44 | 77.56 ± 19.53 |  | 161.24 ± 4.52 |  | 179.09 ± 3.16 |  |  |  |  |
| mean_life_minus_age / common | 207.96 ± 54.56 | 355.07 | 86.81 | 193.07 | 415.44 | 192.02 | 32.37 ± 4.78 | 234.79 | 215.72 | 198.47 | 432.28 | 44.47 ± 14.10 |
| random_forest / common | 90.45 ± 28.99 | 237.72 | 93.10 | 167.13 | 297.52 | 172.35 | 19.81 ± 6.24 | 207.94 | 154.06 | 153.53 | 333.67 | 33.27 ± 13.51 |
| random_forest / history | 94.84 ± 62.23 | 133.38 | 101.27 | 74.58 | 228.73 | 163.40 | 12.96 ± 8.45 | 171.17 | 113.24 | 119.19 | 243.96 | 28.18 ± 10.73 |
| ridge / history | 138.05 ± 58.41 | 174.30 | 239.53 | 109.20 | 213.72 | 153.75 | 15.25 ± 6.45 | 151.43 | 193.24 | 259.49 | 371.71 | 52.68 ± 16.79 |
| slope_extrapolation / history | 263.15 ± 37.71 (kapsama 84%) | 31.52 (kapsama 94%) | 1078.73 (kapsama 87%) | 1078.73 (kapsama 87%) | 31.52 (kapsama 94%) | 265.52 (kapsama 84%) | 35.09 ± 40.21 (kapsama 91%) | 1078.73 (kapsama 87%) | 265.52 (kapsama 84%) | 265.52 (kapsama 84%) | 31.52 (kapsama 94%) | 1082.05 ± 55.52 (kapsama 87%) |
| train_mean / common | 161.56 ± 15.63 | 177.54 | 124.99 | 157.31 | 207.72 | 180.87 | 21.30 ± 6.84 | 217.03 | 159.57 | 168.17 | 216.14 | 124.85 ± 7.82 |
| transformer / history |  | 168.14 ± 50.26 | 87.44 ± 26.62 | 72.85 ± 15.12 |  | 163.58 ± 4.86 |  | 178.10 ± 12.76 |  |  |  |  |
| xgboost / common | 104.44 ± 39.29 | 292.83 | 97.05 | 155.07 | 292.26 | 184.70 | 21.11 ± 9.30 | 215.67 | 173.41 | 163.13 | 305.05 | 34.62 ± 12.82 |
| xgboost / history | 99.26 ± 62.32 | 187.64 | 76.64 | 71.75 | 262.94 | 167.92 | 13.75 ± 7.51 | 183.17 | 127.44 | 106.47 | 280.09 | 28.01 ± 10.02 |

### RUL: veri seti içi ve arası (öğrenilen modeller, senaryo ortalaması)

| model | arası | içi | oran (arası/içi) |
|---|---|---|---|
| lstm / history | 149.48 |  |  |
| random_forest / common | 201.89 | 47.84 | 4.22 |
| random_forest / history | 149.88 | 45.33 | 3.31 |
| transformer / history | 134.02 |  |  |
| xgboost / common | 208.80 | 53.39 | 3.91 |
| xgboost / history | 162.67 | 47.01 | 3.46 |

## Çalışmayan senaryolar

| scenario | fold | task | model | feature_set | status |
|---|---|---|---|---|---|
| in_domain__nasa | 0 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 0 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 1 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 1 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 2 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 2 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 3 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 3 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 4 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 4 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 0 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 0 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 1 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 1 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 2 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 2 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 3 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 3 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 4 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 4 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 0 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 0 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 1 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 1 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 2 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 2 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 3 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 3 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 4 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 4 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| cross_domain_mit_source__severson__to__nasa | 0 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| cross_domain_mit_source__severson__to__nasa | 0 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| cross_domain_mit_source__severson__to__calce | 0 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| cross_domain_mit_source__severson__to__calce | 0 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| cross_domain_mit_source__nasa+severson__to__calce | 0 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| cross_domain_mit_source__nasa+severson__to__calce | 0 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| cross_domain_mit_source__calce+severson__to__nasa | 0 | soh | lstm | common | atlandı: hesaplama bütçesi (--sequence-families) |
| cross_domain_mit_source__calce+severson__to__nasa | 0 | soh | transformer | common | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 0 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 0 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 1 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 1 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 2 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 2 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 3 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 3 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 4 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__nasa | 4 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 0 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 0 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 1 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 1 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 2 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 2 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 3 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 3 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 4 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__calce | 4 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 0 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 0 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 1 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 1 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 2 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 2 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 3 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 3 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 4 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| in_domain__severson | 4 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| cross_domain_mit_source__severson__to__nasa | 0 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| cross_domain_mit_source__severson__to__nasa | 0 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| cross_domain_mit_source__severson__to__calce | 0 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| cross_domain_mit_source__severson__to__calce | 0 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| cross_domain_mit_source__nasa+severson__to__calce | 0 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| cross_domain_mit_source__nasa+severson__to__calce | 0 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |
| cross_domain_mit_source__calce+severson__to__nasa | 0 | rul | lstm | history | atlandı: hesaplama bütçesi (--sequence-families) |
| cross_domain_mit_source__calce+severson__to__nasa | 0 | rul | transformer | history | atlandı: hesaplama bütçesi (--sequence-families) |

