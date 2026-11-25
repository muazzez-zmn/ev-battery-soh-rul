# reports/eda/ — keşifsel analiz çıktıları (#10)

Bu klasör `python -m src.analysis.eda run` ile doldurulur. Yöntem ve kurallar: [`docs/eda.md`](../../docs/eda.md).

- `index.md`: giriş sayfası.
- `coverage/`: etiketsiz kapsam, karışıklık tablosu ve adaptör dışlamaları.
- `<senaryo>/`: yalnız o senaryonun kaynak eğitim + doğrulama hücrelerinden üretilen dağılımlar, kalite tabloları, dışlamalar ve karar kaydı.

> Henüz gerçek veriyle üretilmedi. Veri seti dosyaları indirildikten sonra şu komutları çalıştırın:
>
> ```bash
> python -m src.data.acquire download
> python -m src.analysis.eda run
> ```
>
> Çıktıyı (Markdown, CSV ve küçük PNG dosyaları) bu klasöre işleyin. Sentetik deneme çıktısı `reports/tmp/eda/` altına yazılır ve Git'e eklenmez.
