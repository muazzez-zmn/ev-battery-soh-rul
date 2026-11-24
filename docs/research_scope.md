# Araştırma Kapsamı, Görev Tanımları ve Hipotezler

> Plan kimliği: PLAN-01 · İlgili issue: #1
> Bu belge deney sonucu içermez; deney öncesi sabitlenen kapsamı ve sınanacak hipotezleri tanımlar.

## 1. Ana iddia ve sorulması gereken soru

Literatürde batarya SOH/RUL modelleri çoğunlukla **tek bir veri seti içinde** (aynı laboratuvar, aynı hücre tipi, aynı protokol ailesi) eğitilip test edilir. Bu çalışmanın sorusu şudur:

> **Bir veri setinde ölçülen tahmin başarısı, başka bir veri setine (farklı laboratuvar, hücre, kimya ve çevrim protokolü) aktarıldığında korunur mu?**

İddia ölçülebilir hale getirilir: her model için *veri seti içi* (in-domain) hata ile *veri setleri arası sıfır uyarlamalı* (zero-shot cross-domain) hata aynı metrikle, aynı hedef tanımıyla ve hücre bazlı ayrımla raporlanır. İkisi arasındaki fark **genelleme açığı** olarak tanımlanır:

```
genelleme_açığı(model, kaynak → hedef) = hata(kaynak → hedef) − hata(hedef → hedef)
```

## 2. Görev tanımları

Üç görev birbirinden ayrı tutulur. Girdi ufku, hedef ve metrikler görev bazında farklıdır ve sonuçlar görevler arasında karşılaştırılmaz.

| Kod | Görev | Girdi | Çıktı | Tahmin anı |
|---|---|---|---|---|
| **T1** | SOH kestirimi | *t* döngüsündeki (veya kısa geçmişteki) gerilim/akım/sıcaklık/süre öznitelikleri | SOH(*t*) = Q(*t*) / Q_ref | Her döngü |
| **T2** | Çevrimiçi RUL tahmini | 1…*t* döngülerinden türetilen geçmiş pencere | RUL(*t*) = EOL − *t* (döngü) | Ömür boyunca her döngü |
| **T3** | Erken toplam ömür tahmini | Yalnızca ilk *N* döngü (varsayılan N = 100; ablasyonda N ∈ {20, 50, 100}) | Toplam döngü ömrü (EOL) | *N*. döngüden sonra tek sefer |

Ortak kurallar (ayrıntıları #8 ve #9'da sabitlenecek):

- **Q_ref** ve **EOL eşiği** (varsayılan: SOH = %80) tüm veri setleri için deney öncesi sabitlenir; veri setine göre farklı eşik kullanılırsa ayrı raporlanır.
- SOH etiketi için kullanılan kapasite değeri **doğrudan model girdisine verilmez** (hedef sızıntısı).
- EOL eşiğine ulaşmayan hücreler **sansürlü** kabul edilir; T2/T3 eğitim ve testinde nasıl ele alınacağı #8'de belirlenir.
- Ayrım **hücre bazlıdır**: aynı fiziksel hücreye ait pencereler eğitim ve test arasında bölünmez (#9).

## 3. Veri setleri (özet)

Ayrıntılı envanter, lisans ve atıf koşulları #3 kapsamında `docs/` altında belgelenecektir. Aşağıdaki bilgiler deney öncesi beklentidir ve #3'te kaynağından doğrulanacaktır.

| Veri seti | Kaynak | Hücre / kimya (doğrulanacak) | Not |
|---|---|---|---|
| NASA PCoE Battery Aging | NASA Ames Prognostics Center of Excellence | 18650 Li-ion; katot kimyası veri açıklamasında açıkça belirtilmemiş olabilir → *bilinmiyor* olarak işaretlenecek | Az sayıda hücre, farklı ortam sıcaklıkları, EIS ölçümleri |
| CALCE CS2 | University of Maryland CALCE | LiCoO₂ katotlu prizmatik hücre (doğrulanacak) | Farklı deşarj akımı protokolleri; atıf koşulu var |
| MIT-Stanford / Severson | Severson ve ark. (2019) | LFP/grafit A123 APR18650M1A (doğrulanacak) | 124 hücre, çok sayıda hızlı şarj politikası, üç batch |

## 4. Araştırma soruları ve sınanabilir hipotezler

Her hipotez; görev, metrik ve karar kuralı ile birlikte yazılmıştır. Karar kuralları, hücre bazlı tekrarlı ayrımlar (veya bootstrap) üzerinden elde edilen güven aralıklarıyla (#18) değerlendirilir. Hiçbir hipotez sonuç elde edilmeden "doğrulandı" olarak raporlanmaz.

### AS1 — Veri seti içi başarı, aktarım başarısını öngörür mü?

- **H1.1:** Tüm modellerde, sıfır uyarlamalı veri setleri arası hata, hedef veri seti içindeki hatadan büyüktür (genelleme açığı > 0). *Karar:* açığın %95 güven aralığı 0'ı içermiyorsa desteklenir.
- **H1.2:** Veri seti içi sıralama (en iyi → en kötü model), veri setleri arası sıralamayla aynı değildir. *Karar:* iki sıralama arasındaki Kendall τ değeri raporlanır; τ < 1 ve güven aralığı geniş ise "veri seti içi başarı aktarımı garanti etmez" yorumu yapılır.

### AS2 — Random Forest (RF)

- **H2.1:** Elle tasarlanmış ortak öznitelikler (#11) ile RF, T1'de veri seti içinde basit referans modellerden (#12) daha düşük RMSE verir.
- **H2.2:** RF, eğitim aralığı dışındaki hedef değerlere ekstrapolasyon yapamadığı için (ağaç çıktısı yaprak ortalamalarıyla sınırlıdır), hedef veri setinin SOH/RUL aralığı kaynakla örtüşmediğinde aktarım hatası belirgin şekilde artar. *Ölçüm:* hata, hedef değerin kaynak eğitim aralığı içinde/dışında olmasına göre ayrı raporlanır.

### AS3 — XGBoost

- **H3.1:** XGBoost, veri seti içinde T1 ve T3'te RF ile aynı veya daha iyi başarı gösterir.
- **H3.2:** XGBoost'un veri seti içi avantajı, veri setleri arası aktarımda korunmaz veya azalır (daha esnek model → kaynağa daha fazla uyum). *Karar:* XGBoost − RF hata farkının veri seti içi ve arası güven aralıkları karşılaştırılır.

### AS4 — LSTM

- **H4.1:** Geçmiş döngü pencereleriyle (#14) eğitilen LSTM, T2'de tek döngülük öznitelik kullanan ağaç modellerine göre daha düşük RUL hatası verir; bu avantaj pencere uzunluğu arttıkça büyür.
- **H4.2:** Hücre sayısı az olan veri setlerinde (NASA, CALCE) LSTM'in varyansı (tekrarlar arası hata dağılımı) ağaç modellerinden yüksektir.

### AS5 — Küçük (kompakt) Transformer

- **H5.1:** Parametre sayısı LSTM ile eşleştirilmiş küçük bir Transformer, aynı pencere ve aynı eğitim bütçesiyle (#15), T2'de LSTM'den anlamlı derecede farklı bir başarı göstermez. (Sıfır hipotez: fark yoktur.)
- **H5.2:** Küçük veri rejiminde (az hücre) Transformer, LSTM'e göre daha fazla aşırı uyum gösterir; doğrulama–test farkı daha büyüktür.

### AS6 — Uyarlama (isteğe bağlı, #17)

- **H6.1:** Hedef veri setinden az sayıda hücre (k ∈ {1, 2, 4}) ile ince ayar, sıfır uyarlamaya göre hatayı düşürür. Sıfır uyarlama ve uyarlamalı sonuçlar **ayrı** tablolarda raporlanır.

## 5. Sınırlar ve geçerlilik tehditleri

1. **Kimya etkisi ayrıştırılamaz.** Üç veri seti arasında kimya (ör. LCO ve LFP), hücre formatı, üretici, laboratuvar, çevrim protokolü, C-oranı, sıcaklık ve ölçüm cihazı **birlikte** değişmektedir. Bu nedenle veri setleri arası performans farkı yalnızca kimyaya atfedilemez. Çalışmada "saf kimya etkisi" iddia edilmez; bulgular "veri seti / alan kayması etkisi" olarak yorumlanır.
2. **Laboratuvar hücresi ≠ EV paketi.** Tüm veriler kontrollü laboratuvar koşullarında tek hücrelerden elde edilmiştir. Gerçek EV paketlerinde hücreler arası dengesizlik, termal gradyanlar, düzensiz sürüş profilleri, kısmi şarj/deşarj ve BMS kısıtları bulunur. Bu çalışmadaki sonuçlar **gerçek EV paketleri için doğrulama, güvenlik onayı veya ikinci ömür sertifikasyonu değildir**.
3. **Az hücre sayısı.** NASA ve CALCE'de hücre sayısı azdır; hücre bazlı ayrım sonrası test kümesi küçük kalır. Sonuçlar tekrarlı ayrımlar ve güven aralıklarıyla verilir, tek bir ayrımın sonucu genellenmez.
4. **Literatür sonuçları doğrudan sıralanmaz.** Yayınlar farklı veri alt kümeleri, EOL eşikleri, girdi ufukları, ayrım yöntemleri ve metrikler kullandığından `literature_matrix.csv` içindeki sayısal sonuçlar **birbiriyle veya bu çalışmanın sonuçlarıyla doğrudan karşılaştırılmaz/sıralanmaz**. Matris yalnızca tasarım kararlarını konumlandırmak için kullanılır.
5. **Hedef sızıntısı riski.** Kapasite tabanlı öznitelikler SOH hedefiyle neredeyse özdeş olabilir; #8 ve #11'de hangi özniteliklerin yasak olduğu açıkça listelenir.

## 6. Kapsam: zorunlu ve isteğe bağlı

### Zorunlu kapsam (teslimin parçası)

- T1, T2 ve T3 görev tanımları; ortak Q_ref, EOL ve sansürleme politikası (#8)
- Üç veri seti için ortak şema ve adaptörler (#4–#7)
- Hücre bazlı, sızıntısız deney protokolü (#9)
- Ortak ve veri setine özgü öznitelikler (#11)
- Basit referans modeller ve ortak değerlendirme fonksiyonları (#12)
- RF, XGBoost (#13), LSTM (#14) ve kompakt Transformer (#15)
- Veri seti içi ve sıfır uyarlamalı veri setleri arası benchmark matrisi (#16)
- Hata analizi ve güven aralıkları (#18)
- Bilimsel rapor ve SKA değerlendirmesi (#21)

### İsteğe bağlı genişletmeler

- Az hedef verisiyle uyarlama ve ablasyon deneyleri (#17, P2)
- Açıklanabilirlik analizlerinin genişletilmesi (ör. SHAP; #18'in temel kısmı dışında)
- FastAPI tahmin servisi (#19) ve Streamlit demosu (#20) — teslim planında yer alır ancak bilimsel iddiaların parçası değildir
- Fizik bilgili modeller, EIS tabanlı öznitelikler, ek veri setleri (ör. saha verisi) — bu çalışmanın kapsamı dışında, gelecek çalışma olarak not edilir

### Kapsam dışı

- Gerçek EV paketi veya saha verisiyle doğrulama
- Güvenlik, garanti veya ikinci ömür kararları için kullanılabilir bir sistem iddiası
- Doğrudan ölçülmeyen karbon/atık kazanımlarının sayısal olarak raporlanması

## 7. Literatür karşılaştırma matrisi

`docs/literature_matrix.csv` en az 12 çalışmayı şu sütunlarla özetler:

| Sütun | Açıklama |
|---|---|
| `id` | Kısa anahtar (ilk yazar + yıl) |
| `yazarlar`, `yil`, `baslik`, `yayin_yeri` | Künye |
| `doi` | Kalıcı bağlantı (`https://doi.org/...`) |
| `gorev` | T1 / T2 / T3 / diğer |
| `veri_seti` | Kullanılan veri seti(leri) |
| `kimya` | Katot/anot kimyası |
| `hucre_sayisi` | Kullanılan hücre sayısı |
| `girdi_ufku` | Modelin gördüğü geçmiş (ör. ilk 100 döngü, tek döngü, pencere) |
| `eol_esigi` | Ömür sonu tanımı |
| `ayrim_yontemi` | Eğitim/test ayrımı (hücre bazlı, döngü bazlı, rastgele vb.) |
| `model` | Kullanılan model(ler) |
| `metrik` | Raporlanan metrik(ler) |
| `bu_calismayla_ilgisi` | Bu çalışmadaki hangi karara katkı sağladığı |
| `dogrulama_durumu` | Alanların hangi kaynaktan doldurulduğu |

Değer sözleşmesi:

- **`bilinmiyor`**: Yayında bildirilmemiş veya açıkça belirtilmemiş.
- **`doğrulanacak`**: Değer henüz tam metinden kontrol edilmemiştir; tam metin okumasında doldurulacak veya `bilinmiyor` olarak işaretlenecektir.
- **`uygulanamaz`**: Çalışmanın türü gereği anlamsız (ör. derleme makalesinde model).

Matriste kasıtlı olarak bir "sonuç sıralaması" sütunu yoktur (bkz. Bölüm 5, madde 4).

## 8. Yöntem kaynakları

- Breiman, L. (2001). Random Forests. *Machine Learning*, 45, 5–32. https://doi.org/10.1023/A:1010933404324
- Chen, T., & Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. *KDD '16*. https://doi.org/10.1145/2939672.2939785
- Hochreiter, S., & Schmidhuber, J. (1997). Long Short-Term Memory. *Neural Computation*, 9(8), 1735–1780. https://doi.org/10.1162/neco.1997.9.8.1735
- Vaswani, A. ve ark. (2017). Attention Is All You Need. *NeurIPS 2017*. https://arxiv.org/abs/1706.03762
- scikit-learn: Common pitfalls — data leakage. https://scikit-learn.org/stable/common_pitfalls.html
- scikit-learn: GroupKFold. https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html
