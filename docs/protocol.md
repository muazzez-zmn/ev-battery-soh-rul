# İlk NASA geliştirme deneyi

Bu sürüm dört NASA hücresiyle veri hattını doğrular. CALCE/MIT transfer testi veya nihai bilimsel sonuç değildir.

## Tahmin anı ve girdiler

Her deşarjın öncesindeki en son şarj kaydı kullanılır; bir şarj ikinci bir deşarja taşınmaz. Empedans kayıtları döngü sayılmaz. Fiziksel döngü yerine bu pilotta **deşarj sıra numarası** kullanılır ve kaynak kayıt indeksi ayrıca korunur. Kaynak dosyalar ayrı SHA-256 değerleriyle izlenir.

Girdiler: deşarj sıra numarası, önceki şarjın süresi, voltaj ortalaması/standart sapması, mutlak akım ortalaması ve maksimum sıcaklığı. Bu küme NASA pilotuna özeldir; CALCE/MIT ortak özellik kümesi değildir. İstatistikler örnek bazlıdır, zaman ağırlıklı değildir. Sensör örnekleme farkı transfer çalışmasında incelenmelidir.

## Etiketler

SOH = 100 × deşarj kapasitesi / 2 Ah nominal kapasite. Bu nominal kapasite yalnız B0005, B0006, B0007, B0018 pilotu için geçerlidir. İlk ölçümü referans alma ile sonuçlar karıştırılmaz. SOH 100'ü geçerse kırpılmaz.

EOL: SOH'nin ilk kez **%80 veya altına** indiği gözlenmiş deşarj. Kalıcı eşik geçişi değildir; kapasite toparlanması EOL'yi geriye dönük değiştirmez. RUL = EOL sıra numarası − mevcut sıra numarası, yalnız EOL öncesinde tanımlıdır. EOL gözlenmemişse sağdan sansürleme uygulanır; son ölçüm EOL yapılmaz. Bu hücrelerin SOH verisi kullanılır, RUL regresyon değerlendirmesi yapılmaz. Bu dışlama RUL seçim yanlılığı yaratabilir.

## Deney

Her seferinde bir hücre tamamen testte bırakılır (leave-one-cell-out). Ön işleme eğitim hücrelerine fit edilir. Modeller: eğitim ortalaması, RF ve XGBoost. Parametreler geliştirme pilotu için sabittir; test sonuçlarıyla hiperparametre araması yoktur. Seed listesi: 42, 123, 2026. Eğitimde her hücrenin toplam ağırlığı eşittir. Ana skor önce hücre başına hesaplanır sonra hücreler eşit ağırlıkla ortalanır. SOH MAE/RMSE yüzde puan, RUL MAE/RMSE deşarj çevrimi birimindedir.

Farklı seed sonuçları bağımsız hücre sayısını artırmaz. Dört hücre ve tek laboratuvar nedeniyle genelleme iddiası yapılamaz. Bu pilot sonuçlarına bakılabilir; gelecekteki MIT dış test kümesi model seçimi için açılmamalıdır.

## Kaynaklar

- [NASA veri deposu](https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/)
- [NASA ölçüm açıklaması](https://data.nasa.gov/dataset/li-ion-battery-aging-datasets)
- [scikit-learn veri sızıntısı ilkeleri](https://scikit-learn.org/stable/common_pitfalls.html)

Ham veri depoya eklenmez. İndirilen kaynak ve dosyaların özetleri yerel manifestte bulunur. Kod lisansı, veri kullanım koşullarından bağımsızdır; bu ilk sürümde lisans atanmamıştır.
