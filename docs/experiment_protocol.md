# Deney Protokolü: Hücre Bazlı Ayrım ve Veri Erişim Kuralları

> Plan kimliği: PLAN-09 · İlgili issue: #9
> Kod: `src/splits.py` · Senaryolar: `configs/scenarios.yaml` · Protokol grupları: `configs/cell_groups.yaml`
> Sabit split dosyaları: `splits/v1/` · Testler: `tests/test_splits.py`

## 1. Temel kural: ayrım hücre düzeyindedir

Bir fiziksel hücrenin **bütün** döngüleri, pencereleri ve ölçümleri tek bir bölümde (train / validation / test) bulunur.

Rastgele satır veya döngü ayrımı ana sonuçlarda kullanılmaz. Aynı hücrenin komşu döngüleri neredeyse aynıdır; satır ayrımı modelin hücreyi "ezberlemesine" izin verir ve görülmemiş hücredeki başarıyı olduğundan iyi gösterir.

Hücreler veri setleri arasında tekil olarak `<dataset_id>/<cell_id>` anahtarıyla tanımlanır (ör. `nasa/B0005`).

## 2. Veri seti içi değerlendirme

| Hücre sayısı | Strateji | Dış katlama | İç doğrulama |
|---|---|---|---|
| ≤ 12 | Leave-one-cell-out | Her hücre bir kez test | Kalan hücrelerin %20'si (en az 1) |
| > 12 | Tabakalı hücre gruplu 5-fold | Her hücre tam bir kez test | Eğitim havuzunun %20'si |

- **Tabakalama:** Hücreler protokol gruplarına göre (`configs/cell_groups.yaml`: NASA'da 9 sıcaklık/yük grubu, CALCE'de 6 deşarj protokolü grubu) katlamalara dengeli dağıtılır. Böylece örneğin tüm 4 °C hücreleri tek bir test katlamasına düşmez. Bir grubun katlamalar arasındaki sayı farkı en fazla 1'dir (test edilir).
- **İç doğrulama:** Hiperparametre ve erken durdurma seçimi yalnız doğrulama hücreleriyle yapılır. Seçim dondurulduktan sonra son model train + validation ile yeniden eğitilebilir. Test hücreleri seçimde hiç görülmez.
- Raporlama: Her katlamanın test metrikleri ayrı ayrı kaydedilir. Hücre bazında ortalama ve güven aralığı #18'de hesaplanır.

> İsteğe bağlı ek analiz: **Leave-one-protocol-group-out** (bir protokol grubunun tamamını test etmek), veri seti içinde "görülmemiş protokole" genellemeyi ölçer. Ana sonuçlardan ayrı raporlanır.

## 3. Veri setleri arası senaryolar

Tümü sıfır uyarlamalıdır: hedef veri setinden **hiçbir** bilgi (etiket, girdi istatistiği, hücre sayısı) eğitime, ön işlemeye veya model seçimine girmez. Hedefle uyarlama #17'de ayrı raporlanır.

| Aile | Kaynak → Hedef | Amaç |
|---|---|---|
| **Ana dış test** (`cross_domain_zero_shot`) | NASA → MIT · CALCE → MIT · NASA + CALCE → MIT | MIT en büyük ve en homojen veri setidir; model ve hiperparametreler kaynakta **dondurulur** ve MIT'de tek seferlik değerlendirilir. |
| | NASA → CALCE · CALCE → NASA | Küçük veri setleri arasında aktarım |
| **MIT kaynak** (`cross_domain_mit_source`) | MIT → NASA · MIT → CALCE · NASA + MIT → CALCE · CALCE + MIT → NASA | Ayrı protokol ailesi olarak raporlanır; ana dış test sonuçlarıyla aynı tabloda sıralanmaz. |

- Kaynak birden fazlaysa doğrulama hücreleri **her kaynaktan** seçilir (en az 1).
- Test kümesi hedef veri setinin **tüm** hücreleridir.
- "Ana dış test" sonuçları yalnızca model seçimi tamamen kaynakta bittikten sonra açılır. MIT üzerinde birden fazla deneme yapıp en iyisini raporlamak yasaktır.

## 4. Ön işleme ve öznitelik seçimi

- İmputer, ölçekleyici ve öznitelik seçimi **model pipeline'ının içindedir** (`src/models/registry.py → make_preprocessor`). Bu yüzden `fit` yalnız eğitim hücrelerinde çağrılır; doğrulama ve test yalnız `transform` görür.
- Eksik değerler eğitim medyanıyla doldurulur ve `add_indicator=True` ile eksiklik maskesi ayrı girdi olarak korunur (#4'teki "bilinmeyeni tahmin etme" ilkesiyle uyumlu).
- Veri setleri arası senaryolarda hedefin girdileri de ölçekleyiciye girmez (transdüktif normalizasyon yok).
- `test_preprocessing_is_fit_on_training_cells_only`: test hücresine +1000 kaydırma eklendiğinde ölçekleyici ortalamasının değişmediğini doğrular.

## 5. Veri erişim koruyucusu

`DataAccessGuard`, bir katlamanın verisine rol bazlı erişim verir ve protokolü kodla zorunlu kılar:

| Çağrı | Ne zaman | Kural |
|---|---|---|
| `train(df)` | Her zaman | Yalnız eğitim hücreleri |
| `validation(df)` | `freeze` öncesi | Seçim dondurulduktan sonra çağrılırsa `ProtocolError` |
| `freeze(selection)` | Bir kez | Seçilen model ve hiperparametreleri kaydeder, özetini döndürür. İkinci çağrı hata verir. |
| `train_final(df)` | `freeze` sonrası | train + validation |
| `test(df)` | **Yalnız `freeze` sonrası** | Öncesinde `ProtocolError`. Böylece test etiketi model seçiminde kullanılamaz. |

Erişim sırası `guard.log` içinde tutulur ve deney kaydına (`run_info.json`) yazılır. Böylece her sonucun hangi sırayla üretildiği denetlenebilir.

## 6. Zaman ufku (pencereler)

Pencereler ve öznitelikler yalnız tahmin anına kadarki döngüleri içerir. Bu kural `src/targets.py → check_information_horizon` ile denetlenir (#8). T3'te yalnız ilk N döngü kullanılabilir.

## 7. Sabit split dosyaları ve sürümleme

```bash
python -m src.splits make    # splits/v1/*.json ve index.csv üretir
python -m src.splits check   # depodaki dosyaların yeniden üretilenle aynı olduğunu doğrular (testte de çalışır)
```

- Her JSON dosyası şunları içerir: senaryo adı, aile, kaynaklar, hedef, strateji, seed, katlamalar (train / validation / test hücre anahtarları), veri erişim kuralları ve `split_id` (içerik özeti).
- Deney kaydı (`run_info.json`) kullanılan `split_id`'yi tutar (#2).
- Seed ve senaryolar `configs/scenarios.yaml`'dadır. Split'ler deterministiktir: aynı girdiler her zaman aynı dosyaları üretir.
- Split'leri değiştirmek (ör. hücre dışlama) yeni bir sürüm (`splits/v2/`) gerektirir. Eski sürümle üretilmiş sonuçlar yeni sürümle karıştırılmaz.

### Mevcut durum (`splits/v1/index.csv`)

| Senaryo | Durum |
|---|---|
| `in_domain__nasa` (34 hücre, tabakalı 5-fold) | Hazır |
| `in_domain__calce` (15 hücre, tabakalı 5-fold) | Hazır |
| `cross_domain_zero_shot__nasa__to__calce` | Hazır |
| `cross_domain_zero_shot__calce__to__nasa` | Hazır |
| Severson'u içeren 8 senaryo | **Bekliyor:** Severson hücre kimlikleri (barkodlar) batch dosyalarının içinden okunacak (#7). Ardından `make` ile üretilecek. |

> Not: Split'ler tüm **beklenen** hücreleri içerir. Etiket veya kalite nedeniyle dışlanan hücreler (#8: sansürlü, `missing_reference`; #5–#7: kalite) split'ten çıkarılmaz, eğitim/değerlendirme anında filtrelenir. Böylece dışlama kararları split'leri değiştirmez ve kaç hücrenin hangi nedenle dışlandığı katlama bazında raporlanabilir.

## 8. Kabul kriterleri ve testler

| Kriter | Test |
|---|---|
| Train / validation / test hücre kesişimleri boş | `test_no_cell_overlap_in_any_committed_split`, `test_validate_rejects_overlap_and_target_leak` |
| Veri seti içinde her hücre tam bir kez test edilir | `test_in_domain_every_cell_tested_exactly_once` |
| Veri setleri arasında test = hedefin tamamı; kaynak ≠ hedef | `test_cross_domain_test_is_whole_target_and_sources_exclude_target` |
| Test etiketiyle model seçimi yapılamaz | `test_test_data_is_locked_until_selection_is_frozen` |
| Hedef dağılımı ön işlemeye sızmaz | `test_preprocessing_is_fit_on_training_cells_only` |
| Her deneyin sabit split dosyası var ve güncel | `test_committed_split_files_are_up_to_date`, `test_index_lists_ready_and_pending` |
| Tabakalama protokol gruplarını dengeler | `test_stratified_folds_spread_each_protocol_group` |

Kuralların testlerce gerçekten korunduğu bilinçli bozma ile doğrulanmıştır: kesişim kontrolü, test kilidi veya tabakalama bozulduğunda testler başarısız olur.
