# NASA Battery Aging adaptörü (#5)

`src/data/adapters/nasa.py`, NASA PCoE "Battery Data Set" MATLAB dosyalarını ortak şemaya (#4) çevirir.

## Kapsam

| Hücre | Ortam | Deşarj | Kesme gerilimi | Arşiv |
|---|---|---|---|---|
| B0005 | 24 °C | 2 A CC | 2,7 V | `nasa_arc_fy08q4` |
| B0006 | 24 °C | 2 A CC | 2,5 V | `nasa_arc_fy08q4` |
| B0007 | 24 °C | 2 A CC | 2,2 V | `nasa_arc_fy08q4` |
| B0018 | 24 °C | 2 A CC | 2,5 V | `nasa_arc_fy08q4` |

- **Şarj protokolü (dört hücrede aynı):** 1,5 A sabit akımla 4,2 V'a, ardından sabit gerilimde akım 20 mA'e inene kadar.
- **Kaynak:** Koşullar NASA README'den alındı ve kodda `VERIFIED_CELLS` sabitinde tutuluyor; testler bu tabloyu sabitliyor.
- **Diğer 30 hücre:** `allow_unverified=True` (komut satırında `--allow-unverified`) ile okunabilir.
  - Protokolleri veriden çıkarılır (`inferred:` öneki).
  - `notes` alanı "Doğrulanmamış kapsam" der.
  - README ile karşılaştırılmadan deneylerde kullanılmamalıdır.

## Dönüşüm kuralları

| Kaynak | Ortak şema | Kural |
|---|---|---|
| Deşarj kaydı | `cycles` satırı | `cycle_index` yalnız deşarjları sayar (1, 2, 3 …). Kaynak kayıt numaraları `source_cycle_id`'de (`rec2+rec3`). |
| Deşarjdan önceki en son eşleşmemiş şarj | Aynı döngü | Döngü türü `cycle`; şarjı olmayan deşarj `discharge`. Art arda gelen şarjlarda eşleşmeyen kayıtlar raporlanır. |
| `Capacity` | `discharge_capacity_Ah` | SOH etiketinin kaynağı. NaN veya ≤ 0 ise null olur ve `MISSING_MEASUREMENT` bayrağı alır. |
| Şarj akımının integrali | `charge_capacity_Ah` | Kaynakta şarj kapasitesi yok; `Current_measured > 0` yamuk kuralıyla integre edilir. |
| `Voltage/Current/Temperature_measured`, `Time` | `timeseries` | Şarj ve deşarj örnekleri döngü başından geçen süreye yerleştirilir. Deşarjın konumu iki kaydın başlangıç zamanı farkından gelir; fark bilinmiyorsa uydurulmaz, o döngünün örnekleri dışarıda kalır. |
| Empedans `Re`, `Rct` | `resistance` (`eis_re`, `eis_rct`) | Ölçümden **önce** tamamlanan en son deşarj döngüsüne bağlanır. İlk deşarjdan önceki ölçümler atılır. Karmaşık, negatif veya > 10 Ω değerler atılır ve raporlanır. |
| `ambient_temperature` | `cycles.ambient_temperature_C` | Kayıt başına. |
| `time` (MATLAB tarih vektörü) | `test_time_s` | Saat dilimi bilinmediği için `start_time_utc` ve `measured_at_utc` null kalır. |

**Akım işareti:** Kaynakta deşarj negatiftir. Bir hücrede deşarj akımlarının medyanı pozitif çıkarsa hücrenin tüm akımları çevrilir ve `sign_flipped` raporlanır.

## Kalite kontrolleri

Hiçbir sorun sessizce düzeltilmez. Kapasite eğrisi monotonlaştırılmaz.

| Durum | Ne olur |
|---|---|
| Geçersiz kapasite | Null + `MISSING_MEASUREMENT` |
| Aykırı kapasite: yerel 5 döngülük medyandan sapma > 0,2 Ah (nominalin %10'u) | Değer korunur + `CAPACITY_OUTLIER` |
| Kapasite toparlanması: önceki geçerli değerden > 0,02 Ah artış | Değer korunur; raporda döngü, artış ve öncesindeki bekleme süresi listelenir |
| Ardışık deşarjlar arası > 24 saat | `TIME_DISCONTINUITY` |
| Kayıt içinde zaman geri gidiyor | `TIME_DISCONTINUITY`; döngünün zaman serisi dışarıda bırakılır |
| Döngüler arasında `test_time_s` geri gidiyor (saat sıfırlanması) | O döngünün `test_time_s` değeri null + `TIME_DISCONTINUITY` |
| Tekrarlı zaman damgası | Sayılır (sıra bozulmadığı için örnekler korunur) |
| NaN veya 0–5 V dışı örnek | Örnek çıkarılır ve sayılır |
| Eksik alanlı kayıt | `MISSING_MEASUREMENT`; raporda kayıt numarası ve eksik alanlar |
| SHA-256 manifestle uyuşmuyor | `NasaFormatError` (bozuk ya da farklı sürüm dosya) |
| Dosya yok, MAT değil, `cycle` alanı yok, hiç deşarj yok | Dosya adını ve eksik parçayı söyleyen hata |

Aynı girdi her zaman aynı çıktıyı verir. Bunu `test_deterministic` doğruluyor.

## Gerçek veriyle doğrulama

Veri kendi bilgisayarınıza indirildikten sonra:

```bash
python -m src.data.acquire download --dataset nasa
python -m src.data.acquire extract --dataset nasa
python -m src.data.adapters.nasa report --compare B0005 B0006   # reports/data/nasa/
```

Komut şunları üretir:

- `nasa_qc.md`:
  - Hücre başına döngü sayısı, kapasite ilk/son/en düşük değeri.
  - Eksik alan, aykırı değer, toparlanma ve bekleme özeti.
  - README'deki kesme gerilimi ile gözlenen en düşük deşarj gerilimi.
  - En az iki hücre için **ham kayıt – çıktı karşılaştırması**: ham kayıt numarası, ham `Capacity` ve çıktı kapasitesi, ham örnek sayısı ve çıktı satır sayısı.
- `nasa_summary.csv`, `nasa_capacity.csv` ve matplotlib kuruluysa `nasa_capacity.png`.

`convert` komutu tabloları CSV olarak yazar (`--out` ile hedef klasör seçilir).

> **Durum:** Dönüşüm kuralları ve kalite kontrolleri, NASA dosyalarıyla aynı MATLAB yapısında üretilen test dosyalarıyla doğrulandı (23 test).
>
> Gerçek dosyalar bu ortama indirilemedi. Kabul kriterindeki "en az iki hücre için ham kayıt – çıktı karşılaştırması" yukarıdaki komutla gerçek veri üzerinde üretilip `reports/data/nasa/` altına eklenecek.
