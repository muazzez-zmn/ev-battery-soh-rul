# Hata analizi bulguları (#18)

> Bu dosya otomatik üretilir. **Gözlem** = ölçülen değer. **Hipotez** = gözlemi açıklayan, henüz sınanmamış yorum.

## Gözlemler

- SOH · cross_domain_mit_source__calce+severson__to__nasa: en düşük makro MAE train_mean/common = 22.22 [%95 GA 17.36–27.39], 34 hücre.
- SOH · cross_domain_mit_source__nasa+severson__to__calce: en düşük makro MAE train_mean/common = 14.20 [%95 GA 11.99–16.44], 13 hücre.
- SOH · cross_domain_mit_source__severson__to__calce: en düşük makro MAE xgboost/extended = 14.61 [%95 GA 12.42–16.82], 13 hücre.
- SOH · cross_domain_mit_source__severson__to__nasa: en düşük makro MAE train_mean/common = 23.31 [%95 GA 18.45–28.47], 34 hücre.
- SOH · cross_domain_zero_shot__calce+nasa__to__severson: en düşük makro MAE random_forest/extended = 16.52 [%95 GA 15.91–17.10], 124 hücre.
- SOH · cross_domain_zero_shot__calce__to__nasa: en düşük makro MAE train_mean/common = 16.08 [%95 GA 12.45–20.18], 34 hücre.
- SOH · cross_domain_zero_shot__calce__to__severson: en düşük makro MAE transformer/common = 3.85 [%95 GA 3.61–4.12], 124 hücre.
- SOH · cross_domain_zero_shot__nasa__to__calce: en düşük makro MAE random_forest/extended = 17.01 [%95 GA 13.89–19.56], 13 hücre.
- SOH · cross_domain_zero_shot__nasa__to__severson: en düşük makro MAE random_forest/extended = 20.08 [%95 GA 19.59–20.55], 124 hücre.
- SOH · in_domain__calce: en düşük makro MAE xgboost/common = 6.99 [%95 GA 5.32–8.77], 13 hücre.
- SOH · in_domain__nasa: en düşük makro MAE xgboost/common = 7.31 [%95 GA 4.96–9.95], 34 hücre.
- SOH · in_domain__severson: en düşük makro MAE random_forest/extended = 0.81 [%95 GA 0.72–0.92], 124 hücre.
- SOH: en iyi veri seti içi makro MAE ortalaması 5.04, veri setleri arası 16.43.
- RUL · cross_domain_mit_source__calce+severson__to__nasa: en düşük makro MAE slope_extrapolation/history = 31.52 [%95 GA 11.05–56.00], 10 hücre.
- RUL · cross_domain_mit_source__nasa+severson__to__calce: en düşük makro MAE random_forest/history = 113.24 [%95 GA 76.95–146.10], 12 hücre.
- RUL · cross_domain_mit_source__severson__to__calce: en düşük makro MAE xgboost/history = 106.47 [%95 GA 84.78–127.15], 12 hücre.
- RUL · cross_domain_mit_source__severson__to__nasa: en düşük makro MAE slope_extrapolation/history = 31.52 [%95 GA 11.05–56.00], 10 hücre.
- RUL · cross_domain_zero_shot__calce+nasa__to__severson: en düşük makro MAE xgboost/history = 71.75 [%95 GA 65.24–80.37], 43 hücre.
- RUL · cross_domain_zero_shot__calce__to__nasa: en düşük makro MAE slope_extrapolation/history = 31.52 [%95 GA 11.05–56.00], 10 hücre.
- RUL · cross_domain_zero_shot__calce__to__severson: en düşük makro MAE xgboost/history = 76.64 [%95 GA 61.15–97.72], 43 hücre.
- RUL · cross_domain_zero_shot__nasa__to__calce: en düşük makro MAE ridge/history = 153.75 [%95 GA 99.93–201.85], 12 hücre.
- RUL · cross_domain_zero_shot__nasa__to__severson: en düşük makro MAE ridge/history = 151.43 [%95 GA 141.03–160.62], 43 hücre.
- RUL · in_domain__calce: en düşük makro MAE random_forest/common = 94.77 [%95 GA 63.84–133.24], 12 hücre.
- RUL · in_domain__nasa: en düşük makro MAE random_forest/history = 14.27 [%95 GA 6.91–25.01], 14 hücre.
- RUL · in_domain__severson: en düşük makro MAE random_forest/history = 25.63 [%95 GA 19.35–33.26], 43 hücre.
- RUL: en iyi veri seti içi makro MAE ortalaması 44.89, veri setleri arası 85.32.
- Referansa göre eşleştirilmiş farkın %95 aralığı tümüyle sıfırın altında olan (daha iyi) 86, üstünde olan (daha kötü) 27, belirsiz 27 karşılaştırma var.
- Alt grup tablosundaki 6156 satır 5'ten az hücreye dayanıyor; yorumlanmamalı.
- RUL permütasyon önemi (test sonrası, ortalama): discharge_capacity_Ah__soh (+13.85), discharge_capacity_Ah__slope50 (+8.38), discharge_capacity_Ah__soh_lag1 (+7.36)
- SOH permütasyon önemi (test sonrası, ortalama): age__cycles (+0.09), charge_time_s__rel (+0.01), resistance_eis_rct__rel (+0.00)

## Hipotezler

- Veri setleri arası hata artışı; kimya, hücre biçimi, sıcaklık, şarj/deşarj rejimi ve ölçüm düzeninin birlikte değişmesinin toplam etkisidir. Tek bir etkene atfedilemez (docs/eda.md, karışıklık tablosu).
- Göreli şarj süresi öznitelikleri, rejimden bağımsız bir yaşlanma göstergesi olarak tasarlandı. Hedefte kötü sonuç verirlerse bu, şarj protokolünün (CC-CV ile hızlı şarj) yaşlanma imzasını değiştirdiğine işaret edebilir.
- RUL'da kapasite geçmişi (history) özniteliklerinin üstünlüğü, ömrün çoğunlukla mevcut bozulma hızından tahmin edilebildiğini gösterir. Bu üstünlük, diz (knee) noktası olan hücrelerde azalabilir.
