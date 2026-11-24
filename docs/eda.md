# Keşifsel analiz ve veri setleri arası dağılım farkları (#10)

Amaç, genelleme hatasının olası kaynaklarını **model eğitiminden önce** görünür kılmaktır. Kod: `src/analysis/eda.py`. Yapılandırma ve kararlar: `configs/eda.yaml`.

```bash
python -m src.analysis.eda run                       # data/raw altındaki veri setleri → reports/eda/
python -m src.analysis.eda run --timeseries          # örnekleme aralığı tablosu için zaman serisini de yükler (yavaş)
python -m src.analysis.eda smoke --out reports/tmp/eda   # sentetik uçtan uca deneme (CI'da çalışır)
```

## Test kümesi kapalı kalır

EDA iki ayrı görünüm üretir. Hiçbiri test hücrelerinin etiketine dokunmaz.

| Görünüm | Hangi hücreler | Ne okunur | Çıktı |
|---|---|---|---|
| **Kapsam** (veri seti başına) | Yüklenen tüm hücreler | Yalnız etiketsiz meta veri: zaman, akım, sıcaklık alanlarının bulunma oranı, örnekleme aralığı, direnç yöntemleri, kimya, biçim, nominal kapasite, protokol. **Kapasite sütunları okunmaz.** | `reports/eda/coverage/` |
| **Geliştirme** (senaryo başına) | Split dosyasındaki senaryonun **kaynak eğitim + doğrulama** hücreleri (fold 0) | Ömür (EOL), SOH, döngü sayısı, başlangıç kapasitesi, protokol, kalite bayrakları | `reports/eda/<senaryo>/` |

**Geliştirme görünümünün korumaları:**

- **Erişim:** Görünüm `DataAccessGuard` üzerinden kurulur; yalnız `train()` ve `validation()` çağrılır, `test()` hiç çağrılmaz.
- **Etiketler:** Yalnız bu hücreler için üretilir (`build_labels`). Hedef veri setinin etiketi hiç hesaplanmaz.
- **Erişim günlüğü:** Günlük karar kaydına yazılır. `train`/`validation` dışında bir rol görülürse araç `ProtocolError` ile durur.
- **Testler:** `tests/test_eda.py`, `DataAccessGuard.test` çağrısının hata vermesini sağlar ve `build_labels`'ın yalnız kaynak veri setleri için çağrıldığını doğrular.

**Kapsam görünümü:**

- **Kapsam sınırı:** Hedef veri setinin *girdi* tarafını da gösterir, ancak yalnız yayımlanmış ölçüm düzeni düzeyinde (hangi sensör var, kaç saniyede bir örnek alınmış, hangi sıcaklıkta test edilmiş). Bu bilgiler `docs/feature_availability.md`'deki "bu öznitelik hedefte var mı?" sorusunun dayanağıdır.
- **Yasak kullanım:** Ölçekleyici, imputer veya model fit'ine girmez. Zero-shot senaryolarının erişim kuralı (hedef girdileri fit'e girmez) korunur.

Varsayılan senaryo aileleri `cross_domain_zero_shot`, `cross_domain_mit_source` ve `author_reference`'tır. Bunlar dış genelleme kararlarının alındığı senaryolardır.

Veri seti içi (`in_domain`) EDA'nın varsayılan kapsamda olmamasının nedeni: her hücre bir katlamada test hücresidir. Fold 0'a bakarak alınan bir karar öteki katlamaların test hücrelerini görmüş olur.

## Çıktılar

| Dosya | İçerik |
|---|---|
| `index.md` | Bağlantılar ve karışıklık özeti |
| `coverage/coverage.{md,csv,png}` | Veri seti başına alan bulunma oranları, sıcaklık kapsamı (ortam min/max, hücre sıcaklığı p5–p95), medyan deşarj akımı, direnç yöntemleri, örnekleme aralığı (medyan, p95, büyük boşluk) |
| `coverage/confounding.{md,csv}` | Kimya, biçim, nominal kapasite, üretici, ortam sıcaklığı, şarj ve deşarj rejimi: veri seti başına değerler ve hüküm |
| `coverage/adapter_exclusions.{md,csv}` | Adaptör katmanındaki her dışlama veya düşürme: dosya, hücre, döngü, ölçüm |
| `<senaryo>/summary` | Rol (train/validation) başına hücre sayısı, EOL gözlenen ve sansürlü hücre sayısı, EOL medyan/IQR/min/max, geçerli döngü medyanı, başlangıç SOH medyanı, protokol sayısı |
| `<senaryo>/protocols` | Protokol başına hücre sayısı |
| `<senaryo>/quality` | Döngü kalitesi: her `QualityFlag` sayısı ve her sütunun eksiklik oranı |
| `<senaryo>/cell_quality` | Hücre başına kalite ve önceden belirlenmiş eşiklere göre uyarılar |
| `<senaryo>/exclusions` | Kaynak veri setlerinin adaptör dışlamaları ve hedef katmanındaki (#8) etiket dışlamaları, gerekçeleriyle |
| `<senaryo>/decisions.{md,json}` | Karar kaydı: split kimliği, `eda.yaml` özeti, eşikler, erişim günlüğü, kararlar |
| `<senaryo>/*.png` | SOH eğrileri, EOL dağılımı (sansürlü hücreler ayrı işaretli, alt sınır), döngü sayısı, başlangıç kapasitesi, protokoller |

**Grafik kuralları:**

- **Renk:** Veri setinin rengi her grafikte sabittir (NASA mavi, CALCE turuncu, Severson yeşil, sentetik sarı). Palet renk körlüğü denetiminden geçirilmiştir.
- **Tablo karşılığı:** Her grafiğin tablosu da yazılır; renk tek başına bilgi taşımaz.
- **Eksen:** İki ölçek tek grafikte birleştirilmez.

## Dışlama politikası: EDA eleme yapmaz

`exclusion_policy: report_only` zorunludur; başka bir değer verilirse araç hata verir.

- **Dışlamaların yeri:** Yalnız iki katmanda, belgelenmiş kurallarla yapılır:
  - adaptör katmanı (#5–#7): kopya dosyalar, yazarların gerekçeli hücre listeleri, geçersiz ölçümler;
  - hedef katmanı (#8): referans kapasitesi olmayan hücreler ve `LABEL_EXCLUDE_FLAGS` bayraklı döngüler.
- **Kayıt:** Her dışlama `exclusions` tablosunda düzey, kayıt, gerekçe ve yapılan işlemle izlenir.
- **Eşik ihlalleri:** `configs/eda.yaml` → `quality` eşiklerini aşan hücreler yalnız **uyarı** alır ("rapor edildi, dışlanmadı"). Analizde kalırlar.
  - Eşikler: en az 20 geçerli döngü, en çok %10 eksik kapasite, en çok %20 bayraklı döngü, medyanın 10 katını aşan örnekleme boşlukları.
  - Bu eşikler veri görülmeden sabitlendi. Sonuçlara bakılarak değiştirilmez; değişirse yeni karar kimliğiyle kaydedilir.

## Karar kaydı

EDA'dan doğan her karar `configs/eda.yaml` → `decisions` altına kimlik, tarih, karar, gerekçe ve **dayanak** ile yazılır.

- **İzinli dayanaklar:** `source_development` (kaynak eğitim/doğrulama hücreleri), `metadata` (etiketsiz kapsam) ve `documentation` (yayımlanmış açıklamalar).
- **Reddedilen dayanaklar:** `test` veya `target_labels`. Bu durumda yapılandırma yüklenmez.
- **Rapordaki karşılığı:** Kararlar her senaryonun `decisions.md` dosyasına erişim günlüğü ve split kimliğiyle birlikte kopyalanır. Bu dosya "analizden doğan kararlar test verisine bakılmadan alındı" kabul kriterinin kaydıdır.

## Etkenler birlikte değişiyor

Üç veri seti birçok bakımdan aynı anda farklıdır. Değerler adaptörlerin yazdığı, kaynak belgelerine dayanan meta verilerdir. `coverage/confounding.md` bu tabloyu veriden yeniden üretir.

| Etken | NASA PCoE | CALCE CS2 | MIT-Stanford (Severson) |
|---|---|---|---|
| Kimya | belirtilmemiş (tahmin edilmez) | LCO | LFP |
| Biçim | 18650 silindirik | prizmatik | 18650 silindirik |
| Nominal kapasite | 2 Ah | 1,1 Ah | 1,1 Ah |
| Ortam sıcaklığı | çoğunlukla 24 °C; bazı gruplarda 4 °C ve 43–44 °C | belirtilmemiş | 30 °C (oda) |
| Şarj | CC-CV 1,5 A → 4,2 V | CC-CV 0,5C → 4,2 V | hızlı şarj politikaları (3,6C–8C, çok adımlı) |
| Deşarj | doğrulanmış 4 hücrede 2 A sabit akım, hücreye göre 2,2–2,7 V kesme (diğer gruplarda 1–4 A) | 0,5C veya 1C → 2,7 V (ana deney) | 4C → 2,0 V |
| Kayıt uzunluğu (yayımlanmış açıklamalar) | ~130–170 deşarj döngüsü (doğrulanmış 4 hücre) | yüzlerce ile binin üstünde döngü | ~150–2300 döngü (makale) |

**Sonuçlar:**

1. **Ayrıştırılamazlık:** Kimya, biçim ve deşarj rejimi her veri setinde (neredeyse) sabit, veri setleri arasında farklı. Bir modelin NASA'dan Severson'a aktarımda başarısız olması kimya farkına, hızlı şarja, sıcaklığa veya ölçüm düzenine atfedilemez. Bu etkenler veri seti kimliğiyle **tamamen karışıktır**; tek bir etkenin etkisi bu verilerle ayrıştırılamaz.
2. **Veri seti içi incelenebilecekler:** NASA'da ortam sıcaklığı, Severson'da şarj politikası ve CALCE'de deşarj akımı (0,5C ve 1C grupları). Bunlarla yalnız o veri seti içinde koşullu analiz yapılabilir. Örnek: "aynı kimyada hızlı şarj ömrü nasıl etkiliyor".
3. **SOH ölçeği:** SOH nominal kapasiteye göre tanımlıdır (#8). NASA'da 2 Ah nominal ile başlangıç kapasitesi arasındaki fark, başlangıç SOH dağılımını kaydırır. `initial_capacity.png` bu kaymayı gösterir; düzeltme yapılmaz, `early_reference` duyarlılık analizi (#8) ayrıca raporlanır.
4. **Öznitelik kapsamı:** Sensör ve alan kapsamı veri setleri arasında farklıdır; örneğin CALCE'de hücre sıcaklığı yalnız bazı dosyalarda var, NASA'da direnç EIS ile ölçülüyor, Severson'da DC darbe ile. Ortak öznitelik kümesi (#11) yalnız tüm kaynak *ve* hedeflerde tanımlı alanlardan kurulmalıdır. Hangi alanın hangi veri setinde bulunduğu `docs/feature_availability.md` ve `coverage/coverage.md`'dedir.

> Durum:
>
> - **Hazır olanlar:** Araç, testler (24) ve mutasyon denetimi. Şu bozulmaların her biri en az bir testi kırıyor:
>   - test hücrelerinin sızması
>   - kapsamın kapasite okuması
>   - dayanak ve politika denetimlerinin kaldırılması
>   - uyarılı hücrelerin düşürülmesi
>   - örnekleme aralığının döngü sınırını aşması
>   - erişim günlüğü denetiminin kaldırılması
>   - aile filtresinin kaldırılması
>   - bayrak sayımının ters çevrilmesi
>   - karışıklık hükmünün bozulması
> - **Beklenenler:** Gerçek verinin `reports/eda/` çıktıları, veri indirildikten sonra `python -m src.analysis.eda run` ile üretilecek. Yukarıdaki tablo kaynak belgelerinden derlenmiştir; veri geldiğinde `coverage/confounding.md` ile karşılaştırılmalıdır.
