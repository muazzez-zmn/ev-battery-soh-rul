# Veri setine göre kullanılabilir sinyaller

Öznitelik çıkarımı (#11) yalnız bu tabloda "var" olan sinyalleri **ortak öznitelik** olarak kullanabilir. Bir veri setinde olmayan sinyal için sahte değer üretilmez; o öznitelik ya veri setine özgü kalır ya da eksiklik maskesiyle (`missingness_mask`) işaretlenir.

| Sinyal | NASA (#5) | CALCE CS2 (#6) | MIT-Stanford (#7) |
|---|---|---|---|
| Gerilim ve akım zaman serisi | Var | Var | Var (beklenen) |
| Deşarj kapasitesi (SOH etiketi) | `Capacity` alanı | Kapasite sütunu; yoksa akım integrali | Var (beklenen) |
| Şarj kapasitesi | Akım integrali | Kapasite sütunu; yoksa akım integrali | Var (beklenen) |
| Hücre sıcaklığı | Var (`Temperature_measured`) | Sütun varsa okunur; yoksa null | Var (beklenen) |
| Ortam sıcaklığı | Kayıt başına | Belirtilmemiş, null | 30 °C (beklenen) |
| İç direnç | EIS `Re`, `Rct` (yalnız empedans ölçümlerinde) | Arbin `Internal_Resistance` (DC darbe), değer varsa | DC darbe (beklenen) |
| Mutlak zaman (UTC) | Yok (saat dilimi bilinmiyor) | Yok (saat dilimi bilinmiyor) | Belirlenecek |
| Döngü içi süreler | Var | Var | Var (beklenen) |

## Notlar

- **EIS ile DC darbe direnci aynı değişken değildir.** Şemada `method` sütunu bunları ayırır (#4). Veri setleri arası ortak öznitelikte direnç kullanılacaksa yalnız aynı yöntem karşılaştırılır.
- **CALCE sıcaklık ve direnç satırları gerçek veriyle güncellenecek.** Bu satırlar, adaptör raporundaki "Sıcaklık sütunu" ve "direnç" alanlarına göre güncellenir (`python -m src.data.adapters.calce report`).
- **MIT-Stanford sütunu #7'de doğrulanacak.**
