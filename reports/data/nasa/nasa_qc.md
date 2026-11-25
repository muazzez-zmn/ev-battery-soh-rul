# NASA adaptörü kalite raporu

Adaptör: `src/data/adapters/nasa.py` · hücreler: B0005, B0006, B0007, B0018

## Hücre özeti

| cell_id | verified_scope | records | records_charge | records_discharge | records_impedance | cycles | capacity_first_Ah | capacity_last_Ah | capacity_min_Ah | invalid_capacity | capacity_outliers | recoveries | long_pauses | unpaired_charges | impedance_dropped | impedance_invalid | records_missing_fields | time_not_monotonic | repeated_timestamps | samples_dropped | cutoff_V_readme | min_discharge_voltage_V |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0005 | True | 616 | 170 | 168 | 278 | 168 | 1.857 | 1.325 | 1.288 | 0 | 0 | 7 | 4 | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 2.7 | 2.456 |
| B0006 | True | 616 | 170 | 168 | 278 | 168 | 2.035 | 1.186 | 1.154 | 0 | 0 | 11 | 4 | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 2.5 | 2.121 |
| B0007 | True | 616 | 170 | 168 | 278 | 168 | 1.891 | 1.433 | 1.401 | 0 | 0 | 7 | 4 | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 2.2 | 1.737 |
| B0018 | True | 319 | 134 | 132 | 53 | 132 | 1.855 | 1.341 | 1.341 | 0 | 0 | 9 | 7 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 2.5 | 2.279 |

## B0005

- Dosya SHA-256: `0eae4585baf3f200c09fe24c5ab884f1889679fc75206ca1aa19da704104f0b0`
- Kayıt türleri: {'charge': 170, 'discharge': 168, 'impedance': 278}; fiziksel döngü: 168
- README kesme gerilimi: 2.7 V; gözlenen en düşük deşarj gerilimi: 2.4557 V
- Eşleşmeyen şarj kayıtları: [23, 84, 616]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): yok; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 20, 'delta_Ah': 0.0442, 'pause_h': np.float64(310.4)}, {'cycle_index': 31, 'delta_Ah': 0.0477, 'pause_h': np.float64(37.31)}, {'cycle_index': 48, 'delta_Ah': 0.0575, 'pause_h': np.float64(73.29)}, {'cycle_index': 90, 'delta_Ah': 0.0883, 'pause_h': np.float64(33.52)}, {'cycle_index': 120, 'delta_Ah': 0.0258, 'pause_h': np.float64(20.97)}, {'cycle_index': 151, 'delta_Ah': 0.0362, 'pause_h': np.float64(8.02)}, {'cycle_index': 167, 'delta_Ah': 0.0216, 'pause_h': np.float64(19.53)}]
- Uzun duraklamalar (>24 sa): [20, 31, 48, 90]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 1
- Eksik alanlı kayıtlar: yok

## B0006

- Dosya SHA-256: `fa818ab4db5db8ab21e910b6dd6c3e20d3761bb9672089e1a4de8f96074616c5`
- Kayıt türleri: {'charge': 170, 'discharge': 168, 'impedance': 278}; fiziksel döngü: 168
- README kesme gerilimi: 2.5 V; gözlenen en düşük deşarj gerilimi: 2.1207 V
- Eşleşmeyen şarj kayıtları: [23, 84, 616]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): yok; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 20, 'delta_Ah': 0.112, 'pause_h': np.float64(310.4)}, {'cycle_index': 24, 'delta_Ah': 0.0217, 'pause_h': np.float64(5.43)}, {'cycle_index': 31, 'delta_Ah': 0.0675, 'pause_h': np.float64(37.31)}, {'cycle_index': 48, 'delta_Ah': 0.1213, 'pause_h': np.float64(73.29)}, {'cycle_index': 78, 'delta_Ah': 0.0427, 'pause_h': np.float64(8.98)}, {'cycle_index': 90, 'delta_Ah': 0.1519, 'pause_h': np.float64(33.52)}, {'cycle_index': 104, 'delta_Ah': 0.0316, 'pause_h': np.float64(6.06)}, {'cycle_index': 120, 'delta_Ah': 0.0309, 'pause_h': np.float64(20.97)}, {'cycle_index': 121, 'delta_Ah': 0.021, 'pause_h': np.float64(4.71)}, {'cycle_index': 134, 'delta_Ah': 0.0265, 'pause_h': np.float64(5.42)}, {'cycle_index': 151, 'delta_Ah': 0.0364, 'pause_h': np.float64(8.02)}]
- Uzun duraklamalar (>24 sa): [20, 31, 48, 90]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 1
- Eksik alanlı kayıtlar: yok

## B0007

- Dosya SHA-256: `d022afa086efaf54ab5b63f05220f5be178c8027e2fa8d68589db0e85a441a3b`
- Kayıt türleri: {'charge': 170, 'discharge': 168, 'impedance': 278}; fiziksel döngü: 168
- README kesme gerilimi: 2.2 V; gözlenen en düşük deşarj gerilimi: 1.737 V
- Eşleşmeyen şarj kayıtları: [23, 84, 616]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): yok; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 20, 'delta_Ah': 0.0324, 'pause_h': np.float64(310.4)}, {'cycle_index': 31, 'delta_Ah': 0.0343, 'pause_h': np.float64(37.31)}, {'cycle_index': 48, 'delta_Ah': 0.0347, 'pause_h': np.float64(73.29)}, {'cycle_index': 90, 'delta_Ah': 0.0982, 'pause_h': np.float64(33.52)}, {'cycle_index': 120, 'delta_Ah': 0.02, 'pause_h': np.float64(20.97)}, {'cycle_index': 151, 'delta_Ah': 0.0253, 'pause_h': np.float64(8.02)}, {'cycle_index': 167, 'delta_Ah': 0.0213, 'pause_h': np.float64(19.53)}]
- Uzun duraklamalar (>24 sa): [20, 31, 48, 90]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 1
- Eksik alanlı kayıtlar: yok

## B0018

- Dosya SHA-256: `d1e6c923a43ea1c9666b3a90bbb521757a067fd60b4d17dbfaa49c50b179da69`
- Kayıt türleri: {'charge': 134, 'impedance': 53, 'discharge': 132}; fiziksel döngü: 132
- README kesme gerilimi: 2.5 V; gözlenen en düşük deşarj gerilimi: 2.2786 V
- Eşleşmeyen şarj kayıtları: [115, 138]; ilk deşarjdan önceki empedans (atıldı): [2]
- Geçersiz kapasite (döngü): yok; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 25, 'delta_Ah': 0.0417, 'pause_h': np.float64(33.82)}, {'cycle_index': 40, 'delta_Ah': 0.062, 'pause_h': np.float64(43.24)}, {'cycle_index': 46, 'delta_Ah': 0.1312, 'pause_h': np.float64(244.69)}, {'cycle_index': 56, 'delta_Ah': 0.0679, 'pause_h': np.float64(31.61)}, {'cycle_index': 71, 'delta_Ah': 0.0371, 'pause_h': np.float64(15.33)}, {'cycle_index': 86, 'delta_Ah': 0.0449, 'pause_h': np.float64(18.64)}, {'cycle_index': 91, 'delta_Ah': 0.0391, 'pause_h': np.float64(9.92)}, {'cycle_index': 106, 'delta_Ah': 0.1037, 'pause_h': np.float64(82.19)}, {'cycle_index': 121, 'delta_Ah': 0.0806, 'pause_h': np.float64(43.19)}]
- Uzun duraklamalar (>24 sa): [10, 25, 40, 46, 56, 106, 121]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## Ham kayıt – çıktı karşılaştırması: B0005

| cycle_index | source_cycle_id | raw_record | raw_Capacity_Ah | out_discharge_capacity_Ah | raw_discharge_samples | out_timeseries_rows | raw_min_V | out_discharge_current_A | quality_flag |
|---|---|---|---|---|---|---|---|---|---|
| 1 | rec1+rec2 | 2 | 1.856 | 1.856 | 197 | 986 | 2.612 | -2.013 | 0 |
| 2 | rec3+rec4 | 4 | 1.846 | 1.846 | 196 | 1136 | 2.587 | -2.012 | 0 |
| 3 | rec5+rec6 | 6 | 1.835 | 1.835 | 195 | 1132 | 2.652 | -2.013 | 0 |
| 85 | rec292+rec294 | 294 | 1.538 | 1.538 | 327 | 3934 | 2.662 | -2.012 | 0 |
| 168 | rec613+rec614 | 614 | 1.325 | 1.325 | 300 | 3904 | 2.655 | -2.013 | 0 |

## Ham kayıt – çıktı karşılaştırması: B0006

| cycle_index | source_cycle_id | raw_record | raw_Capacity_Ah | out_discharge_capacity_Ah | raw_discharge_samples | out_timeseries_rows | raw_min_V | out_discharge_current_A | quality_flag |
|---|---|---|---|---|---|---|---|---|---|
| 1 | rec1+rec2 | 2 | 2.035 | 2.035 | 197 | 986 | 2.476 | -2.011 | 0 |
| 2 | rec3+rec4 | 4 | 2.025 | 2.025 | 196 | 1136 | 2.352 | -2.011 | 0 |
| 3 | rec5+rec6 | 6 | 2.013 | 2.013 | 195 | 1132 | 2.44 | -2.011 | 0 |
| 85 | rec292+rec294 | 294 | 1.452 | 1.452 | 327 | 3934 | 2.393 | -2.01 | 0 |
| 168 | rec613+rec614 | 614 | 1.186 | 1.186 | 300 | 3904 | 2.416 | -2.011 | 0 |

![Kapasite eğrileri](nasa_capacity.png)
