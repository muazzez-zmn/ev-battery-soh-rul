# Hata analizi bulguları (#18)

> Bu dosya otomatik üretilir. **Gözlem** = ölçülen değer. **Hipotez** = gözlemi açıklayan, henüz sınanmamış yorum.

## Gözlemler

- SOH · cross_domain_zero_shot__calce__to__nasa: en düşük makro MAE train_mean/common = 16.08 [%95 GA 12.45–20.18], 34 hücre.
- SOH · cross_domain_zero_shot__nasa__to__calce: en düşük makro MAE random_forest/extended = 17.01 [%95 GA 13.89–19.56], 13 hücre.
- SOH · in_domain__calce: en düşük makro MAE xgboost/common = 6.99 [%95 GA 5.32–8.77], 13 hücre.
- SOH · in_domain__nasa: en düşük makro MAE xgboost/common = 7.31 [%95 GA 4.96–9.95], 34 hücre.
- SOH: en iyi veri seti içi makro MAE ortalaması 7.15, veri setleri arası 16.55.
- RUL · cross_domain_zero_shot__calce__to__nasa: en düşük makro MAE slope_extrapolation/history = 31.52 [%95 GA 11.05–56.00], 10 hücre.
- RUL · cross_domain_zero_shot__nasa__to__calce: en düşük makro MAE ridge/history = 153.75 [%95 GA 99.93–201.85], 12 hücre.
- RUL · in_domain__calce: en düşük makro MAE random_forest/common = 94.77 [%95 GA 63.84–133.24], 12 hücre.
- RUL · in_domain__nasa: en düşük makro MAE random_forest/history = 14.27 [%95 GA 6.91–25.01], 14 hücre.
- RUL: en iyi veri seti içi makro MAE ortalaması 54.52, veri setleri arası 92.64.
- Referansa göre eşleştirilmiş farkın %95 aralığı tümüyle sıfırın altında olan (daha iyi) 32, üstünde olan (daha kötü) 10, belirsiz 14 karşılaştırma var.
- Alt grup tablosundaki 1442 satır 5'ten az hücreye dayanıyor; yorumlanmamalı.
- RUL permütasyon önemi (test sonrası, ortalama): age__cycles (+1.99), discharge_capacity_Ah__slope50 (+1.78), discharge_capacity_Ah__drop (+1.72)
- SOH permütasyon önemi (test sonrası, ortalama): age__cycles (+0.24), charge_time_s__rel (+0.07), temperature_max_C__delta (+0.00)

## Hipotezler

- Veri setleri arası hata artışı; kimya, hücre biçimi, sıcaklık, şarj/deşarj rejimi ve ölçüm düzeninin birlikte değişmesinin toplam etkisidir. Tek bir etkene atfedilemez (docs/eda.md, karışıklık tablosu).
- Göreli şarj süresi öznitelikleri, rejimden bağımsız bir yaşlanma göstergesi olarak tasarlandı. Hedefte kötü sonuç verirlerse bu, şarj protokolünün (CC-CV ile hızlı şarj) yaşlanma imzasını değiştirdiğine işaret edebilir.
- RUL'da kapasite geçmişi (history) özniteliklerinin üstünlüğü, ömrün çoğunlukla mevcut bozulma hızından tahmin edilebildiğini gösterir. Bu üstünlük, diz (knee) noktası olan hücrelerde azalabilir.
