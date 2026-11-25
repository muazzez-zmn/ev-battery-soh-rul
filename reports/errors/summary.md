# Hücre bazlı güven aralıkları (#18)

Hücre bootstrap, B = 2000; makro MAE [%95 GA].

## SOH

| model | feature_set | cross_domain_zero_shot__calce__to__nasa | cross_domain_zero_shot__nasa__to__calce | in_domain__calce | in_domain__nasa |
|---|---|---|---|---|---|
| lstm | common | 24.57 [19.60, 29.93] | 19.83 [17.15, 22.58] | 7.83 [5.72, 10.11] | 11.77 [9.36, 14.56] |
| random_forest | common | 26.82 [21.77, 32.41] | 18.55 [15.02, 21.41] | 7.00 [5.12, 8.98] | 7.70 [5.38, 10.34] |
| random_forest | extended | 26.12 [21.06, 31.70] | 17.01 [13.89, 19.56] | 7.13 [5.14, 9.20] | 7.80 [6.04, 9.64] |
| ridge | common | 25.41 [20.21, 31.06] | 41.05 [35.22, 47.08] | 8.84 [6.52, 11.26] | 13.64 [11.41, 16.07] |
| soh_persistence_ref | history | 1.29 [0.95, 1.77] | 2.38 [0.81, 4.96] | 2.38 [0.80, 4.89] | 1.29 [0.94, 1.75] |
| train_mean | common | 16.08 [12.45, 20.18] | 20.48 [17.91, 23.14] | 15.36 [12.71, 17.67] | 15.19 [12.70, 17.68] |
| transformer | common | 27.31 [22.29, 32.73] | 18.78 [15.52, 22.36] | 9.13 [6.87, 11.53] | 10.92 [8.58, 13.45] |
| xgboost | common | 26.55 [21.72, 31.83] | 17.79 [14.42, 20.73] | 6.99 [5.32, 8.77] | 7.31 [4.96, 9.95] |
| xgboost | extended | 25.46 [20.50, 30.88] | 27.59 [24.03, 30.65] | 7.13 [5.43, 8.85] | 7.85 [5.78, 10.08] |

## RUL

| model | feature_set | cross_domain_zero_shot__calce__to__nasa | cross_domain_zero_shot__nasa__to__calce | in_domain__calce | in_domain__nasa |
|---|---|---|---|---|---|
| lstm | history | 200.51 [160.10, 243.27] | 161.24 [102.24, 216.00] | 125.42 [91.74, 159.73] | 18.07 [11.34, 27.27] |
| mean_life_minus_age | common | 355.07 [326.57, 377.07] | 192.02 [118.55, 261.48] | 213.16 [159.07, 272.99] | 33.23 [23.55, 44.75] |
| random_forest | common | 237.72 [176.35, 300.91] | 172.35 [109.02, 231.91] | 94.77 [63.84, 133.24] | 21.26 [12.89, 31.99] |
| random_forest | history | 133.38 [86.38, 186.87] | 163.40 [103.19, 220.11] | 106.10 [40.12, 194.27] | 14.27 [6.91, 25.01] |
| ridge | history | 174.30 [116.02, 235.70] | 153.75 [99.93, 201.85] | 148.44 [97.76, 212.70] | 16.00 [8.00, 26.36] |
| slope_extrapolation | history | 31.52 [11.05, 56.00] | 265.52 [169.15, 361.75] | 265.52 [168.86, 365.44] | 31.52 [11.94, 53.88] |
| train_mean | common | 177.54 [163.28, 188.54] | 180.87 [113.27, 244.85] | 161.77 [152.01, 171.92] | 22.39 [15.78, 32.72] |
| transformer | history | 168.14 [113.54, 226.97] | 163.58 [103.26, 219.89] | 97.34 [57.84, 141.76] | 18.78 [11.17, 29.21] |
| xgboost | common | 292.83 [225.70, 359.50] | 184.70 [120.23, 243.52] | 112.06 [66.23, 163.92] | 22.67 [12.13, 35.35] |
| xgboost | history | 187.64 [143.02, 234.83] | 167.92 [104.90, 227.55] | 110.29 [44.21, 198.07] | 15.21 [7.15, 26.12] |

## Referansa göre eşleştirilmiş fark (model − referans; negatif = daha iyi)

| scenario | task | model | feature_set | reference | n_cells | diff | lo | hi |
|---|---|---|---|---|---|---|---|---|
| cross_domain_zero_shot__calce__to__nasa | rul | lstm | history | slope_extrapolation/history | 10 | 164.19 | 119.65 | 210.53 |
| cross_domain_zero_shot__calce__to__nasa | rul | mean_life_minus_age | common | slope_extrapolation/history | 10 | 308.08 | 257.48 | 350.87 |
| cross_domain_zero_shot__calce__to__nasa | rul | random_forest | common | slope_extrapolation/history | 10 | 265.39 | 211.32 | 321.66 |
| cross_domain_zero_shot__calce__to__nasa | rul | random_forest | history | slope_extrapolation/history | 10 | 125.89 | 76.77 | 177.26 |
| cross_domain_zero_shot__calce__to__nasa | rul | ridge | history | slope_extrapolation/history | 10 | 135.82 | 47.43 | 226.17 |
| cross_domain_zero_shot__calce__to__nasa | rul | transformer | history | slope_extrapolation/history | 10 | 150.70 | 90.86 | 214.08 |
| cross_domain_zero_shot__calce__to__nasa | rul | xgboost | common | slope_extrapolation/history | 10 | 330.66 | 287.09 | 377.04 |
| cross_domain_zero_shot__calce__to__nasa | rul | xgboost | history | slope_extrapolation/history | 10 | 157.83 | 112.57 | 204.77 |
| cross_domain_zero_shot__calce__to__nasa | soh | lstm | common | ridge/common | 34 | -0.84 | -1.64 | -0.23 |
| cross_domain_zero_shot__calce__to__nasa | soh | random_forest | common | ridge/common | 34 | 1.41 | 0.21 | 2.44 |
| cross_domain_zero_shot__calce__to__nasa | soh | random_forest | extended | ridge/common | 34 | 0.71 | -0.49 | 1.80 |
| cross_domain_zero_shot__calce__to__nasa | soh | transformer | common | ridge/common | 34 | 1.90 | 1.50 | 2.25 |
| cross_domain_zero_shot__calce__to__nasa | soh | xgboost | common | ridge/common | 34 | 1.14 | -0.24 | 2.42 |
| cross_domain_zero_shot__calce__to__nasa | soh | xgboost | extended | ridge/common | 34 | 0.05 | -1.33 | 1.31 |
| cross_domain_zero_shot__nasa__to__calce | rul | lstm | history | slope_extrapolation/history | 12 | -104.28 | -156.12 | -57.27 |
| cross_domain_zero_shot__nasa__to__calce | rul | mean_life_minus_age | common | slope_extrapolation/history | 12 | -73.50 | -116.96 | -32.86 |
| cross_domain_zero_shot__nasa__to__calce | rul | random_forest | common | slope_extrapolation/history | 12 | -93.17 | -141.17 | -49.02 |
| cross_domain_zero_shot__nasa__to__calce | rul | random_forest | history | slope_extrapolation/history | 12 | -102.12 | -152.64 | -55.84 |
| cross_domain_zero_shot__nasa__to__calce | rul | ridge | history | slope_extrapolation/history | 12 | -111.77 | -170.66 | -57.79 |
| cross_domain_zero_shot__nasa__to__calce | rul | transformer | history | slope_extrapolation/history | 12 | -101.94 | -152.79 | -54.57 |
| cross_domain_zero_shot__nasa__to__calce | rul | xgboost | common | slope_extrapolation/history | 12 | -80.82 | -129.75 | -34.93 |
| cross_domain_zero_shot__nasa__to__calce | rul | xgboost | history | slope_extrapolation/history | 12 | -97.60 | -146.92 | -52.27 |
| cross_domain_zero_shot__nasa__to__calce | soh | lstm | common | ridge/common | 13 | -21.22 | -26.89 | -15.60 |
| cross_domain_zero_shot__nasa__to__calce | soh | random_forest | common | ridge/common | 13 | -22.49 | -27.40 | -17.49 |
| cross_domain_zero_shot__nasa__to__calce | soh | random_forest | extended | ridge/common | 13 | -24.03 | -28.81 | -19.13 |
| cross_domain_zero_shot__nasa__to__calce | soh | transformer | common | ridge/common | 13 | -22.27 | -27.74 | -16.75 |
| cross_domain_zero_shot__nasa__to__calce | soh | xgboost | common | ridge/common | 13 | -23.25 | -27.68 | -18.66 |
| cross_domain_zero_shot__nasa__to__calce | soh | xgboost | extended | ridge/common | 13 | -13.46 | -19.47 | -6.90 |
| in_domain__calce | rul | lstm | history | slope_extrapolation/history | 12 | -140.11 | -248.49 | -34.37 |
| in_domain__calce | rul | mean_life_minus_age | common | slope_extrapolation/history | 12 | -52.36 | -193.92 | 93.83 |
| in_domain__calce | rul | random_forest | common | slope_extrapolation/history | 12 | -170.75 | -287.38 | -54.08 |
| in_domain__calce | rul | random_forest | history | slope_extrapolation/history | 12 | -159.42 | -302.18 | -7.66 |
| in_domain__calce | rul | ridge | history | slope_extrapolation/history | 12 | -117.09 | -245.71 | 18.56 |
| in_domain__calce | rul | transformer | history | slope_extrapolation/history | 12 | -168.18 | -286.40 | -48.26 |
| in_domain__calce | rul | xgboost | common | slope_extrapolation/history | 12 | -153.46 | -283.54 | -18.51 |
| in_domain__calce | rul | xgboost | history | slope_extrapolation/history | 12 | -155.24 | -301.70 | -1.50 |
| in_domain__calce | soh | lstm | common | ridge/common | 13 | -1.01 | -1.57 | -0.53 |
| in_domain__calce | soh | random_forest | common | ridge/common | 13 | -1.84 | -2.99 | -0.79 |
| in_domain__calce | soh | random_forest | extended | ridge/common | 13 | -1.70 | -2.70 | -0.69 |
| in_domain__calce | soh | transformer | common | ridge/common | 13 | 0.30 | -1.05 | 1.86 |
| in_domain__calce | soh | xgboost | common | ridge/common | 13 | -1.85 | -3.20 | -0.41 |
| in_domain__calce | soh | xgboost | extended | ridge/common | 13 | -1.71 | -2.90 | -0.47 |
| in_domain__nasa | rul | lstm | history | slope_extrapolation/history | 10 | -11.45 | -33.34 | 6.09 |
| in_domain__nasa | rul | mean_life_minus_age | common | slope_extrapolation/history | 10 | -0.21 | -23.45 | 20.26 |
| in_domain__nasa | rul | random_forest | common | slope_extrapolation/history | 10 | -3.90 | -29.18 | 16.24 |
| in_domain__nasa | rul | random_forest | history | slope_extrapolation/history | 10 | -14.74 | -37.58 | 4.20 |
| in_domain__nasa | rul | ridge | history | slope_extrapolation/history | 10 | -11.42 | -34.86 | 8.48 |
| in_domain__nasa | rul | transformer | history | slope_extrapolation/history | 10 | -8.15 | -32.82 | 11.78 |
| in_domain__nasa | rul | xgboost | common | slope_extrapolation/history | 10 | -1.31 | -29.97 | 23.51 |
| in_domain__nasa | rul | xgboost | history | slope_extrapolation/history | 10 | -13.64 | -37.88 | 6.43 |
| in_domain__nasa | soh | lstm | common | ridge/common | 34 | -1.87 | -3.20 | -0.53 |
| in_domain__nasa | soh | random_forest | common | ridge/common | 34 | -5.94 | -8.21 | -3.73 |
| in_domain__nasa | soh | random_forest | extended | ridge/common | 34 | -5.83 | -7.73 | -3.98 |
| in_domain__nasa | soh | transformer | common | ridge/common | 34 | -2.72 | -4.32 | -1.22 |
| in_domain__nasa | soh | xgboost | common | ridge/common | 34 | -6.33 | -8.73 | -4.04 |
| in_domain__nasa | soh | xgboost | extended | ridge/common | 34 | -5.79 | -7.83 | -3.70 |

