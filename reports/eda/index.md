# Keşifsel analiz (#10)

Etikete dayalı tüm tablolar ve grafikler yalnız senaryonun **kaynak eğitim + doğrulama** hücrelerinden üretilir; test hücreleri kapalıdır. Kapsam tabloları etiketsizdir. Yöntem: `docs/eda.md`.

## Kapsam (etiketsiz)

- [coverage.md](coverage/coverage.md), [coverage.png](coverage/coverage.png)
- [confounding.md](coverage/confounding.md) — kimya, biçim, sıcaklık ve rejimlerin veri setiyle birlikte değişimi
- [adapter_exclusions.md](coverage/adapter_exclusions.md) — adaptör katmanındaki dışlamalar ve gerekçeleri

### Karışıklık özeti

| factor | nasa | calce | verdict |
|---|---|---|---|
| Katot kimyası | bilinmiyor | LCO | bazı veri setlerinde bilinmiyor; karşılaştırılamaz |
| Hücre biçimi | cylindrical_18650 | prismatic | veri seti içinde sabit, veri setleri arasında farklı → veri setiyle tamamen karışık |
| Nominal kapasite (Ah) | 2 | 1.1 | veri seti içinde sabit, veri setleri arasında farklı → veri setiyle tamamen karışık |
| Üretici / model | bilinmiyor | bilinmiyor | bazı veri setlerinde bilinmiyor; karşılaştırılamaz |
| Ortam sıcaklığı (°C) | 24;4;43 | bilinmiyor | bazı veri setlerinde bilinmiyor; karşılaştırılamaz |
| Şarj rejimi | belirtilmemiş;charge_cc_1.5A_to_4.2V_cv_to_20mA | charge_cc_0.5C_to_4.2V_cv_to_0.05A | yalnız nasa içinde değişiyor → kısmen ayrıştırılabilir |
| Deşarj rejimi | discharge_cc_2A_to_2.2V;discharge_cc_2A_to_2.5V;discharge_cc_2A_to_2.7V;inferred:discharge_1.0A_min_1.749V;inferred:discharge_1.0A_min_1.9641V;inferred:discharge_1.0A_min_2.0028V;inferred:discharge_1.0A_min_2.1449V;inferred:discharge_1.0A_min_2.4193V;inferred:discharge_1.0A_min_2.4655V;inferred:discharge_1.0A_min_2.6767V;inferred:discharge_2.0A_min_0.1927V;inferred:discharge_2.0A_min_0.2268V;inferred:discharge_2.0A_min_1.9334V;inferred:discharge_2.0A_min_1.9714V;inferred:discharge_2.0A_min_1.9973V;inferred:discharge_2.0A_min_2.1589V;inferred:discharge_2.0A_min_2.2201V;inferred:discharge_2.0A_min_2.4477V;inferred:discharge_2.0A_min_2.4694V;inferred:discharge_2.0A_min_2.4794V;inferred:discharge_2.0A_min_2.5306V;inferred:discharge_2.0A_min_2.6025V;inferred:discharge_2.0A_min_2.6803V;inferred:discharge_4.0A_min_0.9861V;inferred:discharge_4.0A_min_1.6704V;inferred:discharge_4.0A_min_1.7506V;inferred:discharge_4.0A_min_1.7731V;inferred:discharge_4.0A_min_1.8V;inferred:discharge_4.0A_min_1.9167V;inferred:discharge_4.0A_min_1.9435V;inferred:discharge_4.0A_min_2.3048V;inferred:discharge_4.0A_min_2.3783V;inferred:discharge_4.0A_min_2.6028V | cc_0p5C:discharge_cc_0.5C_to_2.7V;cc_1C:discharge_cc_1C_to_2.7V;multi_rate:discharge_multi_level_0.11-2.2A;partial_high_soc:discharge_partial_4.2-3.77V_0.55A;partial_low_soc:discharge_partial_3.77-2.7V_0.55A;random_cutoff:discharge_cc_0.55A_random_cutoff | her veri setinde değişiyor → veri seti içinde incelenebilir |

## Senaryolar

- **cross_domain_zero_shot__nasa__to__calce**: [özet](cross_domain_zero_shot__nasa__to__calce/summary.md) · [kalite](cross_domain_zero_shot__nasa__to__calce/quality.md) · [hücre kalitesi](cross_domain_zero_shot__nasa__to__calce/cell_quality.md) · [dışlamalar](cross_domain_zero_shot__nasa__to__calce/exclusions.md) · [kararlar](cross_domain_zero_shot__nasa__to__calce/decisions.md)
- **cross_domain_zero_shot__calce__to__nasa**: [özet](cross_domain_zero_shot__calce__to__nasa/summary.md) · [kalite](cross_domain_zero_shot__calce__to__nasa/quality.md) · [hücre kalitesi](cross_domain_zero_shot__calce__to__nasa/cell_quality.md) · [dışlamalar](cross_domain_zero_shot__calce__to__nasa/exclusions.md) · [kararlar](cross_domain_zero_shot__calce__to__nasa/decisions.md)
