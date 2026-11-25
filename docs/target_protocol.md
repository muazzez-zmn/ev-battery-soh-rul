# Hedef Protokolü: SOH, EOL, RUL ve Sansürleme

> Plan kimliği: PLAN-08 · İlgili issue: #8
> Kod: `src/targets.py` · Yapılandırma: `configs/targets.yaml` · Testler: `tests/test_targets.py`
> Bu protokol deney öncesi sabitlenmiştir. Test sonuçlarına bakılarak değiştirilmez; değişiklik gerekirse yeni bir sürüm olarak kaydedilir ve eski sonuçlarla ayrı raporlanır.

## 1. Etiket döngüsü (sayma birimi)

Tüm hedefler **geçerli etiket döngüsü** `n` üzerinden tanımlanır. Hücrenin `cycles` tablosundaki (bkz. `docs/data_dictionary.md`) döngülerinden yalnızca şu koşulları sağlayanlar 1'den başlayarak sayılır:

- `discharge_capacity_Ah` dolu,
- `cycle_type` ∈ {`cycle`, `discharge`},
- `quality_flag` şu bayraklardan hiçbirini taşımıyor: `MISSING_MEASUREMENT`, `DUPLICATE`, `NON_AGING`, `PARTIAL_CYCLE`.

Kalibrasyon, karakterizasyon, kopya ve kısmi döngüler sayılmaz, ama silinmez; `cycle_index` ile izlenmeye devam eder. `CAPACITY_OUTLIER` döngüleri sayılır, ancak kalıcılık kuralı (Bölüm 3) tek bir aykırı döngünün EOL'ü tetiklemesini engeller.

> Gerekçe: Veri setlerinde döngü numaralandırması farklıdır (NASA'da şarj/deşarj/EIS ayrı kayıtlar, CALCE'de dosyalara bölünmüş döngüler, Severson'da batch'ler arası devam eden testler). Ortak ve açık bir sayma birimi olmadan RUL değerleri veri setleri arasında karşılaştırılamaz.

## 2. SOH

```
SOH(n) = 100 × Q(n) / Q_ref        [%]
```

`Q(n)`, `n`. geçerli döngünün deşarj kapasitesidir.

| `Q_ref` yöntemi | Tanım | Kullanım |
|---|---|---|
| `nominal` | Hücrenin nominal kapasitesi (`cells.nominal_capacity_Ah`): NASA 2,0 Ah · CALCE CS2 1,1 Ah · Severson 1,1 Ah | **Ana protokol** |
| `early_reference` | İlk 5 geçerli döngünün deşarj kapasitesi medyanı. 3'ten az geçerli döngü varsa `Q_ref` **eksik** sayılır ve hücre `missing_reference` gerekçesiyle dışlanır (tahmin edilmez). | Duyarlılık analizi |

Ana protokolde `nominal` seçilmesinin nedenleri:
- Tüm veri setlerinde aynı fiziksel anlamı taşır: "üreticinin söz verdiği kapasitenin yüzdesi".
- Hücrenin kendi ilk ölçümüne bağlı olmadığı için ilk döngülerdeki gürültü ve formasyon etkisi etikete taşınmaz.
- Severson'un EOL tanımıyla (1,1 Ah'nin %80'i = 0,88 Ah) birebir örtüşür.

Sonucu: Bazı hücreler SOH < 100 ile başlayabilir. Örneğin NASA hücrelerinin ilk kapasitesi nominal 2 Ah'nin altındaysa başlangıç SOH'u %100'ün altında olur; gerçek değerler #5'te ölçülecek. Bu bir hata değildir ve keşifsel analizde (#10) raporlanır.

### 2.1 Olanaksız ölçümler

Gerçek veride bazı döngülerin kapasitesi fiziksel olarak mümkün değildir. Gerçek veri çalıştırmasında görülen örnekler:
- NASA: nominalin %2–6'sı (yarıda kesilmiş deşarj) ve %120–130'u (kayıt hatası).
- CALCE: birden çok döngünün tek `Cycle_Index` altında birleşmesi. Bu durum adaptörde düzeltilir.

Bu tür döngüler etiketlenmez; geçerli döngü sırasına ve özniteliklere de girmez. Sayıları `cell_labels.n_implausible` sütununda raporlanır.

| Kural | Değer | Gerekçe |
|---|---|---|
| Alt sınır | SOH < %5 | Kapasite ölçümü değil, başında kesilmiş deşarjdır |
| Üst sınır | SOH > %115 | Hücre nominalinin %15 üstünü veremez. Bu değer birleşmiş döngü ya da kayıt hatasıdır |
| Tek döngülük sıçrama | İki komşusundan da aynı yönde 15 yüzde puandan fazla ayrılan, komşuları ise birbirine yakın olan döngü | Ölçüm hatasıdır. Kalıcı düşüş (diz noktası) ve dinlenme sonrası birkaç puanlık toparlanma bu tanıma girmez |

Kurallar hücreden bağımsızdır, sabit eşiklerle uygulanır ve hedeften öğrenilmez. Eşikler `TargetConfig` içindedir: `soh_min_pct`, `soh_max_pct`, `spike_tol_pct`.

## 3. EOL: kalıcı ilk geçiş kuralı

**Ana ortak eşik: SOH < %80** (kesin küçük; tam %80,0 eşik altı sayılmaz).

```
EOL döngüsü n_EOL = SOH(n) < eşik olan ve sonraki (kalıcılık − 1) geçerli döngüde de
                    eşik altında kalınan ilk n.          (kalıcılık = 3)
```

- **Toparlanma:** Li-iyon hücrelerde dinlenme veya testin yeniden başlatılması sonrası kapasite geçici olarak toparlanabilir (Severson batch notlarında da belirtiliyor). Tek döngülük bir düşüş EOL sayılmaz. Bkz. `test_capacity_recovery_does_not_trigger_eol`.
- **Test sonunda geçiş:** Test, kalıcılık penceresi dolmadan bitmişse ve kalan **tüm** geçerli döngüler eşik altındaysa geçiş kabul edilir ve `eol_at_end_of_test = True` olarak işaretlenir. Bu durum özellikle NASA'da önemlidir: birçok hücre tam da %20 kayıpta (1,6 Ah = nominalin %80'i) durdurulmuştur. Bu hücrelerin sonuçları ayrıca raporlanır.
- **Kaynak eşikleri:** Kaynakların özgün eşikleri (NASA %70 = 1,4 Ah; Severson %80) ana sonuçlara karıştırılmaz. Bunlar `configs/targets.yaml → sensitivity.source_original` altında **ayrı bir deney** olarak tutulur.

## 4. RUL

```
RUL(n) = n_EOL − n      yalnız EOL gözlendiyse ve n < n_EOL ise     [geçerli döngü]
```

- `n ≥ n_EOL` için RUL tanımsızdır (`NaN`). EOL sonrası döngüler RUL eğitimine girmez.
- Birim **geçerli döngü sayısıdır**. Takvim süresi veya eşdeğer tam döngü kullanılmaz.

## 5. Sansürleme

| Durum | İşaret | Ana regresyon | Not |
|---|---|---|---|
| EOL gözlendi | `eol_observed = True` | Dahil | |
| EOL test sonunda gözlendi | `eol_at_end_of_test = True` | Dahil, ayrıca raporlanır | |
| Eşiğe ulaşmadan test bitti | `censored = True` | **Dışlanır** (RUL ve toplam ömür) | **Son kayıt EOL sayılmaz.** Yalnız `rul_lower_bound = n_son − n` verilir. |
| `Q_ref` hesaplanamadı | `exclusion_reason = missing_reference` | Dışlanır | |
| Geçerli döngü yok | `exclusion_reason = no_valid_cycles` | Dışlanır | |

- Sansürlü hücreler **SOH görevinde (T1) kullanılmaya devam eder**, çünkü SOH etiketi her döngüde gözlenir.
- Dışlanan hücre sayıları `exclusion_summary()` ile veri seti bazında raporlanır (bkz. #3 envanteri, "analizde kullanılabilir" sütunu).
- Sansürlü verinin survival modelleriyle (ör. Cox, Weibull AFT) kullanılması **isteğe bağlıdır** ve ana kapsam dışındadır.

Kaynak notlarından beklenen sansür durumu (gerçek değerler adaptörler #5–#7 sonrası hesaplanacak):

| Veri seti | Beklenti |
|---|---|
| NASA B0049–B0052 | Yazılım çökmesiyle durdu → büyük olasılıkla sansürlü |
| NASA B0025–B0032 | Durdurma ölçütü belirtilmemiş → veriden belirlenecek |
| NASA %20 kayıpta durdurulanlar | EOL test sonunda (`eol_at_end_of_test`) |
| Severson | 2017-05-12'de 5, 2018-04-12'de 2 kanal %80'den önce durduruldu → sansürlü adayı |

## 6. Görevler, tahmin anı ve bilgi ufku

| Görev | Tahmin anı | Kullanılabilecek bilgi | Hedef | Örnek kümesi |
|---|---|---|---|---|
| **T1** SOH kestirimi | Her geçerli döngü `n` | `n` ve öncesindeki döngülerin gerilim/akım/sıcaklık/süre öznitelikleri; **kapasite ve türevleri hariç** | `soh_pct(n)` | Tüm hücreler (sansürlüler dahil) |
| **T2** Çevrimiçi RUL | Her geçerli döngü `n < n_EOL` | `1…n` döngülerinden türetilen her şey (kapasite geçmişi dahil) | `rul_cycles(n)` | Yalnız EOL gözlenen hücreler |
| **T3** Erken toplam ömür | `n = N` (varsayılan 100) | Yalnız `1…N` döngüleri | `eol_cycle` | Yalnız EOL gözlenen ve `n_EOL > N` olan hücreler |

T2 ve T3 ayrı görevlerdir ve sonuçları birbiriyle karşılaştırılmaz. T3 bir kez, sabit bir anda yapılır. T2 her döngüde güncellenir ve tahmin anına kadar gözlenen kapasite düşüşünü kullanabilir.

## 7. Sızıntı kontrol listesi

`src/targets.py` içinde kodlanmıştır. Her deney (#13–#16) bu kontrollerden geçmeden sonuç üretmez.

| # | Kontrol | Fonksiyon |
|---|---|---|
| 1 | **T1'de kapasite yasak:** `discharge_capacity_Ah`, `charge_capacity_Ah` (kulomb verimi ≈ 1 olduğundan Q'nun kopyası), `discharge_time_s` (sabit akımda `Q = I·t` ile tam deşarj integralini yeniden üretir) ve bunlardan türetilen tüm öznitelikler (`<kaynak>__<dönüşüm>`) | `check_feature_leakage(..., "soh")` |
| 2 | Etiket sütunları (`soh_pct`, `rul_cycles`, `eol_cycle`, `q_ref_Ah`, …) hiçbir görevde girdi olamaz | `check_feature_leakage` |
| 3 | Öznitelikler tahmin anından sonraki döngüleri kullanamaz; T3'te `N`'den sonrası yasak | `check_information_horizon` |
| 4 | Etiketler öznitelik tablolarından ayrı dosyalarda tutulur (`data/processed/labels/`) ve hücre/döngü anahtarıyla birleştirilir | `write_labels`, `leakage_checklist` |
| 5 | `Q_ref` ve EOL eşiği test verisine bakılarak seçilmez; bu dosyada ve `configs/targets.yaml`'da sabittir | Bu belge |
| 6 | Hücre bazlı ayrım ve ön işlemenin yalnız eğitim verisine fit edilmesi | #9 |

> T1'de **önceki** döngülerin kapasitesi de yasaktır. SOH döngüden döngüye çok yavaş değiştiği için `Q(n−1)` kullanmak, kestirim problemini önemsiz bir ileri taşımaya çevirir ve modelin gerilim/sıcaklık sinyallerinden ne öğrendiğini ölçmeyi imkânsızlaştırır.

## 8. Çıktılar

`write_labels()` şu dosyaları yazar:

| Dosya | Satır | Sütunlar |
|---|---|---|
| `cell_labels.csv` | Hücre | `q_ref_method`, `q_ref_Ah`, `eol_threshold_pct`, `n_valid_cycles`, `eol_cycle`, `eol_observed`, `eol_at_end_of_test`, `censored`, `last_valid_cycle`, `exclusion_reason` |
| `cycle_labels.csv` | Geçerli döngü | `cycle_index`, `label_cycle`, `soh_pct`, `rul_cycles`, `rul_lower_bound`, `censored` |
| `target_config.yaml` | — | Etiketlerin üretildiği yapılandırma |

## 9. Testlerle güvence altına alınan durumlar

| Durum | Test |
|---|---|
| Basit eşik geçişi ve RUL değerleri | `test_simple_threshold_crossing_and_rul` |
| Tam %80,0 eşik altı sayılmaz | `test_exactly_at_threshold_is_not_below` |
| Kapasite toparlanması sahte EOL üretmez | `test_capacity_recovery_does_not_trigger_eol` |
| Test sonunda geçiş işaretlenir | `test_crossing_at_end_of_test_is_flagged` |
| Sansürlü hücrede son kayıt EOL sayılmaz, RUL yok | `test_right_censored_cell_has_no_rul_and_last_record_is_not_eol` |
| Eksik referans doldurulmaz | `test_missing_reference_is_not_imputed` |
| Kalibrasyon ve eksik döngüler sayılmaz | `test_non_aging_and_missing_cycles_are_not_counted` |
| Severson eşiği 0,88 Ah | `test_severson_style_threshold_is_0p88_Ah` |
| Olanaksız kapasiteler etiketlenmez | `test_implausible_capacities_are_not_labelled` |
| Diz noktası ve küçük toparlanma korunur | `test_knee_and_small_recovery_are_kept` |
| Sızıntı kuralları | `test_soh_task_rejects_*`, `test_label_columns_*`, `test_information_horizon`, `test_leakage_checklist_*` |

Kuralların testlerce gerçekten korunduğu bilinçli bozma (mutasyon) ile doğrulanmıştır: eşik `<=` yapıldığında, kalıcılık kaldırıldığında, RUL sınırı kaydırıldığında veya `discharge_time_s` yasak listeden çıkarıldığında ilgili testler başarısız olur.
