# Hücre bazlı güven aralıkları (#18)

Hücre bootstrap, B = 2000; makro MAE [%95 GA].

## SOH

| model | feature_set | cross_domain_mit_source__calce+severson__to__nasa | cross_domain_mit_source__nasa+severson__to__calce | cross_domain_mit_source__severson__to__calce | cross_domain_mit_source__severson__to__nasa | cross_domain_zero_shot__calce+nasa__to__severson | cross_domain_zero_shot__calce__to__nasa | cross_domain_zero_shot__calce__to__severson | cross_domain_zero_shot__nasa__to__calce | cross_domain_zero_shot__nasa__to__severson | in_domain__calce | in_domain__nasa | in_domain__severson |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| lstm | common |  |  |  |  | 22.28 [21.69, 22.87] | 24.57 [19.60, 29.93] | 4.22 [4.00, 4.48] | 19.83 [17.15, 22.58] | 22.49 [22.21, 22.76] |  |  |  |
| random_forest | common | 26.82 [22.05, 31.98] | 15.88 [12.76, 18.53] | 15.97 [13.21, 18.52] | 27.03 [22.27, 32.13] | 26.23 [24.61, 27.97] | 26.82 [21.77, 32.41] | 7.22 [6.90, 7.57] | 18.55 [15.02, 21.41] | 30.73 [29.57, 31.99] | 7.00 [5.12, 8.98] | 7.70 [5.38, 10.34] | 0.89 [0.79, 1.00] |
| random_forest | extended | 26.56 [21.62, 31.89] | 16.36 [13.45, 18.93] | 15.33 [12.67, 17.79] | 27.04 [22.21, 32.17] | 16.52 [15.91, 17.10] | 26.12 [21.06, 31.70] | 7.42 [7.14, 7.71] | 17.01 [13.89, 19.56] | 20.08 [19.59, 20.55] | 7.13 [5.14, 9.20] | 7.80 [6.04, 9.64] | 0.81 [0.72, 0.92] |
| ridge | common | 26.34 [21.44, 31.55] | 17.42 [15.31, 19.67] | 16.94 [13.75, 19.81] | 27.26 [22.46, 32.38] | 20.36 [19.92, 20.78] | 25.41 [20.21, 31.06] | 8.85 [7.85, 9.91] | 41.05 [35.22, 47.08] | 35.83 [32.88, 38.84] | 8.84 [6.52, 11.26] | 13.64 [11.41, 16.07] | 2.15 [1.99, 2.31] |
| soh_persistence_ref | history | 1.29 [0.95, 1.77] | 2.38 [0.81, 4.96] | 2.38 [0.81, 4.96] | 1.29 [0.95, 1.77] | 0.04 [0.04, 0.05] | 1.29 [0.95, 1.77] | 0.04 [0.04, 0.05] | 2.38 [0.81, 4.96] | 0.04 [0.04, 0.05] | 2.38 [0.80, 4.89] | 1.29 [0.94, 1.75] | 0.04 [0.04, 0.05] |
| train_mean | common | 22.22 [17.36, 27.39] | 14.20 [11.99, 16.44] | 15.08 [12.73, 17.52] | 23.31 [18.45, 28.47] | 20.08 [19.83, 20.32] | 16.08 [12.45, 20.18] | 11.92 [11.69, 12.13] | 20.48 [17.91, 23.14] | 23.29 [23.04, 23.52] | 15.36 [12.71, 17.67] | 15.19 [12.70, 17.68] | 3.83 [3.69, 3.96] |
| transformer | common |  |  |  |  | 19.87 [19.33, 20.41] | 27.31 [22.29, 32.73] | 3.85 [3.61, 4.12] | 18.78 [15.52, 22.36] | 22.86 [22.38, 23.33] |  |  |  |
| xgboost | common | 27.01 [22.22, 32.17] | 15.91 [13.10, 18.84] | 16.25 [13.42, 18.81] | 27.08 [22.30, 32.17] | 23.13 [21.63, 24.73] | 26.55 [21.72, 31.83] | 8.42 [8.04, 8.81] | 17.79 [14.42, 20.73] | 27.95 [26.75, 29.24] | 6.99 [5.32, 8.77] | 7.31 [4.96, 9.95] | 0.91 [0.80, 1.03] |
| xgboost | extended | 24.74 [19.93, 29.99] | 14.55 [11.81, 17.42] | 14.61 [12.42, 16.82] | 23.43 [18.55, 28.52] | 22.23 [21.58, 22.86] | 25.46 [20.50, 30.88] | 8.23 [7.74, 8.77] | 27.59 [24.03, 30.65] | 20.35 [19.48, 21.19] | 7.13 [5.43, 8.85] | 7.85 [5.78, 10.08] | 0.83 [0.74, 0.94] |

## RUL

| model | feature_set | cross_domain_mit_source__calce+severson__to__nasa | cross_domain_mit_source__nasa+severson__to__calce | cross_domain_mit_source__severson__to__calce | cross_domain_mit_source__severson__to__nasa | cross_domain_zero_shot__calce+nasa__to__severson | cross_domain_zero_shot__calce__to__nasa | cross_domain_zero_shot__calce__to__severson | cross_domain_zero_shot__nasa__to__calce | cross_domain_zero_shot__nasa__to__severson | in_domain__calce | in_domain__nasa | in_domain__severson |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| lstm | history |  |  |  |  | 77.56 [72.38, 83.88] | 200.38 [160.02, 243.04] | 129.13 [118.57, 143.54] | 161.24 [102.24, 216.00] | 179.09 [167.22, 189.61] |  |  |  |
| mean_life_minus_age | common | 415.44 [386.93, 437.44] | 215.72 [174.58, 259.45] | 198.47 [110.87, 290.47] | 432.28 [403.78, 454.28] | 193.07 [179.73, 204.94] | 355.07 [326.57, 377.07] | 86.81 [75.42, 100.69] | 192.02 [118.55, 261.48] | 234.79 [221.64, 245.97] | 213.16 [159.07, 272.99] | 33.23 [23.55, 44.75] | 42.42 [26.78, 62.39] |
| random_forest | common | 297.52 [251.31, 341.27] | 154.06 [115.18, 188.65] | 153.53 [103.36, 208.28] | 333.67 [304.08, 366.36] | 167.13 [158.32, 174.91] | 237.72 [176.35, 300.91] | 93.10 [77.87, 112.91] | 172.35 [109.02, 231.91] | 207.94 [195.12, 218.67] | 94.77 [63.84, 133.24] | 21.26 [12.89, 31.99] | 30.85 [22.80, 40.63] |
| random_forest | history | 228.73 [146.28, 313.49] | 113.24 [76.95, 146.10] | 119.19 [99.51, 138.25] | 243.96 [157.38, 333.55] | 74.58 [64.99, 85.15] | 133.38 [86.38, 186.87] | 101.27 [87.88, 118.66] | 163.40 [103.19, 220.11] | 171.17 [159.17, 181.84] | 106.10 [40.12, 194.27] | 14.27 [6.91, 25.01] | 25.63 [19.35, 33.26] |
| ridge | history | 213.72 [178.57, 248.91] | 193.24 [144.78, 244.23] | 259.49 [196.32, 330.10] | 371.71 [270.90, 471.31] | 109.20 [99.11, 119.21] | 174.30 [116.02, 235.70] | 239.53 [219.70, 257.89] | 153.75 [99.93, 201.85] | 151.43 [141.03, 160.62] | 148.44 [97.76, 212.70] | 16.00 [8.00, 26.36] | 48.91 [38.35, 62.45] |
| slope_extrapolation | history | 31.52 [11.05, 56.00] | 265.52 [169.15, 361.75] | 265.52 [169.15, 361.75] | 31.52 [11.05, 56.00] | 1078.73 [936.55, 1220.48] | 31.52 [11.05, 56.00] | 1078.73 [936.55, 1220.48] | 265.52 [169.15, 361.75] | 1078.73 [936.55, 1220.48] | 265.52 [168.86, 365.44] | 31.52 [11.94, 53.88] | 1078.73 [933.71, 1218.53] |
| train_mean | common | 207.72 [193.47, 218.72] | 159.57 [151.82, 169.12] | 168.17 [150.19, 187.03] | 216.14 [201.89, 227.14] | 157.31 [147.03, 166.76] | 177.54 [163.28, 188.54] | 124.99 [119.87, 130.79] | 180.87 [113.27, 244.85] | 217.03 [204.22, 228.03] | 161.77 [152.01, 171.92] | 22.39 [15.78, 32.72] | 123.00 [118.84, 128.23] |
| transformer | history |  |  |  |  | 72.85 [65.44, 82.25] | 168.14 [113.54, 226.97] | 87.44 [76.26, 101.87] | 163.58 [103.26, 219.89] | 178.10 [166.32, 188.65] |  |  |  |
| xgboost | common | 292.26 [237.46, 342.64] | 173.41 [120.92, 219.93] | 163.13 [126.60, 201.25] | 305.05 [255.21, 353.25] | 155.07 [146.49, 163.68] | 292.83 [225.70, 359.50] | 97.05 [87.03, 110.14] | 184.70 [120.23, 243.52] | 215.67 [202.16, 226.80] | 112.06 [66.23, 163.92] | 22.67 [12.13, 35.35] | 32.24 [24.01, 42.35] |
| xgboost | history | 262.94 [181.29, 344.97] | 127.44 [84.27, 165.71] | 106.47 [84.78, 127.15] | 280.09 [155.83, 405.97] | 71.75 [65.24, 80.37] | 187.64 [143.02, 234.83] | 76.64 [61.15, 97.72] | 167.92 [104.90, 227.55] | 183.17 [170.84, 193.90] | 110.29 [44.21, 198.07] | 15.21 [7.15, 26.12] | 25.69 [19.69, 32.65] |

## Referansa göre eşleştirilmiş fark (model − referans; negatif = daha iyi)

| scenario | task | model | feature_set | reference | n_cells | diff | lo | hi |
|---|---|---|---|---|---|---|---|---|
| cross_domain_mit_source__calce+severson__to__nasa | rul | mean_life_minus_age | common | slope_extrapolation/history | 10 | 368.44 | 317.84 | 411.23 |
| cross_domain_mit_source__calce+severson__to__nasa | rul | random_forest | common | slope_extrapolation/history | 10 | 243.07 | 178.03 | 308.77 |
| cross_domain_mit_source__calce+severson__to__nasa | rul | random_forest | history | slope_extrapolation/history | 10 | 101.08 | 62.37 | 155.72 |
| cross_domain_mit_source__calce+severson__to__nasa | rul | ridge | history | slope_extrapolation/history | 10 | 156.23 | 128.25 | 187.45 |
| cross_domain_mit_source__calce+severson__to__nasa | rul | xgboost | common | slope_extrapolation/history | 10 | 310.57 | 267.24 | 355.03 |
| cross_domain_mit_source__calce+severson__to__nasa | rul | xgboost | history | slope_extrapolation/history | 10 | 137.75 | 97.24 | 194.16 |
| cross_domain_mit_source__calce+severson__to__nasa | soh | random_forest | common | ridge/common | 34 | 0.48 | -0.15 | 1.02 |
| cross_domain_mit_source__calce+severson__to__nasa | soh | random_forest | extended | ridge/common | 34 | 0.22 | -0.33 | 0.71 |
| cross_domain_mit_source__calce+severson__to__nasa | soh | xgboost | common | ridge/common | 34 | 0.68 | 0.05 | 1.23 |
| cross_domain_mit_source__calce+severson__to__nasa | soh | xgboost | extended | ridge/common | 34 | -1.60 | -2.31 | -0.91 |
| cross_domain_mit_source__nasa+severson__to__calce | rul | mean_life_minus_age | common | slope_extrapolation/history | 12 | -49.80 | -178.82 | 84.51 |
| cross_domain_mit_source__nasa+severson__to__calce | rul | random_forest | common | slope_extrapolation/history | 12 | -111.46 | -178.39 | -41.72 |
| cross_domain_mit_source__nasa+severson__to__calce | rul | random_forest | history | slope_extrapolation/history | 12 | -152.28 | -223.88 | -84.73 |
| cross_domain_mit_source__nasa+severson__to__calce | rul | ridge | history | slope_extrapolation/history | 12 | -72.28 | -170.82 | 25.74 |
| cross_domain_mit_source__nasa+severson__to__calce | rul | xgboost | common | slope_extrapolation/history | 12 | -92.12 | -150.79 | -34.16 |
| cross_domain_mit_source__nasa+severson__to__calce | rul | xgboost | history | slope_extrapolation/history | 12 | -138.08 | -203.74 | -77.66 |
| cross_domain_mit_source__nasa+severson__to__calce | soh | random_forest | common | ridge/common | 13 | -1.54 | -3.54 | 0.54 |
| cross_domain_mit_source__nasa+severson__to__calce | soh | random_forest | extended | ridge/common | 13 | -1.06 | -2.46 | 0.61 |
| cross_domain_mit_source__nasa+severson__to__calce | soh | xgboost | common | ridge/common | 13 | -1.51 | -3.03 | 0.05 |
| cross_domain_mit_source__nasa+severson__to__calce | soh | xgboost | extended | ridge/common | 13 | -2.87 | -5.62 | 0.12 |
| cross_domain_mit_source__severson__to__calce | rul | mean_life_minus_age | common | slope_extrapolation/history | 12 | -67.05 | -241.74 | 117.33 |
| cross_domain_mit_source__severson__to__calce | rul | random_forest | common | slope_extrapolation/history | 12 | -111.99 | -246.81 | 26.72 |
| cross_domain_mit_source__severson__to__calce | rul | random_forest | history | slope_extrapolation/history | 12 | -146.33 | -228.23 | -66.48 |
| cross_domain_mit_source__severson__to__calce | rul | ridge | history | slope_extrapolation/history | 12 | -6.03 | -101.58 | 117.51 |
| cross_domain_mit_source__severson__to__calce | rul | xgboost | common | slope_extrapolation/history | 12 | -102.40 | -224.41 | 22.70 |
| cross_domain_mit_source__severson__to__calce | rul | xgboost | history | slope_extrapolation/history | 12 | -159.06 | -243.42 | -78.02 |
| cross_domain_mit_source__severson__to__calce | soh | random_forest | common | ridge/common | 13 | -0.97 | -1.51 | -0.31 |
| cross_domain_mit_source__severson__to__calce | soh | random_forest | extended | ridge/common | 13 | -1.61 | -2.17 | -0.89 |
| cross_domain_mit_source__severson__to__calce | soh | xgboost | common | ridge/common | 13 | -0.69 | -1.21 | 0.02 |
| cross_domain_mit_source__severson__to__calce | soh | xgboost | extended | ridge/common | 13 | -2.33 | -3.86 | -0.51 |
| cross_domain_mit_source__severson__to__nasa | rul | mean_life_minus_age | common | slope_extrapolation/history | 10 | 385.29 | 334.69 | 428.08 |
| cross_domain_mit_source__severson__to__nasa | rul | random_forest | common | slope_extrapolation/history | 10 | 300.11 | 247.24 | 349.45 |
| cross_domain_mit_source__severson__to__nasa | rul | random_forest | history | slope_extrapolation/history | 10 | 112.40 | 58.43 | 182.16 |
| cross_domain_mit_source__severson__to__nasa | rul | ridge | history | slope_extrapolation/history | 10 | 236.92 | 158.50 | 322.63 |
| cross_domain_mit_source__severson__to__nasa | rul | xgboost | common | slope_extrapolation/history | 10 | 301.48 | 235.22 | 361.07 |
| cross_domain_mit_source__severson__to__nasa | rul | xgboost | history | slope_extrapolation/history | 10 | 105.99 | 38.81 | 204.67 |
| cross_domain_mit_source__severson__to__nasa | soh | random_forest | common | ridge/common | 34 | -0.23 | -0.35 | -0.11 |
| cross_domain_mit_source__severson__to__nasa | soh | random_forest | extended | ridge/common | 34 | -0.22 | -0.37 | -0.08 |
| cross_domain_mit_source__severson__to__nasa | soh | xgboost | common | ridge/common | 34 | -0.19 | -0.30 | -0.07 |
| cross_domain_mit_source__severson__to__nasa | soh | xgboost | extended | ridge/common | 34 | -3.83 | -4.09 | -3.60 |
| cross_domain_zero_shot__calce+nasa__to__severson | rul | lstm | history | slope_extrapolation/history | 43 | -1001.17 | -1144.00 | -859.17 |
| cross_domain_zero_shot__calce+nasa__to__severson | rul | mean_life_minus_age | common | slope_extrapolation/history | 43 | -885.66 | -1022.04 | -749.63 |
| cross_domain_zero_shot__calce+nasa__to__severson | rul | random_forest | common | slope_extrapolation/history | 43 | -911.60 | -1053.36 | -772.25 |
| cross_domain_zero_shot__calce+nasa__to__severson | rul | random_forest | history | slope_extrapolation/history | 43 | -1004.15 | -1152.44 | -855.26 |
| cross_domain_zero_shot__calce+nasa__to__severson | rul | ridge | history | slope_extrapolation/history | 43 | -969.52 | -1111.14 | -826.81 |
| cross_domain_zero_shot__calce+nasa__to__severson | rul | transformer | history | slope_extrapolation/history | 43 | -1005.88 | -1150.35 | -862.30 |
| cross_domain_zero_shot__calce+nasa__to__severson | rul | xgboost | common | slope_extrapolation/history | 43 | -923.66 | -1064.00 | -784.87 |
| cross_domain_zero_shot__calce+nasa__to__severson | rul | xgboost | history | slope_extrapolation/history | 43 | -1006.97 | -1150.31 | -862.42 |
| cross_domain_zero_shot__calce+nasa__to__severson | soh | lstm | common | ridge/common | 124 | 1.92 | 1.00 | 2.86 |
| cross_domain_zero_shot__calce+nasa__to__severson | soh | random_forest | common | ridge/common | 124 | 5.87 | 4.50 | 7.36 |
| cross_domain_zero_shot__calce+nasa__to__severson | soh | random_forest | extended | ridge/common | 124 | -3.84 | -4.30 | -3.35 |
| cross_domain_zero_shot__calce+nasa__to__severson | soh | transformer | common | ridge/common | 124 | -0.49 | -1.36 | 0.39 |
| cross_domain_zero_shot__calce+nasa__to__severson | soh | xgboost | common | ridge/common | 124 | 2.77 | 1.52 | 4.14 |
| cross_domain_zero_shot__calce+nasa__to__severson | soh | xgboost | extended | ridge/common | 124 | 1.87 | 1.50 | 2.23 |
| cross_domain_zero_shot__calce__to__nasa | rul | lstm | history | slope_extrapolation/history | 10 | 164.03 | 119.59 | 210.29 |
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
| cross_domain_zero_shot__calce__to__severson | rul | lstm | history | slope_extrapolation/history | 43 | -949.59 | -1096.66 | -798.61 |
| cross_domain_zero_shot__calce__to__severson | rul | mean_life_minus_age | common | slope_extrapolation/history | 43 | -991.92 | -1135.17 | -846.13 |
| cross_domain_zero_shot__calce__to__severson | rul | random_forest | common | slope_extrapolation/history | 43 | -985.63 | -1134.94 | -833.55 |
| cross_domain_zero_shot__calce__to__severson | rul | random_forest | history | slope_extrapolation/history | 43 | -977.46 | -1124.10 | -827.74 |
| cross_domain_zero_shot__calce__to__severson | rul | ridge | history | slope_extrapolation/history | 43 | -839.19 | -984.59 | -695.48 |
| cross_domain_zero_shot__calce__to__severson | rul | transformer | history | slope_extrapolation/history | 43 | -991.28 | -1137.87 | -841.64 |
| cross_domain_zero_shot__calce__to__severson | rul | xgboost | common | slope_extrapolation/history | 43 | -981.68 | -1125.97 | -833.85 |
| cross_domain_zero_shot__calce__to__severson | rul | xgboost | history | slope_extrapolation/history | 43 | -1002.08 | -1153.49 | -846.07 |
| cross_domain_zero_shot__calce__to__severson | soh | lstm | common | ridge/common | 124 | -4.63 | -5.67 | -3.65 |
| cross_domain_zero_shot__calce__to__severson | soh | random_forest | common | ridge/common | 124 | -1.63 | -2.72 | -0.53 |
| cross_domain_zero_shot__calce__to__severson | soh | random_forest | extended | ridge/common | 124 | -1.43 | -2.58 | -0.28 |
| cross_domain_zero_shot__calce__to__severson | soh | transformer | common | ridge/common | 124 | -5.00 | -5.89 | -4.15 |
| cross_domain_zero_shot__calce__to__severson | soh | xgboost | common | ridge/common | 124 | -0.43 | -1.62 | 0.77 |
| cross_domain_zero_shot__calce__to__severson | soh | xgboost | extended | ridge/common | 124 | -0.62 | -1.85 | 0.62 |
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
| cross_domain_zero_shot__nasa__to__calce | soh | transformer | common | ridge/common | 13 | -22.27 | -27.75 | -16.76 |
| cross_domain_zero_shot__nasa__to__calce | soh | xgboost | common | ridge/common | 13 | -23.25 | -27.68 | -18.66 |
| cross_domain_zero_shot__nasa__to__calce | soh | xgboost | extended | ridge/common | 13 | -13.46 | -19.47 | -6.90 |
| cross_domain_zero_shot__nasa__to__severson | rul | lstm | history | slope_extrapolation/history | 43 | -899.63 | -1036.97 | -762.72 |
| cross_domain_zero_shot__nasa__to__severson | rul | mean_life_minus_age | common | slope_extrapolation/history | 43 | -843.94 | -980.69 | -708.46 |
| cross_domain_zero_shot__nasa__to__severson | rul | random_forest | common | slope_extrapolation/history | 43 | -870.78 | -1009.19 | -733.90 |
| cross_domain_zero_shot__nasa__to__severson | rul | random_forest | history | slope_extrapolation/history | 43 | -907.56 | -1045.26 | -770.44 |
| cross_domain_zero_shot__nasa__to__severson | rul | ridge | history | slope_extrapolation/history | 43 | -927.30 | -1065.80 | -789.70 |
| cross_domain_zero_shot__nasa__to__severson | rul | transformer | history | slope_extrapolation/history | 43 | -900.63 | -1038.45 | -763.12 |
| cross_domain_zero_shot__nasa__to__severson | rul | xgboost | common | slope_extrapolation/history | 43 | -863.06 | -1002.59 | -726.02 |
| cross_domain_zero_shot__nasa__to__severson | rul | xgboost | history | slope_extrapolation/history | 43 | -895.56 | -1033.35 | -759.37 |
| cross_domain_zero_shot__nasa__to__severson | soh | lstm | common | ridge/common | 124 | -13.34 | -16.17 | -10.58 |
| cross_domain_zero_shot__nasa__to__severson | soh | random_forest | common | ridge/common | 124 | -5.10 | -8.85 | -1.28 |
| cross_domain_zero_shot__nasa__to__severson | soh | random_forest | extended | ridge/common | 124 | -15.75 | -19.01 | -12.49 |
| cross_domain_zero_shot__nasa__to__severson | soh | transformer | common | ridge/common | 124 | -12.96 | -15.57 | -10.47 |
| cross_domain_zero_shot__nasa__to__severson | soh | xgboost | common | ridge/common | 124 | -7.88 | -11.76 | -3.91 |
| cross_domain_zero_shot__nasa__to__severson | soh | xgboost | extended | ridge/common | 124 | -15.47 | -19.02 | -11.93 |
| in_domain__calce | rul | mean_life_minus_age | common | slope_extrapolation/history | 12 | -52.36 | -193.92 | 93.83 |
| in_domain__calce | rul | random_forest | common | slope_extrapolation/history | 12 | -170.75 | -287.38 | -54.08 |
| in_domain__calce | rul | random_forest | history | slope_extrapolation/history | 12 | -159.42 | -302.18 | -7.66 |
| in_domain__calce | rul | ridge | history | slope_extrapolation/history | 12 | -117.09 | -245.71 | 18.56 |
| in_domain__calce | rul | xgboost | common | slope_extrapolation/history | 12 | -153.46 | -283.54 | -18.51 |
| in_domain__calce | rul | xgboost | history | slope_extrapolation/history | 12 | -155.24 | -301.70 | -1.50 |
| in_domain__calce | soh | random_forest | common | ridge/common | 13 | -1.84 | -2.99 | -0.79 |
| in_domain__calce | soh | random_forest | extended | ridge/common | 13 | -1.70 | -2.70 | -0.69 |
| in_domain__calce | soh | xgboost | common | ridge/common | 13 | -1.85 | -3.20 | -0.41 |
| in_domain__calce | soh | xgboost | extended | ridge/common | 13 | -1.71 | -2.90 | -0.47 |
| in_domain__nasa | rul | mean_life_minus_age | common | slope_extrapolation/history | 10 | -0.21 | -23.45 | 20.26 |
| in_domain__nasa | rul | random_forest | common | slope_extrapolation/history | 10 | -3.90 | -29.18 | 16.24 |
| in_domain__nasa | rul | random_forest | history | slope_extrapolation/history | 10 | -14.74 | -37.58 | 4.20 |
| in_domain__nasa | rul | ridge | history | slope_extrapolation/history | 10 | -11.42 | -34.86 | 8.48 |
| in_domain__nasa | rul | xgboost | common | slope_extrapolation/history | 10 | -1.31 | -29.97 | 23.51 |
| in_domain__nasa | rul | xgboost | history | slope_extrapolation/history | 10 | -13.64 | -37.88 | 6.43 |
| in_domain__nasa | soh | random_forest | common | ridge/common | 34 | -5.94 | -8.21 | -3.73 |
| in_domain__nasa | soh | random_forest | extended | ridge/common | 34 | -5.83 | -7.73 | -3.98 |
| in_domain__nasa | soh | xgboost | common | ridge/common | 34 | -6.33 | -8.73 | -4.04 |
| in_domain__nasa | soh | xgboost | extended | ridge/common | 34 | -5.79 | -7.83 | -3.70 |
| in_domain__severson | rul | mean_life_minus_age | common | slope_extrapolation/history | 43 | -1036.31 | -1185.83 | -879.66 |
| in_domain__severson | rul | random_forest | common | slope_extrapolation/history | 43 | -1047.87 | -1191.53 | -899.15 |
| in_domain__severson | rul | random_forest | history | slope_extrapolation/history | 43 | -1053.10 | -1194.44 | -904.92 |
| in_domain__severson | rul | ridge | history | slope_extrapolation/history | 43 | -1029.82 | -1175.69 | -876.01 |
| in_domain__severson | rul | xgboost | common | slope_extrapolation/history | 43 | -1046.48 | -1190.98 | -896.68 |
| in_domain__severson | rul | xgboost | history | slope_extrapolation/history | 43 | -1053.04 | -1195.11 | -904.64 |
| in_domain__severson | soh | random_forest | common | ridge/common | 124 | -1.25 | -1.39 | -1.12 |
| in_domain__severson | soh | random_forest | extended | ridge/common | 124 | -1.34 | -1.49 | -1.19 |
| in_domain__severson | soh | xgboost | common | ridge/common | 124 | -1.24 | -1.37 | -1.11 |
| in_domain__severson | soh | xgboost | extended | ridge/common | 124 | -1.31 | -1.46 | -1.17 |

