# Veri Kaynakları, Kullanım Koşulları ve Envanter

> Plan kimliği: PLAN-03 · İlgili issue: #3
> Erişim tarihi: **2026-11-24**. Boyut ve SHA-256 değerleri bu tarihte kaynak sunuculardan alınan dosyalar üzerinden hesaplanmıştır.
> Ham veri bu depoya **eklenmez**. Tüm dosyalar `data_manifest.csv` üzerinden tekrarlanabilir biçimde indirilir ve doğrulanır.

## 1. Özet

| Veri seti | Kaynak | Hücre / kimya | İndirme | Boyut | Lisans durumu | Atıf koşulu |
|---|---|---|---|---|---|---|
| NASA PCoE Battery Data Set | NASA Ames Prognostics Center of Excellence | 18650 Li-ion, nominal 2 Ah; **katot kimyası belirtilmemiş** | 1 zip (6 alt arşiv) | 209,7 MB | **Belirtilmemiş** | Veri seti atfı ve depoya teşekkür istenir |
| CALCE CS2 | University of Maryland, CALCE | Prizmatik, 1100 mAh, LiCoO₂ katot (EDS'te eser Mn) | 15 zip (hücre başına 1) | 1,33 GB | **Belirtilmemiş** | CALCE veri tabanı + en az 3 makale atfı istenir |
| MIT-Stanford-TRI (Severson) | Toyota Research Institute, data.matr.io | A123 APR18650M1A, LFP/grafit, 1,1 Ah | 3 `.mat` (batch başına 1) | 8,27 GB | **CC BY 4.0** (veri) | Severson ve ark. (2019) atfı istenir |

**Lisans politikası:** Açık bir lisans belirtilmeyen veri, serbest lisanslı kabul edilmez. Bu projede NASA ve CALCE verileri yalnızca araştırma/eğitim amaçlı analiz için kullanılır. Ham veya türetilmiş veri setleri yeniden dağıtılmaz; yalnızca indirme betiği, manifest, özet istatistikler ve model sonuçları paylaşılır.

## 2. NASA PCoE Battery Data Set

- **Açılış sayfası:** https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/ (Data Set 5: Batteries)
- **İndirme:** https://phm-datasets.s3.amazonaws.com/NASA/5.+Battery+Data+Set.zip
- **Katalog kaydı:** https://data.nasa.gov/dataset/li-ion-battery-aging-datasets (DASHLINK_133)
- **Biçim:** MATLAB v5 `.mat`, hücre başına bir dosya (`B0005.mat` …). Her dosyada `charge`, `discharge` ve `impedance` (EIS) döngüleri bulunur.

### Kullanım koşulları

| Konu | Durum |
|---|---|
| Lisans | Depo sayfasında lisans yok. data.nasa.gov kaydında lisans "belirtilmemiş", erişim düzeyi "public" olarak görünüyor. |
| Atıf | Depo, yayınlarda hem depoya hem veriyi bağışlayanlara teşekkür edilmesini istiyor. Veri seti atfı: *B. Saha and K. Goebel (2007). "Battery Data Set", NASA Prognostics Data Repository, NASA Ames Research Center, Moffett Field, CA.* |
| Sorumluluk | Veri kullanıcının kendi riskindedir; NASA ve veriyi bağışlayanlar sorumluluk kabul etmez. |
| Yeniden dağıtım | Lisans belirtilmediği için yapılmaz. |

### Arşiv yapısı ve deney koşulları

Alt arşivlerdeki README dosyalarından derlenmiştir. Tüm hücreler CC 1,5 A ile 4,2 V'a, ardından CV ile 20 mA'e kadar şarj edilmiştir. EIS taraması 0,1 Hz–5 kHz aralığındadır.

| Alt arşiv | Hücreler | Ortam sıcaklığı | Deşarj | Durdurma ölçütü |
|---|---|---|---|---|
| 1. BatteryAgingARC-FY08Q4 | B0005, B0006, B0007, B0018 | Oda sıcaklığı | 2 A CC; kesme 2,7 / 2,5 / 2,2 / 2,5 V | %30 kapasite kaybı (2 → 1,4 Ah) |
| 2. BatteryAgingARC_25_26_27_28_P1 | B0025–B0028 | 24 °C | 0,05 Hz, 4 A kare dalga | Belirtilmemiş |
| 3. BatteryAgingARC_25-44 | B0025–B0032, B0033, B0034, B0036, B0038–B0044 | 24 °C (25–28, 33, 34, 36); 43 °C (29–32); 24 ve 44 °C (38–40); 4 °C (41–44) | Gruba göre 1, 2, 4 A veya kare dalga | Gruba göre %20 (1,6 Ah), %30 (1,4 Ah) veya belirtilmemiş |
| 4. BatteryAgingARC_45_46_47_48 | B0045–B0048 | 4 °C | 1 A | %30 (1,4 Ah) |
| 5. BatteryAgingARC_49_50_51_52 | B0049–B0052 | 4 °C | 2 A | **Yazılım çökmesiyle durdu**, EOL'e ulaşılmadı |
| 6. BatteryAgingARC_53_54_55_56 | B0053–B0056 | 4 °C | 2 A | %30 (1,4 Ah) |

Hücre bazında koşullar `data_manifest.csv` içindeki `notes` sütunundadır.

### Kalite notları (#5'te ele alınacak)

- B0025–B0028 hem 2. hem 3. arşivde bulunur. Dosyalar SHA-256 düzeyinde **birebir aynıdır**; manifestte tek kopya (3. arşiv) kullanılır.
- 41–56 numaralı hücrelerin README'lerinde "çok düşük kapasiteli deşarj döngüleri var, nedeni tam analiz edilmedi" notu bulunur.
- Durdurma ölçütleri gruplar arasında farklıdır (%20, %30, belirtilmemiş, yazılım çökmesi). Ortak EOL tanımı (#8) uygulandığında birçok hücre **sansürlü** olacaktır.
- Kesme gerilimleri bazı hücrelerde üreticinin önerdiği 2,7 V'un altındadır (derin deşarj).

## 3. CALCE CS2

- **Açılış sayfası:** https://web.calce.umd.edu/batteries/data/ (CS2 Samples)
- **İndirme:** `https://web.calce.umd.edu/batteries/data/<HÜCRE>.zip` (ör. `CS2_35.zip`)
- **Hücre:** 1100 mAh prizmatik, LiCoO₂ katot (EDS'te eser Mn), 21,1 g, 5,4 × 33,6 × 50,6 mm.
- **Ortak şarj:** 0,5C CC ile 4,2 V, ardından akım 0,05 A'in altına düşene kadar 4,2 V CV. Aksi belirtilmedikçe deşarj kesmesi 2,7 V.
- **Biçim:** Arbin çıktısı; çoğu hücre `.xlsx`, CS2_8 ve CS2_21 `.txt`, bazı kalibrasyon dosyaları `.xls`. Her hücre birden çok tarihli dosyaya bölünmüştür.

### Kullanım koşulları

| Konu | Durum |
|---|---|
| Lisans | Sayfada açık bir lisans yok. |
| Atıf | Yayınlarda **CALCE batarya veri tabanına ve CALCE ve/veya diğer katkıcıların en az 3 makalesine** atıf yapılması isteniyor. |
| Yeniden dağıtım | Yapılmaz. |

Rapor kaynakçasına taşınacak atıflar `docs/references.bib` dosyasındadır: CALCE veri tabanı, He ve ark. (2011), Williard ve ark. (2013), Xing ve ark. (2013) ve Saxena ve ark. (2016). Bu makalelerin hangi CS2 hücrelerini kullandığı tam metinden doğrulanmalıdır (#21).

### Protokol grupları (#6 için)

| Grup | Hücreler | Deşarj protokolü |
|---|---|---|
| CC 0,5C | CS2_8, CS2_21, CS2_33, CS2_34 | 0,5C sabit akım |
| CC 1C | CS2_35, CS2_36, CS2_37, CS2_38 | 1C sabit akım |
| Çok seviyeli | CS2_3, CS2_9 | Her döngüde 0,11 / 0,22 / 0,55 / 1,1 / 1,65 / 2,2 A arasında değişen akım |
| Rastgele kesme | CS2_7 | 0,55 A; kesme gerilimi rastgele zamanlarda değiştirilmiş |
| Kısmi döngü, düşük SOC | CS2_5, CS2_6 | 3,77–2,7 V arası, 0,55 A |
| Kısmi döngü, yüksek SOC | CS2_24, CS2_25 | 4,2–3,77 V arası, 0,55 A |

Not: Sayfada CS2_5, CS2_6, CS2_24 ve CS2_25 bağlantılarının metni "CX2_…" olarak yazılmış, ancak bağlantılar CS2 dosyalarını gösteriyor.

### Kalite notları (#6'da ele alınacak)

Arşiv içerikleri listelenerek bulunmuştur:

- CS2_5 arşivinde adı `calibration`, `logicerror`, `brokenchannel` ve `tricklecharge` içeren dosyalar vardır. Bunlar normal yaşlanma döngüsü olarak işlenmemelidir.
- CS2_6, CS2_24 ve CS2_25 kalibrasyon dosyaları (`.xls`) içerir.
- CS2_7 arşivinde `Thumbs.db` vardır. Ayrıca `12_10_10` ve `12_13_10` dosyaları aynı boyuttadır (olası kopya).
- CS2_35'te `2_4_11` ve `2_10_11` dosyaları aynı boyuttadır (olası kopya). CS2_38'de aynı tarihli dosyaların boyutları neredeyse eşittir.
- Dosya adlarındaki tarihler `A_G_YY` biçimindedir ve sıfır doldurma tutarsızdır (`10_4_11` / `10_04_12`). Döngü sırası alfabetik değil, **dosya adındaki tarih ve dosya içindeki test zamanı** ile kurulmalıdır.

## 4. MIT-Stanford-TRI (Severson ve ark., 2019)

- **Proje sayfası:** https://data.matr.io/1/projects/5c48dd2bc625d700019f3204
- **İndirme:** `https://data.matr.io/1/api/v1/file/<dosya_kimliği>/download` (kimlikler `data_manifest.csv` içinde)
- **Biçim:** MATLAB 7.3 `.mat` (HDF5). Python'da okumak için `h5py` gerekir (#7). Sayfada ayrıca hücre başına ham CSV ve BEEP biçiminde zip seçeneği vardır. Proje sayfasına göre CSV'lerde test süresinin döngü ortasında sıfırlandığı hatalar bulunur ve bunlar struct dosyalarında düzeltilmiştir. Bu nedenle struct dosyaları kullanılır.
- **Deney:** 124 ticari A123 APR18650M1A (LFP/grafit, 1,1 Ah nominal, 3,3 V) hücre. 30 °C'lik zorlamalı konveksiyonlu odada, tek veya iki adımlı hızlı şarj politikalarıyla çevrimlenmiştir. Kesme gerilimleri 3,6 V / 2,0 V, tüm hücreler 4C'de deşarj edilmiştir.

### Kullanım koşulları

| Konu | Durum |
|---|---|
| Veri lisansı | **CC BY 4.0** (data.matr.io sayfasında belirtiliyor). |
| Atıf | Severson ve ark., *Nature Energy* 4, 383–391 (2019). https://doi.org/10.1038/s41560-019-0356-8 |
| Yazar kodu | https://github.com/rdbraatz/data-driven-prediction-of-battery-cycle-life-before-capacity-degradation. README'ye göre **yalnızca veri işleme kodu** lisans kabul etmeden erişilebilir. **Modelleme kodu** için R. Braatz'tan akademik lisans istenmesi gerekir. Depoda ayrı bir lisans dosyası yoktur. |
| Bu projedeki tutum | Veri işleme kodunun erişilebilir olması modelleme kodunun da serbest olduğu anlamına gelmez. Yazar kodu bu depoya kopyalanmaz. Okuyucu (#7) struct yapısına göre bağımsız olarak yazılır. Makaledeki öznitelikler, kod değil makale tanımı esas alınarak yeniden uygulanır. |

### Batch notları

Bu notlar data.matr.io API'sindeki batch kayıtlarından alınmıştır:

| Batch | Dosya boyutu | Notlar |
|---|---|---|
| 2017-05-12 | 3,03 GB | Kanal 4 ve 8'deki testler başlamadı. Kanal 1, 2, 3, 5, 6 (3,6C(80%) ve 4C(80%)) durdurulup 2017-06-30 batch'inde devam ettirildi. Kanal 13, 19, 21, 22, 31 %80'e ulaşmadan durduruldu. 1. döngü struct'ta yok. EOL %80 (0,88 Ah). |
| 2017-06-30 | 2,01 GB | Kanal 1, 2, 3, 5, 6 **yeni deney değil**, ilk batch'in devamıdır (barkodla eşleşir). Kanal 10 çok erken bozuldu (olası kusurlu hücre). Bilgisayar yeniden başlatmaları kapasite "sıçramalarına" yol açtı. |
| 2018-04-12 | 3,24 GB | Kanal 33 ve 41 %80'e ulaşmadan durduruldu. Kanal 46'da gürültülü gerilim profilleri var. İç direnç darbe genişliği 33 ms (diğerlerinde 30 ms). |

Makalede kullanılan 124 hücrenin bu ham kanallardan nasıl elde edildiği (devam eden hücrelerin birleştirilmesi, dışlanan kanallar) ve makaledeki eğitim / birincil test / ikincil test ayrımı #7'de koddan bağımsız olarak yeniden kurulacak ve makaledeki sayılarla karşılaştırılacaktır.

## 5. Hücre envanteri

İstenen ayrım üç ayrı sayı olarak raporlanır:

1. **Beklenen:** kaynakta yayımlanmış / manifestte listelenmiş hücreler
2. **İndirilen:** yerelde boyut ve SHA-256 ile doğrulanmış hücreler (`python -m src.data.acquire inventory`)
3. **Analizde kullanılabilir:** adaptörün kalite kontrolünden geçen ve ortak EOL tanımı (#8) altında etiketlenebilen hücreler. Bu sayı dosya içeriğine bağlı olduğundan #5–#8 tamamlandığında doldurulacaktır.

| Veri seti | Beklenen | İndirilen | Analizde kullanılabilir | Not |
|---|---|---|---|---|
| NASA | 34 benzersiz hücre (36 dosya; B0025–B0028 iki arşivde aynı) | Kullanıcı ortamında `inventory` ile | #5 + #8 | 4 hücre (49–52) EOL'e ulaşmadan durdu; birçok grupta durdurma ölçütü %20 kayıp |
| CALCE CS2 | 15 hücre | Kullanıcı ortamında `inventory` ile | #6 + #8 | Kısmi döngü hücreleri (5, 6, 24, 25) tam kapasite ölçümü içermeyebilir |
| Severson | 124 hücre (makale); ham kanallar batch dosyalarında | Kullanıcı ortamında `inventory` ile | #7 + #8 | Devam eden 5 hücre iki batch'e bölünmüş; dışlanan kanallar var |

## 6. İndirme adımları

```bash
# NASA + CALCE (~1,5 GB)
python -m src.data.acquire download
python -m src.data.acquire extract --dataset nasa   # iç içe zip'ten B00xx.mat dosyalarını çıkarır
python -m src.data.acquire verify
python -m src.data.acquire inventory --dataset nasa calce severson

# Severson (~8,3 GB) yalnızca açıkça istenirse
python -m src.data.acquire download --dataset severson
```

- Dosyalar `data/raw/<veri_seti>/` altına yazılır. Bu klasör Git'e eklenmez.
- İndirme `.part` dosyasına yapılır. SHA-256 manifestle uyuşmazsa dosya silinir ve işlem durur. Bu durumda kaynak değişmiş olabilir; manifest ancak inceleme sonrası güncellenmelidir.
- Severson dosyaları için manifestte SHA-256 henüz yoktur (dosyalar 2–3 GB). İlk indirmede hesaplanan değer ekrana yazılır ve bir PR ile manifeste eklenmelidir.

## 7. Manifest şeması (`data_manifest.csv`)

| Sütun | Açıklama |
|---|---|
| `dataset` | `nasa`, `calce`, `severson` |
| `file_id` | Tekil kimlik |
| `kind` | `download`: URL'den indirilir. `member`: başka bir arşivin içinden çıkarılır. |
| `parent` | `member` satırları için üst arşivin `file_id`'si |
| `relpath` | `data/raw/` altındaki yerel yol |
| `url` | Kaynak URL (`download` satırları) |
| `size_bytes`, `sha256` | Beklenen boyut ve özet. Boş SHA-256 değeri "henüz doğrulanmadı" anlamına gelir. |
| `cells` | Dosyadaki hücre kimlikleri (`;` ile ayrılmış) |
| `accessed_utc` | Kaynağa erişim tarihi |
| `notes` | Arşiv içi yol (`arsiv_ici=`), deney koşulları ve kalite notları |
