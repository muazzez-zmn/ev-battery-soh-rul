# Veri Sözlüğü

> Bu dosya `src/data/schema.py` içinden üretilir (şema sürümü 1.0.0). Elle düzenlemeyin:
> `python -m src.data.schema > docs/data_dictionary.md`

Birim sözleşmesi: kapasite **Ah**, gerilim **V**, akım **A** (şarj +, deşarj −), süre **s**,
sıcaklık **°C** (`degC`), direnç **Ω** (`Ohm`), frekans **Hz**. Bilinmeyen değerler **null** bırakılır;
`-999`, `"unknown"` gibi sentinel değerler doğrulayıcı tarafından reddedilir.

## `cells`

Fiziksel hücre başına bir satır.

Birincil anahtar: `dataset_id, cell_id`

| Sütun | Tip | Birim | Null | Kısıt | Açıklama |
|---|---|---|---|---|---|
| `dataset_id` | string |  | hayır | `nasa` / `calce` / `severson` / `synthetic` | Veri seti kimliği |
| `cell_id` | string |  | hayır |  | Veri seti içinde tekil fiziksel hücre kimliği (ör. B0005, CS2_35, barkod) |
| `chemistry` | string |  | evet | `LCO` / `LFP` / `NMC` / `NCA` / `LMO` | Katot kimyası; kaynak belirtmiyorsa null (tahmin edilmez) |
| `nominal_capacity_Ah` | float | Ah | hayır | [0.01, 500] | Üretici / kaynak nominal kapasitesi |
| `form_factor` | string |  | evet | `cylindrical_18650` / `prismatic` / `pouch` / `coin` | Hücre biçimi |
| `manufacturer_model` | string |  | evet |  | Üretici ve model (biliniyorsa) |
| `batch_id` | string |  | evet |  | Deney grubu / batch / alt arşiv |
| `protocol` | string |  | hayır |  | Çevrim protokolünün kısa, makinece gruplanabilir tanımı (ör. 'cc_discharge_1C') |
| `ambient_temperature_C` | float | degC | evet | [-40, 80] | Hedef ortam sıcaklığı; değişken veya bilinmiyorsa null |
| `source_files` | string |  | hayır |  | Kaynak dosya(lar), ';' ile ayrılmış (data_manifest.csv file_id değerleri) |
| `notes` | string |  | evet |  | Serbest metin notlar |

## `cycles`

Hücre × döngü başına bir satır. Kapasite etiketleri bu tablodan türetilir.

Birincil anahtar: `dataset_id, cell_id, cycle_index`

| Sütun | Tip | Birim | Null | Kısıt | Açıklama |
|---|---|---|---|---|---|
| `dataset_id` | string |  | hayır | `nasa` / `calce` / `severson` / `synthetic` | Veri seti kimliği |
| `cell_id` | string |  | hayır |  | Veri seti içinde tekil fiziksel hücre kimliği (ör. B0005, CS2_35, barkod) |
| `cycle_index` | int |  | hayır | [1, ] | Hücre içinde 1'den başlayan, kesintisiz artan döngü sırası (ortak şemanın sırası) |
| `source_cycle_id` | string |  | hayır |  | Kaynaktaki döngü kimliği veya konumu (izlenebilirlik için) |
| `cycle_type` | string |  | hayır | `cycle` / `charge` / `discharge` / `impedance` / `reference` | Döngü türü |
| `start_time_utc` | datetime |  | evet |  | Döngünün başladığı ölçüm zamanı (UTC); kaynakta yoksa null |
| `test_time_s` | float | s | evet | [0, ] | Testin başından itibaren döngü başlangıcı |
| `charge_capacity_Ah` | float | Ah | evet | [0, 500] | Döngüdeki şarj kapasitesi |
| `discharge_capacity_Ah` | float | Ah | evet | [0, 500] | Döngüdeki deşarj kapasitesi |
| `charge_time_s` | float | s | evet | [0, ] | Şarj süresi |
| `discharge_time_s` | float | s | evet | [0, ] | Deşarj süresi |
| `discharge_current_A` | float | A | evet | [-500, 0] | Deşarjın temsilî (medyan) akımı; işaret kuralı gereği ≤ 0 |
| `temperature_mean_C` | float | degC | evet | [-40, 100] | Döngü boyunca ortalama hücre sıcaklığı |
| `temperature_max_C` | float | degC | evet | [-40, 100] | Döngü boyunca en yüksek hücre sıcaklığı |
| `ambient_temperature_C` | float | degC | evet | [-40, 80] | Döngü sırasındaki ortam sıcaklığı (değişken protokoller için) |
| `quality_flag` | int |  | hayır | [0, 255] | QualityFlag bit maskesi; 0 = sorun yok |

- Kapasite (charge/discharge_capacity_Ah) SOH etiketinin kaynağıdır; model girdisi olarak kullanılmaz (#8, #11).
- cycle_index ortak şemanın sırasıdır; kaynakta atlanan veya birleştirilen döngüler source_cycle_id ile izlenir.

## `timeseries`

Döngü içi ölçüm örnekleri.

Birincil anahtar: `dataset_id, cell_id, cycle_index, sample_index`

| Sütun | Tip | Birim | Null | Kısıt | Açıklama |
|---|---|---|---|---|---|
| `dataset_id` | string |  | hayır | `nasa` / `calce` / `severson` / `synthetic` | Veri seti kimliği |
| `cell_id` | string |  | hayır |  | Veri seti içinde tekil fiziksel hücre kimliği (ör. B0005, CS2_35, barkod) |
| `cycle_index` | int |  | hayır | [1, ] | Hücre içinde 1'den başlayan, kesintisiz artan döngü sırası (ortak şemanın sırası) |
| `sample_index` | int |  | hayır | [0, ] | Döngü içinde 0'dan başlayan örnek sırası |
| `elapsed_time_s` | float | s | hayır | [0, ] | Döngü başından geçen süre; döngü içinde azalmaz |
| `voltage_V` | float | V | hayır | [0, 5.0] | Hücre uç gerilimi |
| `current_A` | float | A | hayır | [-500, 500] | Hücre akımı. İşaret kuralı: şarj > 0, deşarj < 0, dinlenme ≈ 0 |
| `temperature_C` | float | degC | evet | [-40, 100] | Hücre yüzey sıcaklığı; ölçülmediyse null |
| `step_type` | string |  | hayır | `charge` / `discharge` / `rest` / `other` | Adım türü (akım işaretinden veya kaynak adım bilgisinden) |
| `charge_capacity_Ah` | float | Ah | evet | [0, 500] | Döngü içi birikimli şarj kapasitesi |
| `discharge_capacity_Ah` | float | Ah | evet | [0, 500] | Döngü içi birikimli deşarj kapasitesi |

- Akım işaret kuralı: şarj pozitif, deşarj negatif. Kaynak tersini kullanıyorsa adaptör units.normalize_current_sign ile çevirir.
- step_type = 'charge' satırlarında akım ≥ −tolerans, 'discharge' satırlarında ≤ +tolerans olmalıdır.

## `resistance`

İç direnç ölçümleri; her ölçüm yöntemi ayrı satırdır ve birbirinin yerine kullanılmaz.

Birincil anahtar: `dataset_id, cell_id, cycle_index, method, measurement_id`

| Sütun | Tip | Birim | Null | Kısıt | Açıklama |
|---|---|---|---|---|---|
| `dataset_id` | string |  | hayır | `nasa` / `calce` / `severson` / `synthetic` | Veri seti kimliği |
| `cell_id` | string |  | hayır |  | Veri seti içinde tekil fiziksel hücre kimliği (ör. B0005, CS2_35, barkod) |
| `cycle_index` | int |  | hayır | [1, ] | Ölçümün ait olduğu / hemen öncesindeki döngü (cycles.cycle_index) |
| `measurement_id` | int |  | hayır | [0, ] | Aynı döngü ve yöntem için ölçüm sırası |
| `method` | string |  | hayır | `dc_pulse` / `dc_ir_tester` / `eis_re` / `eis_rct` / `eis_z_at_freq` | Ölçüm yöntemi |
| `value_Ohm` | float | Ohm | hayır | [0, 10] | Direnç değeri |
| `frequency_Hz` | float | Hz | evet | [0, ] | Yalnız eis_z_at_freq için ölçüm frekansı |
| `soc_pct` | float | % | evet | [0, 100] | Ölçümün yapıldığı yaklaşık SOC; bilinmiyorsa null |
| `pulse_width_s` | float | s | evet | [0, ] | DC darbe genişliği (yalnız dc_pulse) |
| `measured_at_utc` | datetime |  | evet |  | Ölçüm zamanı |

- Severson iç direnci dc_pulse; NASA Re/Rct ise EIS model parametreleridir (eis_re, eis_rct). Bunlar aynı öznitelik sütununda birleştirilmez.

## Kalite bayrakları (`cycles.quality_flag`)

| Bit | Ad | Anlam |
|---|---|---|
| 1 | `MISSING_MEASUREMENT` | Döngüde beklenen bir ölçüm (ör. kapasite) eksik |
| 2 | `CAPACITY_OUTLIER` | Kapasite komşu döngülerle tutarsız |
| 4 | `PARTIAL_CYCLE` | Tam şarj/deşarj değil (kısmi SOC aralığı, erken kesilme) |
| 8 | `DUPLICATE` | Başka bir kaynak kaydının kopyası |
| 16 | `NON_AGING` | Kalibrasyon, karakterizasyon veya referans döngüsü |
| 32 | `TIME_DISCONTINUITY` | Zaman sıçraması, sıfırlanma veya uzun duraklama |
| 64 | `RESUMED` | Testin durdurulup yeniden başlatıldığı ilk döngü |
| 128 | `SOURCE_ANNOTATED` | Kaynak tarafından hatalı/şüpheli olarak işaretlenmiş |
