# Elektrikli Araç Bataryalarında SOH ve RUL Tahmini

Makine öğrenmesi ve derin öğrenme modellerinin farklı veri setlerinde genelleme başarısını inceleyen bilgisayar mühendisliği tasarım çalışması.

> Durum: Araştırma ve geliştirme planı hazırdır. Henüz model eğitimi veya deney sonucu bulunmamaktadır.

## Amaç

Random Forest, XGBoost, LSTM ve Transformer modellerini NASA PCoE, CALCE CS2 ve MIT-Stanford/Severson verilerinde karşılaştırmak; hücre bazlı doğrulama ve veri setleri arası transfer deneyleriyle SOH/RUL başarısını ölçmek.

## İş planı

Her issue amaç, yapılacaklar, kabul kriterleri, bağımlılıklar ve kaynaklar içerir.
Başlıklardaki **P0** temel/öncelikli işi, **P1** sonraki aşamayı, **P2** isteğe bağlı genişletmeyi belirtir. P1 işleri de hedeflenen tam teslimin parçasıdır.

| Aşama | İşler | Beklenen çıktı |
|---|---|---|
| Araştırma ve altyapı | #1–#3 | Kapsam, literatür matrisi, ortam ve kaynak manifesti |
| Veri hazırlama | #4–#7 | Ortak şema ve üç veri adaptörü |
| Deney tasarımı | #8–#12 | Hedef tanımları, sızıntısız split, öznitelikler ve baseline |
| Modelleme | #13–#15 | RF, XGBoost, LSTM ve Transformer |
| Genelleme ve analiz | #16–#18 | Transfer matrisi, ablasyon ve hata analizi |
| Demo ve rapor | #19–#21 | FastAPI, Streamlit ve bilimsel rapor |

### Ayrıntılı görevler

- [ ] [#1 [P0][Araştırma] Araştırma soruları, kapsam ve literatür karşılaştırma matrisi](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/1)
- [ ] [#2 [P0][Altyapı] Tekrarlanabilir Python proje yapısı ve deney kayıt altyapısı](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/2)
- [ ] [#3 [P0][Veri] Veri edinme, kaynak doğrulama ve kullanım koşulları envanteri](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/3)
- [ ] [#4 [P0][Veri] Ortak batarya veri şeması ve birim sözleşmesi](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/4)
- [ ] [#5 [P0][Veri] NASA Battery Aging veri adaptörü ve kalite kontrolleri](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/5)
- [ ] [#6 [P0][Veri] CALCE CS2 veri adaptörü ve protokol gruplaması](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/6)
- [ ] [#7 [P0][Veri] MIT-Stanford/Severson adaptörü, batch ve hücre kimliği doğrulaması](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/7)
- [ ] [#8 [P0][Yöntem] SOH, EOL ve RUL hedefleri ile sansürleme politikasını tanımla](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/8)
- [ ] [#9 [P0][Yöntem] Hücre bazlı ayrım ve sızıntısız deney protokolü](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/9)
- [ ] [#10 [P1][Analiz] Keşifsel analiz ve veri setleri arasındaki dağılım farkları](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/10)
- [ ] [#11 [P0][Öznitelik] Ortak ve veri setine özgü öznitelik çıkarımı](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/11)
- [ ] [#12 [P0][Model] Basit referans modelleri ve ortak değerlendirme fonksiyonları](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/12)
- [ ] [#13 [P0][Model] Random Forest ve XGBoost SOH/RUL modelleri](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/13)
- [ ] [#14 [P0][Derin öğrenme] LSTM için geçmiş döngü pencereleri ve eğitim akışı](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/14)
- [ ] [#15 [P1][Derin öğrenme] Kompakt Transformer modeli ve LSTM ile adil karşılaştırma](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/15)
- [ ] [#16 [P0][Deney] Veri setleri arası sıfır uyarlamalı genelleme benchmark'ı](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/16)
- [ ] [#17 [P2][Genişletme] Az hedef verisiyle uyarlama ve ablasyon deneyleri](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/17)
- [ ] [#18 [P1][Analiz] Hata analizi, güven aralıkları ve model açıklanabilirliği](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/18)
- [ ] [#19 [P1][Uygulama] Model paketi ve FastAPI tahmin servisi](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/19)
- [ ] [#20 [P1][Uygulama] Streamlit web demosu ve kullanıcı senaryoları](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/20)
- [ ] [#21 [P0][Rapor] Bilimsel rapor, SKA değerlendirmesi ve teslim paketi](https://github.com/muazzez-zmn/ev-battery-soh-rul/issues/21)

## Bilimsel tasarım ilkeleri

- Aynı fiziksel hücrenin pencereleri eğitim ve test arasında bölünmez.
- Ön işleme yalnız eğitim verisine fit edilir; hedef test model seçimine katılmaz.
- SOH için kullanılan kapasite etiketi doğrudan model girdisine verilmez.
- Ortak EOL eşiği, Q_ref tanımı ve sansürlü hücre politikası deney öncesi sabitlenir.
- Sıfır uyarlama ile hedef verisi kullanan uyarlama ayrı raporlanır.
- Kimya, protokol ve laboratuvar farkları birlikte değiştiğinden saf kimya etkisi iddia edilmez.
- Laboratuvar hücrelerinden elde edilen sonuçlar gerçek EV paketlerinde doğrulanmış güvenlik veya ikinci ömür onayı değildir.

## Sürdürülebilir Kalkınma Amaçları

**Ana amaç: SKA 7 — Erişilebilir ve Temiz Enerji.** İlişkili amaçlar: SKA 9, 11, 12 ve 13.
Batarya verimliliği, kestirimci bakım ve atık azaltımına olası katkılar tartışılacak; doğrudan ölçülmeyen karbon/atık kazanımları elde edilmiş sonuç gibi sunulmayacaktır.

## Kaynaklar

- [NASA PCoE veri deposu](https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/)
- [CALCE veri açıklamaları ve atıf koşulları](https://web.calce.umd.edu/batteries/data/)
- [Severson ve ark. (2019)](https://doi.org/10.1038/s41560-019-0356-8)
- [Yazarların veri işleme kodu](https://github.com/rdbraatz/data-driven-prediction-of-battery-cycle-life-before-capacity-degradation)
- [scikit-learn: veri sızıntısı](https://scikit-learn.org/stable/common_pitfalls.html)
- [GroupKFold](https://scikit-learn.org/stable/modules/generated/sklearn.model_selection.GroupKFold.html)
- [XGBoost parametreleri](https://xgboost.readthedocs.io/en/stable/parameter.html)
- [PyTorch LSTM](https://docs.pytorch.org/docs/stable/generated/torch.nn.LSTM.html)
- [PyTorch TransformerEncoder](https://docs.pytorch.org/docs/stable/generated/torch.nn.TransformerEncoder.html)
- [Birleşmiş Milletler SKA](https://sdgs.un.org/goals)

Veri ve kod kullanım koşulları ayrı değerlendirilir. Ham veri bu depoya eklenmez. CALCE atıf koşulları ve Severson modelleme kodunun lisans notu #3 kapsamında belgelenir.
