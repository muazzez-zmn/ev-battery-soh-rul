# NASA adaptörü kalite raporu

Adaptör: `src/data/adapters/nasa.py` · hücreler: B0005, B0006, B0007, B0018, B0025, B0026, B0027, B0028, B0029, B0030, B0031, B0032, B0033, B0034, B0036, B0038, B0039, B0040, B0041, B0042, B0043, B0044, B0045, B0046, B0047, B0048, B0049, B0050, B0051, B0052, B0053, B0054, B0055, B0056

## Hücre özeti

| cell_id | verified_scope | records | records_charge | records_discharge | records_impedance | cycles | capacity_first_Ah | capacity_last_Ah | capacity_min_Ah | invalid_capacity | capacity_outliers | recoveries | long_pauses | unpaired_charges | impedance_dropped | impedance_invalid | records_missing_fields | time_not_monotonic | repeated_timestamps | samples_dropped | cutoff_V_readme | min_discharge_voltage_V |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B0005 | True | 616 | 170 | 168 | 278 | 168 | 1.857 | 1.325 | 1.288 | 0 | 0 | 7 | 4 | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 2.7 | 2.456 |
| B0006 | True | 616 | 170 | 168 | 278 | 168 | 2.035 | 1.186 | 1.154 | 0 | 0 | 11 | 4 | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 2.5 | 2.121 |
| B0007 | True | 616 | 170 | 168 | 278 | 168 | 1.891 | 1.433 | 1.401 | 0 | 0 | 7 | 4 | 3 | 0 | 0 | 0 | 0 | 0 | 1 | 2.2 | 1.737 |
| B0018 | True | 319 | 134 | 132 | 53 | 132 | 1.855 | 1.341 | 1.341 | 0 | 0 | 9 | 7 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 2.5 | 2.279 |
| B0025 | False | 80 | 31 | 28 | 21 | 28 | 1.847 | 1.768 | 1.768 | 0 | 0 | 1 | 4 | 3 | 2 | 0 | 0 | 0 | 0 | 0 |  | 1.67 |
| B0026 | False | 80 | 31 | 28 | 21 | 28 | 1.813 | 1.769 | 1.386 | 0 | 1 | 3 | 4 | 3 | 2 | 0 | 0 | 0 | 0 | 0 |  | 1.773 |
| B0027 | False | 80 | 31 | 28 | 21 | 28 | 1.823 | 1.77 | 1.77 | 0 | 0 | 2 | 4 | 3 | 2 | 0 | 0 | 0 | 0 | 0 |  | 2.378 |
| B0028 | False | 80 | 31 | 28 | 21 | 28 | 1.805 | 1.717 | 1.717 | 0 | 0 | 1 | 4 | 3 | 2 | 0 | 0 | 0 | 0 | 0 |  | 2.531 |
| B0029 | False | 97 | 40 | 40 | 17 | 40 | 1.698 | 1.612 | 1.612 | 0 | 0 | 2 | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |  | 1.8 |
| B0030 | False | 97 | 40 | 40 | 17 | 40 | 1.656 | 1.563 | 1.563 | 0 | 0 | 3 | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |  | 1.917 |
| B0031 | False | 97 | 40 | 40 | 17 | 40 | 1.667 | 1.667 | 1.667 | 0 | 0 | 3 | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |  | 2.305 |
| B0032 | False | 97 | 40 | 40 | 17 | 40 | 1.705 | 1.636 | 1.636 | 0 | 0 | 4 | 2 | 1 | 1 | 0 | 0 | 0 | 0 | 0 |  | 2.603 |
| B0033 | False | 486 | 197 | 197 | 92 | 197 | 0.0684 | 1.315 | 0.0684 | 0 | 4 | 26 | 6 | 1 | 0 | 0 | 0 | 0 | 0 | 2 |  | 0.9861 |
| B0034 | False | 486 | 197 | 197 | 92 | 197 | 0.7459 | 1.28 | 0.7459 | 0 | 3 | 30 | 6 | 1 | 0 | 0 | 0 | 0 | 0 | 2 |  | 1.944 |
| B0036 | False | 486 | 197 | 197 | 92 | 197 | 1.002 | 1.559 | 1.002 | 0 | 3 | 6 | 6 | 1 | 0 | 0 | 0 | 0 | 0 | 2 |  | 2.603 |
| B0038 | False | 122 | 47 | 47 | 28 | 47 | 0.8981 | 1.53 | 0.8981 | 0 | 0 | 4 | 4 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |  | 2.003 |
| B0039 | False | 122 | 47 | 47 | 28 | 47 | 0.119 | 1.315 | 0.119 | 0 | 1 | 4 | 4 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |  | 2.419 |
| B0040 | False | 122 | 47 | 47 | 28 | 47 | 0.6735 | 0.557 | 0.4258 | 0 | 1 | 5 | 4 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |  | 1.749 |
| B0041 | False | 163 | 67 | 67 | 29 | 67 | 0.0556 | 0.8365 | 0.0441 | 0 | 0 | 2 | 2 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |  | 1.751 |
| B0042 | False | 275 | 113 | 112 | 50 | 112 | 1.729 | 1.337 | 0.0622 | 1 | 0 | 3 | 3 | 1 | 1 | 0 | 0 | 0 | 0 | 2 |  | 1.997 |
| B0043 | False | 275 | 113 | 112 | 50 | 112 | 1.714 | 1.277 | 0.0565 | 1 | 0 | 2 | 3 | 1 | 1 | 0 | 0 | 0 | 0 | 2 |  | 2.22 |
| B0044 | False | 275 | 113 | 112 | 50 | 112 | 1.687 | 1.249 | 0.0551 | 1 | 0 | 1 | 3 | 1 | 1 | 0 | 0 | 0 | 0 | 2 |  | 2.448 |
| B0045 | False | 184 | 72 | 72 | 40 | 72 | 1.082 | 0.6069 | 0.6069 | 2 | 0 | 5 | 4 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |  | 1.964 |
| B0046 | False | 184 | 72 | 72 | 40 | 72 | 1.728 | 1.154 | 1.124 | 3 | 1 | 4 | 4 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |  | 2.145 |
| B0047 | False | 184 | 72 | 72 | 40 | 72 | 1.674 | 1.157 | 1.106 | 3 | 0 | 5 | 4 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |  | 2.466 |
| B0048 | False | 184 | 72 | 72 | 40 | 72 | 1.658 | 1.223 | 1.158 | 3 | 0 | 5 | 4 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |  | 2.677 |
| B0049 | False | 62 | 25 | 25 | 12 | 25 | 0.8584 | 0.6914 | 0.6914 | 1 | 2 | 2 | 1 | 1 | 0 | 8 | 0 | 0 | 0 | 1 |  | 1.971 |
| B0050 | False | 62 | 25 | 25 | 12 | 25 | 0.8631 | 0.2781 | 0.0326 | 5 | 7 | 7 | 1 | 1 | 0 | 4 | 0 | 0 | 0 | 1 |  | 0.1927 |
| B0051 | False | 62 | 25 | 25 | 12 | 25 | 0.6435 | 0.6778 | 0.6435 | 1 | 2 | 2 | 1 | 1 | 0 | 1 | 0 | 0 | 0 | 1 |  | 2.469 |
| B0052 | False | 62 | 25 | 25 | 12 | 25 | 0.8607 | 1.352 | 0.8607 | 21 | 1 | 1 | 1 | 1 | 0 | 10 | 0 | 0 | 0 | 1 |  | 0.2268 |
| B0053 | False | 137 | 55 | 56 | 26 | 56 | 1.069 | 1.01 | 0.9801 | 1 | 0 | 14 | 1 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |  | 1.933 |
| B0054 | False | 253 | 102 | 103 | 48 | 103 | 0.7399 | 0.8374 | 0.7399 | 1 | 1 | 18 | 4 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |  | 2.159 |
| B0055 | False | 252 | 102 | 102 | 48 | 102 | 0.799 | 0.9908 | 0.799 | 0 | 1 | 16 | 4 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |  | 2.479 |
| B0056 | False | 252 | 102 | 102 | 48 | 102 | 0.7853 | 1.129 | 0.7853 | 0 | 1 | 25 | 4 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |  | 2.68 |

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

## B0025

- Dosya SHA-256: `38894747a9c79d719e95a2e6c42be18017e29c522b760056b680a65105d1a15f`
- Kayıt türleri: {'impedance': 21, 'charge': 31, 'discharge': 28}; fiziksel döngü: 28
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 1.6704 V
- Eşleşmeyen şarj kayıtları: [21, 61, 80]; ilk deşarjdan önceki empedans (atıldı): [1, 3]
- Geçersiz kapasite (döngü): yok; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 7, 'delta_Ah': 0.0223, 'pause_h': np.float64(6.0)}]
- Uzun duraklamalar (>24 sa): [6, 17, 23, 28]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0026

- Dosya SHA-256: `ca5eee0b33d8070e3a6c254696444a0c65a12f40587fcfc8db858640b2e6e36c`
- Kayıt türleri: {'impedance': 21, 'charge': 31, 'discharge': 28}; fiziksel döngü: 28
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 1.7731 V
- Eşleşmeyen şarj kayıtları: [21, 61, 80]; ilk deşarjdan önceki empedans (atıldı): [1, 3]
- Geçersiz kapasite (döngü): yok; aykırı kapasite: [6]
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 7, 'delta_Ah': 0.4302, 'pause_h': np.float64(6.0)}, {'cycle_index': 12, 'delta_Ah': 0.0921, 'pause_h': np.float64(5.98)}, {'cycle_index': 18, 'delta_Ah': 0.1189, 'pause_h': np.float64(5.82)}]
- Uzun duraklamalar (>24 sa): [6, 17, 23, 28]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0027

- Dosya SHA-256: `de2b4045ef20a6900885e169f3540664bb637f5f94b41fb4333c31d759237209`
- Kayıt türleri: {'impedance': 21, 'charge': 31, 'discharge': 28}; fiziksel döngü: 28
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 2.3783 V
- Eşleşmeyen şarj kayıtları: [21, 61, 80]; ilk deşarjdan önceki empedans (atıldı): [1, 3]
- Geçersiz kapasite (döngü): yok; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 7, 'delta_Ah': 0.0219, 'pause_h': np.float64(6.0)}, {'cycle_index': 18, 'delta_Ah': 0.0325, 'pause_h': np.float64(5.82)}]
- Uzun duraklamalar (>24 sa): [6, 17, 23, 28]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0028

- Dosya SHA-256: `050c377e85a2c41165f2e2e0d22bf9575385dd8c835a713c27edb65af6bb25e8`
- Kayıt türleri: {'impedance': 21, 'charge': 31, 'discharge': 28}; fiziksel döngü: 28
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 2.5306 V
- Eşleşmeyen şarj kayıtları: [21, 61, 80]; ilk deşarjdan önceki empedans (atıldı): [1, 3]
- Geçersiz kapasite (döngü): yok; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 18, 'delta_Ah': 0.0239, 'pause_h': np.float64(5.82)}]
- Uzun duraklamalar (>24 sa): [6, 17, 23, 28]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0029

- Dosya SHA-256: `da9c63ac7b8a10d2354ff53fec9be23f4194352e667de5c503b069f7d267ebb2`
- Kayıt türleri: {'impedance': 17, 'discharge': 40, 'charge': 40}; fiziksel döngü: 40
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 1.8 V
- Eşleşmeyen şarj kayıtları: [96]; ilk deşarjdan önceki empedans (atıldı): [1]
- Geçersiz kapasite (döngü): yok; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.1472, 'pause_h': np.float64(3.22)}, {'cycle_index': 16, 'delta_Ah': 0.0405, 'pause_h': np.float64(56.72)}]
- Uzun duraklamalar (>24 sa): [6, 16]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0030

- Dosya SHA-256: `c29a910256812449aa6090031471a57440e2e7bc827bd2c822b0d3135485cc99`
- Kayıt türleri: {'impedance': 17, 'discharge': 40, 'charge': 40}; fiziksel döngü: 40
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 1.9167 V
- Eşleşmeyen şarj kayıtları: [96]; ilk deşarjdan önceki empedans (atıldı): [1]
- Geçersiz kapasite (döngü): yok; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.1255, 'pause_h': np.float64(3.22)}, {'cycle_index': 16, 'delta_Ah': 0.0515, 'pause_h': np.float64(56.72)}, {'cycle_index': 26, 'delta_Ah': 0.031, 'pause_h': np.float64(16.21)}]
- Uzun duraklamalar (>24 sa): [6, 16]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0031

- Dosya SHA-256: `c47cb3a5ef47ef4de26fcc80c2173fec24a139f6c305852fccee603cd6c4bcec`
- Kayıt türleri: {'impedance': 17, 'discharge': 40, 'charge': 40}; fiziksel döngü: 40
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 2.3048 V
- Eşleşmeyen şarj kayıtları: [96]; ilk deşarjdan önceki empedans (atıldı): [1]
- Geçersiz kapasite (döngü): yok; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.1662, 'pause_h': np.float64(3.22)}, {'cycle_index': 7, 'delta_Ah': 0.0424, 'pause_h': np.float64(3.15)}, {'cycle_index': 17, 'delta_Ah': 0.043, 'pause_h': np.float64(3.07)}]
- Uzun duraklamalar (>24 sa): [6, 16]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0032

- Dosya SHA-256: `bd146cad3a18f9e8d42d05014c90e7bcde7abc7ccc89bdd46e5655604c61bc0f`
- Kayıt türleri: {'impedance': 17, 'discharge': 40, 'charge': 40}; fiziksel döngü: 40
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 2.6028 V
- Eşleşmeyen şarj kayıtları: [96]; ilk deşarjdan önceki empedans (atıldı): [1]
- Geçersiz kapasite (döngü): yok; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.1892, 'pause_h': np.float64(3.22)}, {'cycle_index': 16, 'delta_Ah': 0.0295, 'pause_h': np.float64(56.72)}, {'cycle_index': 26, 'delta_Ah': 0.0312, 'pause_h': np.float64(16.21)}, {'cycle_index': 36, 'delta_Ah': 0.0213, 'pause_h': np.float64(11.47)}]
- Uzun duraklamalar (>24 sa): [6, 16]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0033

- Dosya SHA-256: `3f6b44d7e123b9e9e4a26c3651acd0b9f38ca4d21aac3930bd9197ccf8b04426`
- Kayıt türleri: {'discharge': 197, 'impedance': 92, 'charge': 197}; fiziksel döngü: 197
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 0.9861 V
- Eşleşmeyen şarj kayıtları: [485]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): yok; aykırı kapasite: [1, 2, 46, 114]
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.6211, 'pause_h': np.float64(4.74)}, {'cycle_index': 3, 'delta_Ah': 0.4715, 'pause_h': np.float64(3.95)}, {'cycle_index': 4, 'delta_Ah': 0.0919, 'pause_h': np.float64(3.93)}, {'cycle_index': 5, 'delta_Ah': 0.05, 'pause_h': np.float64(3.92)}, {'cycle_index': 8, 'delta_Ah': 0.4247, 'pause_h': np.float64(3.94)}, {'cycle_index': 12, 'delta_Ah': 0.0209, 'pause_h': np.float64(5.13)}, {'cycle_index': 17, 'delta_Ah': 0.036, 'pause_h': np.float64(5.13)}, {'cycle_index': 18, 'delta_Ah': 0.0266, 'pause_h': np.float64(3.94)}, {'cycle_index': 22, 'delta_Ah': 0.1101, 'pause_h': np.float64(83.04)}, {'cycle_index': 38, 'delta_Ah': 0.0317, 'pause_h': np.float64(5.12)}, {'cycle_index': 43, 'delta_Ah': 0.0553, 'pause_h': np.float64(32.65)}, {'cycle_index': 46, 'delta_Ah': 0.2734, 'pause_h': np.float64(308.08)}, {'cycle_index': 62, 'delta_Ah': 0.0307, 'pause_h': np.float64(5.11)}, {'cycle_index': 67, 'delta_Ah': 0.1006, 'pause_h': np.float64(127.88)}, {'cycle_index': 103, 'delta_Ah': 0.0202, 'pause_h': np.float64(5.1)}, {'cycle_index': 108, 'delta_Ah': 0.0356, 'pause_h': np.float64(5.1)}, {'cycle_index': 114, 'delta_Ah': 0.425, 'pause_h': np.float64(6.67)}, {'cycle_index': 135, 'delta_Ah': 0.0733, 'pause_h': np.float64(32.38)}, {'cycle_index': 143, 'delta_Ah': 0.0328, 'pause_h': np.float64(3.79)}, {'cycle_index': 145, 'delta_Ah': 0.1949, 'pause_h': np.float64(3.85)}, {'cycle_index': 146, 'delta_Ah': 0.0339, 'pause_h': np.float64(5.07)}, {'cycle_index': 148, 'delta_Ah': 1.062, 'pause_h': np.float64(3.81)}, {'cycle_index': 157, 'delta_Ah': 0.3153, 'pause_h': np.float64(5.09)}, {'cycle_index': 162, 'delta_Ah': 0.0202, 'pause_h': np.float64(5.1)}, {'cycle_index': 193, 'delta_Ah': 0.0234, 'pause_h': np.float64(5.05)}, {'cycle_index': 194, 'delta_Ah': 0.0354, 'pause_h': np.float64(3.87)}]
- Uzun duraklamalar (>24 sa): [22, 43, 46, 67, 135, 156]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 2
- Eksik alanlı kayıtlar: yok

## B0034

- Dosya SHA-256: `d8cd5faff49f0d5672736327c5cd16913e0a0f08fb2817f672f52a67184cb885`
- Kayıt türleri: {'discharge': 197, 'impedance': 92, 'charge': 197}; fiziksel döngü: 197
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 1.9435 V
- Eşleşmeyen şarj kayıtları: [485]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): yok; aykırı kapasite: [1, 46, 114]
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.9164, 'pause_h': np.float64(4.74)}, {'cycle_index': 17, 'delta_Ah': 0.046, 'pause_h': np.float64(5.13)}, {'cycle_index': 18, 'delta_Ah': 0.0376, 'pause_h': np.float64(3.94)}, {'cycle_index': 22, 'delta_Ah': 0.2278, 'pause_h': np.float64(83.04)}, {'cycle_index': 33, 'delta_Ah': 0.033, 'pause_h': np.float64(5.12)}, {'cycle_index': 38, 'delta_Ah': 0.0691, 'pause_h': np.float64(5.12)}, {'cycle_index': 43, 'delta_Ah': 0.1325, 'pause_h': np.float64(32.65)}, {'cycle_index': 46, 'delta_Ah': 0.3124, 'pause_h': np.float64(308.08)}, {'cycle_index': 57, 'delta_Ah': 0.0459, 'pause_h': np.float64(5.11)}, {'cycle_index': 62, 'delta_Ah': 0.0847, 'pause_h': np.float64(5.11)}, {'cycle_index': 67, 'delta_Ah': 0.1969, 'pause_h': np.float64(127.88)}, {'cycle_index': 73, 'delta_Ah': 0.0602, 'pause_h': np.float64(5.1)}, {'cycle_index': 91, 'delta_Ah': 0.0314, 'pause_h': np.float64(3.88)}, {'cycle_index': 96, 'delta_Ah': 0.0318, 'pause_h': np.float64(3.9)}, {'cycle_index': 102, 'delta_Ah': 0.0466, 'pause_h': np.float64(3.9)}, {'cycle_index': 103, 'delta_Ah': 0.0349, 'pause_h': np.float64(5.1)}, {'cycle_index': 108, 'delta_Ah': 0.0657, 'pause_h': np.float64(5.1)}, {'cycle_index': 113, 'delta_Ah': 0.0237, 'pause_h': np.float64(5.09)}, {'cycle_index': 114, 'delta_Ah': 0.4097, 'pause_h': np.float64(6.67)}, {'cycle_index': 130, 'delta_Ah': 0.0493, 'pause_h': np.float64(5.08)}, {'cycle_index': 135, 'delta_Ah': 0.0723, 'pause_h': np.float64(32.38)}, {'cycle_index': 141, 'delta_Ah': 0.0354, 'pause_h': np.float64(5.04)}, {'cycle_index': 148, 'delta_Ah': 0.0275, 'pause_h': np.float64(3.81)}, {'cycle_index': 156, 'delta_Ah': 0.1725, 'pause_h': np.float64(208.46)}, {'cycle_index': 167, 'delta_Ah': 0.0346, 'pause_h': np.float64(5.08)}, {'cycle_index': 173, 'delta_Ah': 0.0339, 'pause_h': np.float64(3.88)}, {'cycle_index': 174, 'delta_Ah': 0.022, 'pause_h': np.float64(3.85)}, {'cycle_index': 177, 'delta_Ah': 0.0539, 'pause_h': np.float64(18.4)}, {'cycle_index': 191, 'delta_Ah': 0.0205, 'pause_h': np.float64(3.85)}, {'cycle_index': 193, 'delta_Ah': 0.076, 'pause_h': np.float64(5.05)}]
- Uzun duraklamalar (>24 sa): [22, 43, 46, 67, 135, 156]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 2
- Eksik alanlı kayıtlar: yok

## B0036

- Dosya SHA-256: `40511cccf0262d61b8345fdfe6c4e0a67ccc42e7f5e869ec32c7f33619e7dc15`
- Kayıt türleri: {'discharge': 197, 'impedance': 92, 'charge': 197}; fiziksel döngü: 197
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 2.6025 V
- Eşleşmeyen şarj kayıtları: [485]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): yok; aykırı kapasite: [1, 46, 114]
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.7991, 'pause_h': np.float64(4.74)}, {'cycle_index': 46, 'delta_Ah': 0.2223, 'pause_h': np.float64(308.08)}, {'cycle_index': 114, 'delta_Ah': 0.7659, 'pause_h': np.float64(6.67)}, {'cycle_index': 135, 'delta_Ah': 0.025, 'pause_h': np.float64(32.38)}, {'cycle_index': 156, 'delta_Ah': 0.0551, 'pause_h': np.float64(208.46)}, {'cycle_index': 193, 'delta_Ah': 0.024, 'pause_h': np.float64(5.05)}]
- Uzun duraklamalar (>24 sa): [22, 43, 46, 67, 135, 156]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 2
- Eksik alanlı kayıtlar: yok

## B0038

- Dosya SHA-256: `41d4a6977e3f3a46623f80ad8f6e5ba6ad83a2746403f71966c88a4722ffd409`
- Kayıt türleri: {'discharge': 47, 'impedance': 28, 'charge': 47}; fiziksel döngü: 47
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 2.0028 V
- Eşleşmeyen şarj kayıtları: [122]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): yok; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.2046, 'pause_h': np.float64(4.44)}, {'cycle_index': 7, 'delta_Ah': 0.0515, 'pause_h': np.float64(25.28)}, {'cycle_index': 13, 'delta_Ah': 0.7334, 'pause_h': np.float64(103.31)}, {'cycle_index': 14, 'delta_Ah': 0.0378, 'pause_h': np.float64(5.62)}]
- Uzun duraklamalar (>24 sa): [7, 13, 19, 46]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0039

- Dosya SHA-256: `0ea0a44622b61f13306cfc9c7080c7a6a8eb187da38607bfdc776974fcb5f000`
- Kayıt türleri: {'discharge': 47, 'impedance': 28, 'charge': 47}; fiziksel döngü: 47
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 2.4193 V
- Eşleşmeyen şarj kayıtları: [122]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): yok; aykırı kapasite: [3]
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.3539, 'pause_h': np.float64(4.44)}, {'cycle_index': 4, 'delta_Ah': 0.316, 'pause_h': np.float64(3.45)}, {'cycle_index': 13, 'delta_Ah': 1.3335, 'pause_h': np.float64(103.31)}, {'cycle_index': 14, 'delta_Ah': 0.0233, 'pause_h': np.float64(5.62)}]
- Uzun duraklamalar (>24 sa): [7, 13, 19, 46]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0040

- Dosya SHA-256: `1d7eb3dbf82bda46837831756999d911211b9ed0cc892c7e2e8d7f9059a5e013`
- Kayıt türleri: {'discharge': 47, 'impedance': 28, 'charge': 47}; fiziksel döngü: 47
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 1.749 V
- Eşleşmeyen şarj kayıtları: [122]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): yok; aykırı kapasite: [46]
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.1178, 'pause_h': np.float64(4.44)}, {'cycle_index': 7, 'delta_Ah': 0.0379, 'pause_h': np.float64(25.28)}, {'cycle_index': 13, 'delta_Ah': 0.9925, 'pause_h': np.float64(103.31)}, {'cycle_index': 14, 'delta_Ah': 0.0234, 'pause_h': np.float64(5.62)}, {'cycle_index': 47, 'delta_Ah': 0.1312, 'pause_h': np.float64(4.08)}]
- Uzun duraklamalar (>24 sa): [7, 13, 19, 46]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0041

- Dosya SHA-256: `a5440bfb8a141a123ed255ddccaec736b7e04028bce266f04da44c99d53c1eaf`
- Kayıt türleri: {'discharge': 67, 'charge': 67, 'impedance': 29}; fiziksel döngü: 67
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 1.7506 V
- Eşleşmeyen şarj kayıtları: [163]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): yok; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 43, 'delta_Ah': 1.1674, 'pause_h': np.float64(39.55)}, {'cycle_index': 65, 'delta_Ah': 0.0214, 'pause_h': np.float64(4.48)}]
- Uzun duraklamalar (>24 sa): [22, 43]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0042

- Dosya SHA-256: `4c39701508278c7a4f14e8af299f2510403dca30f2627fcf30c0ad7dc9f33675`
- Kayıt türleri: {'charge': 113, 'impedance': 50, 'discharge': 112}; fiziksel döngü: 112
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 1.9973 V
- Eşleşmeyen şarj kayıtları: [275]; ilk deşarjdan önceki empedans (atıldı): [2]
- Geçersiz kapasite (döngü): [6]; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 21, 'delta_Ah': 0.0313, 'pause_h': np.float64(11.85)}, {'cycle_index': 88, 'delta_Ah': 1.3751, 'pause_h': np.float64(39.55)}, {'cycle_index': 89, 'delta_Ah': 0.0869, 'pause_h': np.float64(5.8)}]
- Uzun duraklamalar (>24 sa): [46, 67, 88]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 2
- Eksik alanlı kayıtlar: yok

## B0043

- Dosya SHA-256: `3e937018342628667a0b1cf30ce804aebed9a1d79577de372d5232ad4bf96034`
- Kayıt türleri: {'charge': 113, 'impedance': 50, 'discharge': 112}; fiziksel döngü: 112
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 2.2201 V
- Eşleşmeyen şarj kayıtları: [275]; ilk deşarjdan önceki empedans (atıldı): [2]
- Geçersiz kapasite (döngü): [6]; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 88, 'delta_Ah': 1.4633, 'pause_h': np.float64(39.55)}, {'cycle_index': 89, 'delta_Ah': 0.0275, 'pause_h': np.float64(5.8)}]
- Uzun duraklamalar (>24 sa): [46, 67, 88]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 2
- Eksik alanlı kayıtlar: yok

## B0044

- Dosya SHA-256: `e66d3620de32f134619eaf9692a41d2ab70fa3f8c49211c2b303261504974f30`
- Kayıt türleri: {'charge': 113, 'impedance': 50, 'discharge': 112}; fiziksel döngü: 112
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 2.4477 V
- Eşleşmeyen şarj kayıtları: [275]; ilk deşarjdan önceki empedans (atıldı): [2]
- Geçersiz kapasite (döngü): [6]; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 88, 'delta_Ah': 1.416, 'pause_h': np.float64(39.55)}]
- Uzun duraklamalar (>24 sa): [46, 67, 88]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 2
- Eksik alanlı kayıtlar: yok

## B0045

- Dosya SHA-256: `dc8e4cc149fe87f4ff855f30f0d31155ada6f467d06f5365550bab9370670fe3`
- Kayıt türleri: {'discharge': 72, 'impedance': 40, 'charge': 72}; fiziksel döngü: 72
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 1.9641 V
- Eşleşmeyen şarj kayıtları: [183]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): [20, 66]; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 8, 'delta_Ah': 0.0248, 'pause_h': np.float64(5.76)}, {'cycle_index': 14, 'delta_Ah': 0.024, 'pause_h': np.float64(5.74)}, {'cycle_index': 35, 'delta_Ah': 0.0467, 'pause_h': np.float64(5.61)}, {'cycle_index': 63, 'delta_Ah': 0.0263, 'pause_h': np.float64(4.32)}, {'cycle_index': 68, 'delta_Ah': 0.0229, 'pause_h': np.float64(5.61)}]
- Uzun duraklamalar (>24 sa): [13, 34, 55, 67]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0046

- Dosya SHA-256: `fe62dffc7079f6131e591415c740f6863364b23e728fe2aa7286a9c749dcdebc`
- Kayıt türleri: {'discharge': 72, 'impedance': 40, 'charge': 72}; fiziksel döngü: 72
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 2.1449 V
- Eşleşmeyen şarj kayıtları: [183]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): [20, 54, 66]; aykırı kapasite: [1]
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 21, 'delta_Ah': 0.0485, 'pause_h': np.float64(8.2)}, {'cycle_index': 34, 'delta_Ah': 0.0449, 'pause_h': np.float64(74.36)}, {'cycle_index': 55, 'delta_Ah': 0.0904, 'pause_h': np.float64(80.47)}, {'cycle_index': 67, 'delta_Ah': 0.1178, 'pause_h': np.float64(75.96)}]
- Uzun duraklamalar (>24 sa): [13, 34, 55, 67]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0047

- Dosya SHA-256: `8089a9180cf353704642c457c844d83dd2e83aa2fc43fe4f7c05322f86fd0648`
- Kayıt türleri: {'discharge': 72, 'impedance': 40, 'charge': 72}; fiziksel döngü: 72
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 2.4655 V
- Eşleşmeyen şarj kayıtları: [183]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): [20, 54, 66]; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 13, 'delta_Ah': 0.0408, 'pause_h': np.float64(78.26)}, {'cycle_index': 21, 'delta_Ah': 0.0282, 'pause_h': np.float64(8.2)}, {'cycle_index': 34, 'delta_Ah': 0.0751, 'pause_h': np.float64(74.36)}, {'cycle_index': 55, 'delta_Ah': 0.0848, 'pause_h': np.float64(80.47)}, {'cycle_index': 67, 'delta_Ah': 0.0829, 'pause_h': np.float64(75.96)}]
- Uzun duraklamalar (>24 sa): [13, 34, 55, 67]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0048

- Dosya SHA-256: `341219d38d8531e0a89ecaa18736b79e1547d22edea4a1d45357bb5bfeb7757d`
- Kayıt türleri: {'discharge': 72, 'impedance': 40, 'charge': 72}; fiziksel döngü: 72
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 2.6767 V
- Eşleşmeyen şarj kayıtları: [183]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): [20, 54, 66]; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 13, 'delta_Ah': 0.0294, 'pause_h': np.float64(78.26)}, {'cycle_index': 21, 'delta_Ah': 0.0284, 'pause_h': np.float64(8.2)}, {'cycle_index': 34, 'delta_Ah': 0.0637, 'pause_h': np.float64(74.36)}, {'cycle_index': 55, 'delta_Ah': 0.1017, 'pause_h': np.float64(80.47)}, {'cycle_index': 67, 'delta_Ah': 0.0917, 'pause_h': np.float64(75.96)}]
- Uzun duraklamalar (>24 sa): [13, 34, 55, 67]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0049

- Dosya SHA-256: `bf56a4362287c8489dbeda27b823432f1e587473a7bf7096deec057c5a44d895`
- Kayıt türleri: {'discharge': 25, 'impedance': 12, 'charge': 25}; fiziksel döngü: 25
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 1.9714 V
- Eşleşmeyen şarj kayıtları: [61]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): [17]; aykırı kapasite: [1, 5]
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.5625, 'pause_h': np.float64(4.71)}, {'cycle_index': 5, 'delta_Ah': 1.0143, 'pause_h': np.float64(52.67)}]
- Uzun duraklamalar (>24 sa): [5]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 1
- Eksik alanlı kayıtlar: yok

## B0050

- Dosya SHA-256: `4dcb2475a8e689d54ac231832b40be0bf081805f28f69524e1c46f4c1d153d4e`
- Kayıt türleri: {'discharge': 25, 'impedance': 12, 'charge': 25}; fiziksel döngü: 25
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 0.1927 V
- Eşleşmeyen şarj kayıtları: [61]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): [17, 22, 23, 24, 25]; aykırı kapasite: [1, 5, 6, 11, 13, 14, 19]
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.7856, 'pause_h': np.float64(4.71)}, {'cycle_index': 6, 'delta_Ah': 2.6076, 'pause_h': np.float64(5.51)}, {'cycle_index': 12, 'delta_Ah': 0.8734, 'pause_h': np.float64(3.58)}, {'cycle_index': 13, 'delta_Ah': 0.0287, 'pause_h': np.float64(3.78)}, {'cycle_index': 15, 'delta_Ah': 0.4971, 'pause_h': np.float64(3.57)}, {'cycle_index': 19, 'delta_Ah': 0.9996, 'pause_h': np.float64(3.57)}, {'cycle_index': 21, 'delta_Ah': 0.1819, 'pause_h': np.float64(4.7)}]
- Uzun duraklamalar (>24 sa): [5]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 1
- Eksik alanlı kayıtlar: yok

## B0051

- Dosya SHA-256: `37c247607dc7e5384fae4ef595d8b2f9072a2107ce1112fe0a460b4f48c8894b`
- Kayıt türleri: {'discharge': 25, 'impedance': 12, 'charge': 25}; fiziksel döngü: 25
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 2.4694 V
- Eşleşmeyen şarj kayıtları: [61]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): [17]; aykırı kapasite: [1, 5]
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.6497, 'pause_h': np.float64(4.71)}, {'cycle_index': 5, 'delta_Ah': 1.127, 'pause_h': np.float64(52.67)}]
- Uzun duraklamalar (>24 sa): [5]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 1
- Eksik alanlı kayıtlar: yok

## B0052

- Dosya SHA-256: `640d86ac187b223c2edf83715b0f95ba5faeaaf5402a51dc81fc5f6275d4edd8`
- Kayıt türleri: {'discharge': 25, 'impedance': 12, 'charge': 25}; fiziksel döngü: 25
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 0.2268 V
- Eşleşmeyen şarj kayıtları: [61]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): [5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25]; aykırı kapasite: [1]
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.5577, 'pause_h': np.float64(4.71)}]
- Uzun duraklamalar (>24 sa): [5]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 1
- Eksik alanlı kayıtlar: yok

## B0053

- Dosya SHA-256: `5ae945704d75f9865608c1bf585c80b62ba8e6a98c555840735c1f64fa5513f9`
- Kayıt türleri: {'discharge': 56, 'impedance': 26, 'charge': 55}; fiziksel döngü: 56
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 1.9334 V
- Eşleşmeyen şarj kayıtları: yok; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): [56]; aykırı kapasite: yok
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.0849, 'pause_h': np.float64(4.89)}, {'cycle_index': 12, 'delta_Ah': 0.0349, 'pause_h': np.float64(4.92)}, {'cycle_index': 17, 'delta_Ah': 0.0431, 'pause_h': np.float64(4.91)}, {'cycle_index': 20, 'delta_Ah': 0.0234, 'pause_h': np.float64(3.71)}, {'cycle_index': 23, 'delta_Ah': 0.041, 'pause_h': np.float64(4.92)}, {'cycle_index': 28, 'delta_Ah': 0.0229, 'pause_h': np.float64(4.91)}, {'cycle_index': 30, 'delta_Ah': 0.043, 'pause_h': np.float64(3.71)}, {'cycle_index': 34, 'delta_Ah': 0.0566, 'pause_h': np.float64(3.7)}, {'cycle_index': 38, 'delta_Ah': 0.0241, 'pause_h': np.float64(4.89)}, {'cycle_index': 40, 'delta_Ah': 0.023, 'pause_h': np.float64(3.7)}, {'cycle_index': 43, 'delta_Ah': 0.1272, 'pause_h': np.float64(84.5)}, {'cycle_index': 46, 'delta_Ah': 0.0384, 'pause_h': np.float64(3.73)}, {'cycle_index': 51, 'delta_Ah': 0.0252, 'pause_h': np.float64(3.71)}, {'cycle_index': 53, 'delta_Ah': 0.0456, 'pause_h': np.float64(3.71)}]
- Uzun duraklamalar (>24 sa): [43]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0054

- Dosya SHA-256: `02ececa6edf2ab1febdfa31daccaaff59b090e627b9403a59060157c9488712a`
- Kayıt türleri: {'discharge': 103, 'impedance': 48, 'charge': 102}; fiziksel döngü: 103
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 2.1589 V
- Eşleşmeyen şarj kayıtları: yok; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): [103]; aykırı kapasite: [1]
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.4266, 'pause_h': np.float64(4.97)}, {'cycle_index': 17, 'delta_Ah': 0.0218, 'pause_h': np.float64(4.96)}, {'cycle_index': 22, 'delta_Ah': 0.1215, 'pause_h': np.float64(67.65)}, {'cycle_index': 33, 'delta_Ah': 0.0217, 'pause_h': np.float64(4.94)}, {'cycle_index': 40, 'delta_Ah': 0.0211, 'pause_h': np.float64(3.74)}, {'cycle_index': 43, 'delta_Ah': 0.0663, 'pause_h': np.float64(36.25)}, {'cycle_index': 49, 'delta_Ah': 0.1087, 'pause_h': np.float64(4.89)}, {'cycle_index': 56, 'delta_Ah': 0.0222, 'pause_h': np.float64(3.73)}, {'cycle_index': 61, 'delta_Ah': 0.0224, 'pause_h': np.float64(3.72)}, {'cycle_index': 66, 'delta_Ah': 0.0298, 'pause_h': np.float64(3.72)}, {'cycle_index': 71, 'delta_Ah': 0.0222, 'pause_h': np.float64(3.73)}, {'cycle_index': 77, 'delta_Ah': 0.0227, 'pause_h': np.float64(3.71)}, {'cycle_index': 79, 'delta_Ah': 0.0297, 'pause_h': np.float64(3.7)}, {'cycle_index': 81, 'delta_Ah': 0.0224, 'pause_h': np.float64(3.7)}, {'cycle_index': 87, 'delta_Ah': 0.0227, 'pause_h': np.float64(3.7)}, {'cycle_index': 90, 'delta_Ah': 0.0325, 'pause_h': np.float64(84.5)}, {'cycle_index': 91, 'delta_Ah': 0.0311, 'pause_h': np.float64(4.93)}, {'cycle_index': 98, 'delta_Ah': 0.0245, 'pause_h': np.float64(3.71)}]
- Uzun duraklamalar (>24 sa): [22, 43, 48, 90]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0055

- Dosya SHA-256: `8405c13378ced0894019a74f343057b0151f58c417fed45a5e068c4e372ea039`
- Kayıt türleri: {'discharge': 102, 'impedance': 48, 'charge': 102}; fiziksel döngü: 102
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 2.4794 V
- Eşleşmeyen şarj kayıtları: [252]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): yok; aykırı kapasite: [1]
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.5209, 'pause_h': np.float64(4.97)}, {'cycle_index': 22, 'delta_Ah': 0.1205, 'pause_h': np.float64(67.65)}, {'cycle_index': 33, 'delta_Ah': 0.0221, 'pause_h': np.float64(4.94)}, {'cycle_index': 35, 'delta_Ah': 0.0218, 'pause_h': np.float64(3.74)}, {'cycle_index': 37, 'delta_Ah': 0.0225, 'pause_h': np.float64(3.74)}, {'cycle_index': 43, 'delta_Ah': 0.0408, 'pause_h': np.float64(36.25)}, {'cycle_index': 49, 'delta_Ah': 0.0476, 'pause_h': np.float64(4.89)}, {'cycle_index': 59, 'delta_Ah': 0.0218, 'pause_h': np.float64(4.92)}, {'cycle_index': 64, 'delta_Ah': 0.0298, 'pause_h': np.float64(4.91)}, {'cycle_index': 70, 'delta_Ah': 0.0277, 'pause_h': np.float64(4.92)}, {'cycle_index': 75, 'delta_Ah': 0.0226, 'pause_h': np.float64(4.91)}, {'cycle_index': 77, 'delta_Ah': 0.0294, 'pause_h': np.float64(3.71)}, {'cycle_index': 81, 'delta_Ah': 0.0292, 'pause_h': np.float64(3.7)}, {'cycle_index': 90, 'delta_Ah': 0.0908, 'pause_h': np.float64(84.5)}, {'cycle_index': 98, 'delta_Ah': 0.0249, 'pause_h': np.float64(3.71)}, {'cycle_index': 100, 'delta_Ah': 0.031, 'pause_h': np.float64(3.71)}]
- Uzun duraklamalar (>24 sa): [22, 43, 48, 90]; kayıt içi geri giden zaman: yok
- Tekrarlı zaman damgası: 0; çıkarılan örnek (NaN/aralık dışı): 0
- Eksik alanlı kayıtlar: yok

## B0056

- Dosya SHA-256: `e894d92938c6fb09b6455bcc49330902c0e3ea8ee65129f664f1718a4843e709`
- Kayıt türleri: {'discharge': 102, 'impedance': 48, 'charge': 102}; fiziksel döngü: 102
- README kesme gerilimi: None V; gözlenen en düşük deşarj gerilimi: 2.6803 V
- Eşleşmeyen şarj kayıtları: [252]; ilk deşarjdan önceki empedans (atıldı): yok
- Geçersiz kapasite (döngü): yok; aykırı kapasite: [1]
- Kapasite toparlanmaları (düzeltilmedi): [{'cycle_index': 2, 'delta_Ah': 0.5591, 'pause_h': np.float64(4.97)}, {'cycle_index': 7, 'delta_Ah': 0.0217, 'pause_h': np.float64(4.97)}, {'cycle_index': 17, 'delta_Ah': 0.0227, 'pause_h': np.float64(4.96)}, {'cycle_index': 22, 'delta_Ah': 0.1156, 'pause_h': np.float64(67.65)}, {'cycle_index': 30, 'delta_Ah': 0.0219, 'pause_h': np.float64(3.75)}, {'cycle_index': 33, 'delta_Ah': 0.0223, 'pause_h': np.float64(4.94)}, {'cycle_index': 39, 'delta_Ah': 0.0217, 'pause_h': np.float64(3.74)}, {'cycle_index': 43, 'delta_Ah': 0.0667, 'pause_h': np.float64(36.25)}, {'cycle_index': 46, 'delta_Ah': 0.0231, 'pause_h': np.float64(3.75)}, {'cycle_index': 48, 'delta_Ah': 0.0377, 'pause_h': np.float64(59.01)}, {'cycle_index': 49, 'delta_Ah': 0.0478, 'pause_h': np.float64(4.89)}, {'cycle_index': 57, 'delta_Ah': 0.0417, 'pause_h': np.float64(3.73)}, {'cycle_index': 59, 'delta_Ah': 0.0345, 'pause_h': np.float64(4.92)}, {'cycle_index': 62, 'delta_Ah': 0.041, 'pause_h': np.float64(3.72)}, {'cycle_index': 64, 'delta_Ah': 0.0417, 'pause_h': np.float64(4.91)}, {'cycle_index': 67, 'delta_Ah': 0.0549, 'pause_h': np.float64(3.71)}, {'cycle_index': 69, 'delta_Ah': 0.0372, 'pause_h': np.float64(17.79)}, {'cycle_index': 70, 'delta_Ah': 0.0212, 'pause_h': np.float64(4.92)}, {'cycle_index': 72, 'delta_Ah': 0.0334, 'pause_h': np.float64(3.72)}, {'cycle_index': 80, 'delta_Ah': 0.0227, 'pause_h': np.float64(4.89)}, {'cycle_index': 85, 'delta_Ah': 0.0243, 'pause_h': np.float64(4.89)}, {'cycle_index': 88, 'delta_Ah': 0.0516, 'pause_h': np.float64(3.69)}, {'cycle_index': 90, 'delta_Ah': 0.165, 'pause_h': np.float64(84.5)}, {'cycle_index': 93, 'delta_Ah': 0.0243, 'pause_h': np.float64(3.73)}, {'cycle_index': 97, 'delta_Ah': 0.0436, 'pause_h': np.float64(3.71)}]
- Uzun duraklamalar (>24 sa): [22, 43, 48, 90]; kayıt içi geri giden zaman: yok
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
