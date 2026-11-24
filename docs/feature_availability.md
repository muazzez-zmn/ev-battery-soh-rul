# Veri setine göre kullanılabilir sinyaller

Öznitelik çıkarımı (#11) yalnız bu tabloda "var" olan sinyalleri **ortak öznitelik** olarak kullanabilir. Bir veri setinde olmayan sinyal için sahte değer üretilmez; o öznitelik ya veri setine özgü kalır ya da eksiklik maskesiyle (`missingness_mask`) işaretlenir.

| Sinyal | NASA (#5) | CALCE CS2 (#6) | MIT-Stanford (#7) |
|---|---|---|---|
| Gerilim ve akım zaman serisi | Var | Var | Var (`cycles.t/I/V`; birimler veriden doğrulanır) |
| Deşarj kapasitesi (SOH etiketi) | `Capacity` alanı | Kapasite sütunu; yoksa akım integrali | `summary.QDischarge` |
| Şarj kapasitesi | Akım integrali | Kapasite sütunu; yoksa akım integrali | `summary.QCharge` |
| Hücre sıcaklığı | Var (`Temperature_measured`) | Sütun varsa okunur; yoksa null | `summary.Tavg/Tmax/Tmin`, `cycles.T` |
| Ortam sıcaklığı | Kayıt başına | Belirtilmemiş, null | 30 °C (deney koşulu) |
| İç direnç | EIS `Re`, `Rct` (yalnız empedans ölçümlerinde) | Arbin `Internal_Resistance` (DC darbe), değer varsa | `summary.IR` (DC darbe; 30 ms, 2018-04-12'de 33 ms) |
| Mutlak zaman (UTC) | Yok (saat dilimi bilinmiyor) | Yok (saat dilimi bilinmiyor) | Yok |
| Döngü içi süreler | Var | Var | Şarj süresi (`summary.chargetime`, dk → s) |
| Enterpolasyonlu deşarj eğrileri | Yok | Yok | `Qdlin`, `Tdlin`, `discharge_dQdV` (yalnız bu veri setine özgü) |
| Toplam ömür (`cycle_life`) | Yok | Yok | Yalnız hedef tarafında (`severson_cell_manifest.csv`); öznitelik olarak kullanılmaz |

## Notlar

- **EIS ile DC darbe direnci aynı değişken değildir.** Şemada `method` sütunu bunları ayırır (#4). Veri setleri arası ortak öznitelikte direnç kullanılacaksa yalnız aynı yöntem karşılaştırılır.
- **CALCE sıcaklık ve direnç satırları gerçek veriyle güncellenecek.** Bu satırlar, adaptör raporundaki "Sıcaklık sütunu" ve "direnç" alanlarına göre güncellenir (`python -m src.data.adapters.calce report`).
- **MIT-Stanford birim çıkarımı:** Zaman ve akım birimleri (dakika/saniye, C-oranı/amper) adaptör raporunda veriden doğrulanır (`python -m src.data.adapters.severson report`).
