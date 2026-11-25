# app/

| Uygulama | Yer | Not |
|---|---|---|
| FastAPI tahmin servisi (#19) | `app/api.py` | Sözleşme ve örnekler: `docs/api.md` |
| Web uygulaması (#20) | `web/` (Next.js) | Araç sahibine yönelik bilgilendirme, değerlendirme ve bakım sayfaları; araştırma bölümünde hücre verisiyle tahmin |

Bu klasördeki uygulamalar bilimsel deney akışının parçası değildir. Yalnız `src/serve/package.py` ile sunucu tarafında üretilmiş model paketlerini yükler; kullanıcıdan model dosyası kabul etmez.
