# MIT-Stanford-TRI (Severson ve ark., 2019) adaptörü (#7)

`src/data/adapters/severson.py`, üç "batchdata_updated_struct_errorcorrect" MATLAB 7.3 (HDF5) dosyasını ortak şemaya (#4) çevirir. Bu dosyalar, genelleme testinin ana hedef verisidir.

| Batch | Dosya | Yazar anahtarı |
|---|---|---|
| 1 | `2017-05-12_batchdata_updated_struct_errorcorrect.mat` | `b1c<i>` |
| 2 | `2017-06-30_batchdata_updated_struct_errorcorrect.mat` | `b2c<i>` |
| 3 | `2018-04-12_batchdata_updated_struct_errorcorrect.mat` | `b3c<i>` |

`<i>`, hücrenin dosya içindeki 0 tabanlı sırasıdır. Bu adlandırma yazarların Python veri işleme akışıyla aynıdır; böylece onların listeleri birebir izlenebilir.

## Okuma

| Katman | Görev | Bağımlılık |
|---|---|---|
| `read_batch` | HDF5 nesne referanslarını çözer; hücre başına descriptor, summary ve isteğe bağlı cycle dizilerini `RawCell`'e koyar. | `h5py` |
| `build` | Kimlik doğrulama, birleştirme, dışlama, ortak şemaya dönüşüm ve sayım. | numpy/pandas |

- **`read_batch` okuduğu alanlar:**
  - Descriptor: `barcode`, `channel_id`, `policy_readable`, `cycle_life`.
  - Summary: `cycle`, `QDischarge`, `QCharge`, `IR`, `Tmax`, `Tavg`, `Tmin`, `chargetime`.
  - Cycle (isteğe bağlı): `t`, `I`, `V`, `T`, `Qc`, `Qd`, `Qdlin`, `Tdlin`, `discharge_dQdV`.
  - MATLAB karakter dizileri (uint16) metne çevrilir.
- **Testler:** `build` gerçek dosya olmadan test edilir. HDF5 katmanı, MATLAB 7.3 referans yapısında üretilen bir dosyayla test edilir; `h5py` CI'da kuruludur.

## Yazar ön işlemesi: adımlar ve bu projedeki karşılığı

Kaynak, yazarların herkese açık **veri işleme** kodudur: `Load Data.ipynb`, `LoadData.m` ve `BuildPkl_Batch1-3.ipynb` ([depo](https://github.com/rdbraatz/data-driven-prediction-of-battery-cycle-life-before-capacity-degradation)). Kod kopyalanmadı; adımlar okunup bağımsız uygulandı. Modelleme kodu akademik lisansa tabidir ve kullanılmaz.

| # | Yazar adımı (Python akışı) | Bu projede |
|---|---|---|
| 1 | Batch 1'den `b1c8`, `b1c10`, `b1c12`, `b1c13`, `b1c22` silinir ("%80 kapasiteye ulaşmayan"). | Varsayılan `exclude="authors"` ile dışlanır ve gerekçesiyle manifeste yazılır. `exclude="none"` ile sağdan sansürlü hücre olarak (#8) ayrı analizde kullanılabilir. |
| 2 | Batch 2'deki `b2c7`, `b2c8`, `b2c9`, `b2c15`, `b2c16`, batch 1'deki `b1c0`–`b1c4`'ün devamıdır; summary ve cycle verileri eklenir. | Aynı eşleme `AUTHOR_CONTINUATIONS` ile yapılır. Her birleştirme **barkodla doğrulanır**; barkod farklıysa birleştirme durur. Yazar listesinde olmayan barkod tekrarları ayrıca raporlanır. |
| 3 | Birleştirmede `cycle_life`'a sabit uzunluklar (662, 981, 1060, 208, 482) eklenir; batch 2 döngü numaraları batch 1 döngü sayısı kadar kaydırılır. | Sabit uzunluklar **kullanılmaz**. `cycle_index` birleştirilmiş kapasite eğrisi boyunca 1'den kesintisiz sayılır; kaynak döngü `source_cycle_id`'de (`b2c7:1`). Devam batch'inin ilk döngüsü `RESUMED` bayrağı alır. Ömür (EOL) #8 kuralıyla kapasiteden yeniden hesaplanır. Yazar değeri yalnız karşılaştırma için `author_cycle_life_after_merge` sütunundadır. |
| 4 | Batch 3'ten `b3c37`, `b3c2`, `b3c23`, `b3c32`, `b3c42`, `b3c43` silinir ("gürültülü kanallar"). | Dışlanır, gerekçesi manifestte. |
| 5 | Toplam 41 + 43 + 40 = 124 hücre. Eğitim = konum 1–81 arası tekler; birincil test = 0–82 arası çiftler ve 83; ikincil test = 84–123 (batch 3). | `author_split_cells` aynı konumsal ayrımı **kanonik hücre kimlikleriyle** üretir. Toplam tam olarak 124 değilse hata verir; sayı varsayılmaz. Sonuç `author_reference__severson` split dosyasıdır. |

### MATLAB akışıyla farklar (`LoadData.m`)

Yazarların iki akışı birebir aynı değildir. Bu projede Python akışı esas alınır ve farklar şöyledir:

- **Devam birleştirmesinin uzunlukları:** MATLAB'de birleştirme sabit uzunlukların bir eksiğiyle yapılır (661, 980, 1059, 207, 481, ardından +1). Döngü numaraları kaydırılmaz.
- **Batch 3 dışlamaları:**
  - Kanal 46'daki hücre ("veri toplamada sorun") en başta çıkarılır.
  - Son `QDischarge` değeri 0,885'i aşan hücreler çıkarılır; MATLAB'de gerekçe yazılmamıştır.
  - Ardından üç "gürültülü" hücre çıkarılır. Python listesiyle aynı sonuca varıp varmadığı gerçek veriyle karşılaştırılacak.
- **Ömür etiketi:** Ömür, `QDischarge`'ın ilk kez 0,88 Ah'nin altına indiği döngüdür (kalıcılık şartı yok). Bu projede #8 kuralı (%80, 3 döngü kalıcılık) kullanılır; fark raporda hücre başına gösterilecek.

## Kanonik hücre kimliği

`cell_id` = **barkod** (fiziksel hücre etiketi); barkod yoksa ilk parçanın yazar anahtarı.

- **Neden barkod:** Devam eden bir hücrenin iki batch'teki parçaları tek `cell_id` altında birleşir. Böylece #9 split kuralı (bir fiziksel hücre tek bölümde) batch'ler arasında da geçerli olur.
- **Kimlik çakışması:** Aynı barkod iki ayrı fiziksel hücrede çıkarsa kimlikler `barkod_anahtar` olarak ayrıştırılır ve raporlanır.

## Dönüşüm

| Kaynak | Ortak şema |
|---|---|
| `QDischarge`, `QCharge` | `discharge_capacity_Ah`, `charge_capacity_Ah`. 0–1,5 Ah dışı kapasite null olur ve `MISSING_MEASUREMENT` bayrağı alır. |
| `chargetime` (dakika) | `charge_time_s` (× 60) |
| `Tavg`, `Tmax` | `temperature_mean_C`, `temperature_max_C` |
| `IR` | `resistance` (`dc_pulse`). Darbe genişliği batch notuna göre: 30 ms, 2018-04-12'de 33 ms. 0 veya boş ise satır yok (sayılır). |
| `policy_readable` | `cells.protocol` (`fastcharge:<politika>;discharge_4C_to_2.0V`) |
| Hücre bilgisi | LFP, 1,1 Ah, A123 APR18650M1A, 30 °C |
| `t`, `I`, `V`, `T`, `Qc`, `Qd` | `timeseries` (isteğe bağlı). Birimler veriden çıkarılır: döngü süresi medyanı < 300 ise zaman dakika kabul edilir; deşarj akımı ≈ −4 ise C-oranı kabul edilip × 1,1 A yapılır. Seçim raporlanır. |
| `cycle_life` | **Yalnız hedef tarafı:** hücre manifestinde (`source_cycle_life`). Şema tablolarında ve özniteliklerde yok. |

Yerel medyandan sapma 0,11 Ah'yi aşan değerler `CAPACITY_OUTLIER` bayrağı alır. Önceki değerden 0,011 Ah'yi aşan artışlar ("sıçramalar") raporlanır; batch notuna göre 2017-06-30'da bilgisayar yeniden başlatmalarından kaynaklanırlar. Kör düzeltme yapılmaz.

## Test hücrelerinin kilidi

`python -m src.data.adapters.severson author-split` komutu `splits/v1/author_reference__severson.json` dosyasını yazar ve doğrular.

- **Bölümler:** fold 0 eğitim → birincil test, fold 1 eğitim → ikincil test.
- **Test kilidi:** `DataAccessGuard` ile test hücreleri `freeze()` çağrılmadan, yani model seçimi dondurulmadan açılamaz (#9).
- **Split ailesi:** Bu dosya `author_reference` ailesindedir. Bu aile yalnız makaleyle karşılaştırma içindir; "her hücre bir kez test edilir" kuralı uygulanmaz, kesişim kuralı ve test kilidi uygulanır.

## Gerçek veriyle doğrulama

```bash
pip install -r requirements.txt          # h5py dahil
python -m src.data.acquire download --dataset severson
python -m src.data.adapters.severson report        # reports/data/severson/
python -m src.data.adapters.severson author-split  # splits/v1/author_reference__severson.json
```

Rapor şunları içerir:

- Sayım tablosu: makalede 124, her dosyadaki kayıt sayısı, birleştirme sonrası fiziksel hücre, dışlanan ve analize alınan hücre. Bu sayıların eşit olduğu varsayılmaz.
- Barkod doğrulaması ve dışlanan hücreler.
- Hücre başına kalite: ilk kaynak döngü numarası, alan uzunluğu farkları, sıçramalar ve eksik iç direnç değerleri.
- `severson_capacity.csv`: kapasite eğrilerinin ham `QDischarge` ile karşılaştırması için.

> **Durum:** Kurallar 17 testle doğrulandı ve 2 HDF5 testi CI'da çalışıyor. Mutasyon testinde şu bozulmaların her biri en az bir testi kırıyor:
>
> - barkod denetimini kapatmak
> - devam parçasını ayrı hücre bırakmak
> - yazar dışlamalarını uygulamamak
> - yazar ayrımını ters çevirmek
> - `RESUMED` bayrağını kaldırmak
> - dakikayı saniyeye çevirmemek
> - darbe genişliğini batch'ten bağımsız yapmak
> - C-oranı tespitini kapatmak
> - geçersiz kapasiteyi null yapmamak
>
> Dosyalar toplam 8,3 GB ve bu ortama indirilemedi. Sayım tablosu, barkod doğrulaması ve kapasite eğrisi karşılaştırması veri indirildikten sonra üretilecek.
