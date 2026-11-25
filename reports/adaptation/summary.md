# Az hedef verisiyle uyarlama (#17)

Makro MAE (SOH pp, RUL döngü); 5 rastgele uyarlama hücresi seçiminin ortalaması. Transfer kazancı = zero_shot − kaynak+hedef (negatif = negatif transfer). Hiperparametreler kaynakta sabit; hedef etiketleri seçimde kullanılmadı.

| task | scenario | model | feature_set | budget_cells | tekrar | mae_zero_shot | mae_source_plus_target | mae_target_only | transfer_gain | negative_transfer_frac | labelled_cycles |
|---|---|---|---|---|---|---|---|---|---|---|---|
| rul | calce→nasa | random_forest | history | 1 | 5 | 133.27 | 74.37 | 30.28 | 58.90 | 0.00 | 47.20 |
| rul | calce→nasa | random_forest | history | 2 | 5 | 139.11 | 65.49 | 18.57 | 73.62 | 0.00 | 52.80 |
| rul | calce→nasa | random_forest | history | 4 | 5 | 142.03 | 48.29 | 21.03 | 93.74 | 0.00 | 157.00 |
| rul | calce→nasa | ridge | history | 1 | 5 | 175.84 | 179.24 | 40.18 | -3.40 | 0.60 | 47.20 |
| rul | calce→nasa | ridge | history | 2 | 5 | 168.20 | 84.74 | 19.38 | 83.46 | 0.00 | 52.80 |
| rul | calce→nasa | ridge | history | 4 | 5 | 179.85 | 103.31 | 33.46 | 76.54 | 0.00 | 157.00 |
| rul | nasa→calce | random_forest | history | 1 | 5 | 170.44 | 148.57 | 198.54 | 21.87 | 0.20 | 342.60 |
| rul | nasa→calce | random_forest | history | 2 | 5 | 162.75 | 125.38 | 188.87 | 37.37 | 0.00 | 911.60 |
| rul | nasa→calce | random_forest | history | 4 | 5 | 173.07 | 93.53 | 142.07 | 79.55 | 0.00 | 1491.20 |
| rul | nasa→calce | ridge | history | 1 | 5 | 154.84 | 165.78 | 264.38 | -10.94 | 0.80 | 342.60 |
| rul | nasa→calce | ridge | history | 2 | 5 | 149.24 | 167.32 | 237.51 | -18.08 | 0.80 | 911.60 |
| rul | nasa→calce | ridge | history | 4 | 5 | 153.34 | 151.84 | 171.83 | 1.51 | 0.20 | 1491.20 |
| soh | calce→nasa | random_forest | common | 1 | 5 | 25.51 | 20.25 | 20.14 | 5.26 | 0.00 | 75.60 |
| soh | calce→nasa | random_forest | common | 2 | 5 | 25.66 | 18.92 | 18.09 | 6.74 | 0.00 | 165.60 |
| soh | calce→nasa | random_forest | common | 4 | 5 | 25.56 | 12.30 | 11.51 | 13.25 | 0.00 | 276.20 |
| soh | calce→nasa | ridge | common | 1 | 5 | 25.66 | 20.70 | 19.99 | 4.96 | 0.00 | 75.60 |
| soh | calce→nasa | ridge | common | 2 | 5 | 25.77 | 19.47 | 18.58 | 6.31 | 0.00 | 165.60 |
| soh | calce→nasa | ridge | common | 4 | 5 | 25.74 | 17.90 | 16.55 | 7.84 | 0.00 | 276.20 |
| soh | nasa→calce | random_forest | common | 1 | 5 | 18.70 | 16.92 | 14.84 | 1.78 | 0.20 | 567.00 |
| soh | nasa→calce | random_forest | common | 2 | 5 | 18.56 | 11.10 | 8.55 | 7.46 | 0.00 | 1524.40 |
| soh | nasa→calce | random_forest | common | 4 | 5 | 18.12 | 9.74 | 8.20 | 8.38 | 0.00 | 2336.00 |
| soh | nasa→calce | ridge | common | 1 | 5 | 41.21 | 37.90 | 86.03 | 3.31 | 0.20 | 567.00 |
| soh | nasa→calce | ridge | common | 2 | 5 | 40.61 | 16.71 | 10.73 | 23.90 | 0.00 | 1524.40 |
| soh | nasa→calce | ridge | common | 4 | 5 | 41.19 | 15.85 | 9.37 | 25.34 | 0.00 | 2336.00 |
