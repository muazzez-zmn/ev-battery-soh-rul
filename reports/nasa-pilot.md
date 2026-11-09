# NASA geliştirme pilotu

Bu rapor `scripts/report_pilot.py` ile deney dosyalarından üretilmiştir.
Sonuçlar dört NASA hücresine aittir; dış veri seti veya gerçek EV paketi doğrulaması değildir.

## Sonuçlar

Üç seed (42, 123, 2026) ortalaması; her hücre eşit ağırlıklı. SOH hatası yüzde puan, RUL hatası döngü birimindedir.

| Görev | Model | Makro MAE | Makro RMSE |
|---|---|---:|---:|
| rul_cycles | mean | 18.3944 | 21.7893 |
| rul_cycles | rf | 12.8183 | 14.1869 |
| rul_cycles | xgb | 11.7763 | 12.7845 |
| soh_pct | mean | 8.6137 | 9.8244 |
| soh_pct | rf | 3.1510 | 3.7057 |
| soh_pct | xgb | 3.1276 | 3.6245 |

## Hücre ve EOL özeti

| Hücre | Deşarj sayısı | İlk %80 geçişi |
|---|---:|---:|
| B0005 | 168 | 75 |
| B0006 | 168 | 63 |
| B0007 | 168 | 86 |
| B0018 | 132 | 45 |

## Yorum ve sınırlamalar

- 636 deşarj kaydı işlendi; önceki şarjı olmayan üç kayıt SOH deneyine girmedi. SOH değerlendirmesi 633, RUL değerlendirmesi 265 satır içerir.
- Kalite günlüğünde ayrıca B0018'in bir geçersiz şarj kaydı bulunur; sonraki geçerli şarj onu değiştirdiğinden ek bir deşarj dışlanmaz.
- Mean sabit eğitim ortalamasıdır. RF ve XGBoost sabit ayarlı geliştirme modelleridir; kapsamlı model seçimi yapılmadı.
- XGBoost'ta stokastik alt örnekleme kapalıdır; farklı seed'lerde aynı sonuç beklenir. Seed tekrarları yeni bağımsız hücreler değildir.
- RUL yalnız ilk %80 eşik geçişinden önce değerlendirilir. %70 özgün NASA eşiğiyle yayınlanan skorlarla doğrudan kıyaslanamaz.
- Nominal kapasite referansı, şarj protokolü ve döngü yaşı sonuçları etkileyebilir. Kimyalar arası genelleme çıkarımı yapılamaz.
- Demo modelinin tüm pilot hücrelerle eğitilmesi, burada raporlanan hücre-dışı test tahminlerinden ayrı bir işlemdir.

## Tekrar üretim

README komutlarını çalıştırın; her koşuda yeni çıktı klasörü seçin. `scripts/report_pilot.py` varsayılan v2 koşusunu okur.
Ham verinin kaynağı: [NASA PCoE](https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/).
B. Saha ve K. Goebel (2007), Battery Data Set, NASA Ames Research Center.
