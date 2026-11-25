# Karar kaydı — cross_domain_zero_shot__calce__to__nasa

- Split: `cross_domain_zero_shot__calce__to__nasa` (`e01554c6fa43d54d`), fold 0; kaynak: calce; hedef: nasa
- Oluşturma (UTC): 2026-11-25T12:28:06Z; `configs/eda.yaml` özeti: `c9725a0d711d8823`
- Erişim günlüğü: train, validation, train, validation, train, validation. **Test rolü açılmadı; hedef veri setinin etiketleri okunmadı.**
- Kullanılan hücreler: {'train': 10, 'validation': 3}
- Dışlama politikası: `report_only` — EDA hiçbir hücreyi dışlamaz.
- Kalite eşikleri (önceden belirlenmiş): min_valid_cycles=20, max_missing_capacity_frac=0.1, max_flagged_cycle_frac=0.2, sampling_gap_factor=10.0

| Kimlik | Tarih | Karar | Gerekçe | Dayanak |
|---|---|---|---|---|
| EDA-001 | 2026-11-24 | EDA aşamasında hiçbir hücre dışlanmaz; eşik ihlalleri uyarı olarak raporlanır. | İyi sonuç için hücre eleme yapılmaması (#10); dışlamalar önceden yazılmış kurallarla yapılır. | documentation |
| EDA-002 | 2026-11-24 | Kapasite (charge/discharge_capacity_Ah) yalnız etiket kaynağıdır; kapsam tablolarında kullanılmaz. | Hedef sızıntısını önlemek (#8, #11). | documentation |
| EDA-003 | 2026-11-24 | Kimya, biçim, sıcaklık ve şarj/deşarj rejimi veri setiyle birlikte değiştiği için veri setleri arası farklar tek bir etkene atfedilmez. | Karışıklık tablosu (coverage/confounding.md) bu etkenlerin veri seti kimliğinden ayrıştırılamadığını gösterir. | metadata |

> Split'te olup yüklenen veride bulunmayan hücreler: ['calce/CS2_21', 'calce/CS2_8']
