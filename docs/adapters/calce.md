# CALCE CS2 adaptörü (#6)

`src/data/adapters/calce.py`, CALCE CS2 arşivlerini ortak şemaya (#4) çevirir.

- **Arşivler:** `data/raw/calce/<HÜCRE>.zip`. Açılmış klasör (`data/raw/calce/<HÜCRE>/`) da okunur.
- **Hücre bilgisi:**
  - Kimya kaynakta belirtilen LiCoO₂ olarak `LCO` kaydedilir.
  - Nominal kapasite 1,1 Ah, biçim prizmatik.
  - Bu bilgilerden NASA hücreleri hakkında çıkarım yapılmaz.

## Hücre seçimi ve protokol grupları

Gruplar `configs/cell_groups.yaml` dosyasından okunur. Bu dosya #9'daki katlamaların da kaynağıdır.

| Grup | Hücreler | Kullanım | Deşarj |
|---|---|---|---|
| `cc_0p5C` | CS2_8, CS2_21, CS2_33, CS2_34 | **Ana deney** | 0,5C sabit akım → 2,7 V |
| `cc_1C` | CS2_35, CS2_36, CS2_37, CS2_38 | **Ana deney** | 1C sabit akım → 2,7 V |
| `multi_rate` | CS2_3, CS2_9 | Ayrı analiz | Çok seviyeli, 0,11–2,2 A |
| `random_cutoff` | CS2_7 | Ayrı analiz | 0,55 A, rastgele kesme gerilimi |
| `partial_low_soc` | CS2_5, CS2_6 | Ayrı analiz | Kısmi, 3,77–2,7 V |
| `partial_high_soc` | CS2_24, CS2_25 | Ayrı analiz | Kısmi, 4,2–3,77 V |

- **Şarj protokolü (tüm hücreler):** 0,5C sabit akımla 4,2 V'a, ardından 4,2 V'ta akım 0,05 A'e inene kadar.
- **Ana deney hücreleri:** `CalceAdapter(main_only=True)` veya komut satırında `--main-only` ile yalnız bunlar okunur.
- **Ayrı analiz hücreleri:** `cells.notes` alanı "Ayrı analiz" ile başlar.
- **Döngü bazında ayrım:** Şarjı 4,15 V'a ya da deşarjı 2,75 V'a ulaşmayan her döngü `PARTIAL_CYCLE` bayrağı alır.

> **#9 ile ilişki:** `splits/v1/in_domain__calce.json` 15 hücrenin tamamını protokol grubuna göre dengeli dağıtır. Ana deneyde ayrı analiz hücreleri katlamalardan çıkarılır. Her test katlamasında en az bir 0,5C veya 1C hücresi kalır, çünkü katlamalar grup bazında dengelenmiştir.

## Dönüşüm kuralları

| Konu | Kural |
|---|---|
| Biçim | `.xlsx` (openpyxl) ve `.xls` (xlrd) dosyalarında adı `Channel` ile başlayan sayfalar okunur. `.txt` dosyalarında başlık satırı (`Voltage` geçen ilk satır) ve ayraç (sekme, virgül veya boşluk) otomatik bulunur. |
| Sütunlar | Ad eşlemesi büyük/küçük harf, boşluk ve birimden bağımsızdır (ör. `Test_Time(s)` = `Test Time (sec)`). Akım ve gerilim zorunludur; zaman için `Test_Time` veya `Date_Time` gerekir. |
| Birimler | Başlıkta mA/mV/mAh yazıyorsa çevrilir. Birim yazmıyorsa büyüklükten çıkarılır: akım medyanı > 20 → mA, gerilim > 10 → mV, kapasite > 50 → mAh. Her çıkarım raporlanır. |
| Kronoloji | Dosyalar adlarındaki tarihe göre sıralanır (`CS2_35_1_10_11` = 2011-01-10). İlk `Date_Time` bu sırayla çelişirse raporlanır. |
| Döngü numarası | Kaynak `Cycle_Index` her dosyada yeniden başlar; ortak `cycle_index` dosyalar boyunca kesintisiz sayar. Kaynak konum `source_cycle_id` içinde (`CS2_35_1_10_11:c3`). Döngü sütunu yoksa her yeni şarj başlangıcı yeni döngüdür (`:seg1`). |
| Dosya içinde sıfırlanan döngü | Ardışık aynı numaralar bir döngü sayılır; sıfırlanma raporlanır. |
| Kapasite | Sütun varsa döngü içindeki artış (son − ilk) alınır; bu, sayaç birikse de sıfırlansa da doğru sonuç verir. Sütun yoksa akım–zaman integrali kullanılır. İntegralde yalnız iki ucu da deşarj olan aralıklar sayılır. |
| Birim kontrolü | Kapasite/integral oranı ≈ 1000 ise mAh kabul edilir. 0,9–1,1 dışındaysa `CAPACITY_OUTLIER` bayrağı eklenir ve raporlanır. |
| Direnç | Arbin `Internal_Resistance` sütununda 0–10 Ω arası değer varsa döngü medyanı `dc_pulse` olarak yazılır. Sıfır veya boşsa satır üretilmez. |
| Sıcaklık | Sütun yoksa null; sahte değer üretilmez. |
| Zaman dilimi | Bilinmiyor: `start_time_utc` null, `test_time_s` ilk ölçümden itibaren. |

## Dışlama ve yineleme denetimi

Her hücre için raporda **kullanılan dosyalar** (tarih, satır, döngü, sütunlar) ve **dışlanan dosyalar** (gerekçeleriyle) listelenir:

- Veri dosyası olmayanlar (ör. `Thumbs.db`)
- Adında `calibration`, `logicerror`, `brokenchannel` veya `tricklecharge` geçenler (yaşlandırma dışı)
- Başka bir dosyayla birebir aynı içerik, ya da biçimi farklı ama ölçümleri aynı dosyalar
- Önceki dosyanın bitişinden önce başlayan döngüler (zaman çakışması; döngü bazında)

## Gerçek veriyle doğrulama

```bash
python -m src.data.acquire download --dataset calce
python -m src.data.adapters.calce inspect --cells CS2_8 CS2_35   # gerçek sütun adları ve eşleme
python -m src.data.adapters.calce report                         # reports/data/calce/
```

`inspect`, her dosyanın sütunlarını ve hangi ortak anahtara eşlendiğini yazar. **CS2_8 ve CS2_21 `.txt` dosyalarının biçimi ilk kez burada görülecek.** Eşleme eksikse `_ALIASES` sözlüğüne sütun adı eklenir.

> **Durum:** Kurallar, Arbin çıktısı biçiminde üretilen test dosyalarıyla doğrulandı (21 test). Mutasyon testinde şu bozulmaların her biri en az bir testi kırıyor:
>
> - zaman çakışması denetimini kapatmak
> - dosyaları tarihe göre sıralamamak
> - kapasiteyi birikimli sayacın son değerinden almak
> - mAh tespitini kapatmak
> - kısmi döngü bayrağını kapatmak
> - kopya dosyaları dışlamamak
> - kalibrasyon dosyalarını dışlamamak
> - integrale dinlenme aralığını katmak
>
> Gerçek arşivler bu ortama indirilemedi. Raporun gerçek veriyle üretilmesi ve `.txt` biçiminin doğrulanması bekliyor.
