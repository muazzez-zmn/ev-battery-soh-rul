"""Produce the checked-in pilot summary from computed outputs."""
from pathlib import Path
import json
import shutil
import pandas as pd

root = Path("runs/nasa-pilot-v2")
out = Path("reports")
out.mkdir(exist_ok=True)
metrics = pd.read_csv(root / "metrics.csv")
summary = metrics.groupby(["target", "model"])[["macro_mae", "macro_rmse"]].mean().reset_index()
targets = pd.read_csv(root / "targets.csv")
lines = ["# NASA geliştirme pilotu", "", "Bu rapor `scripts/report_pilot.py` ile deney dosyalarından üretilmiştir.",
         "Sonuçlar dört NASA hücresine aittir; dış veri seti veya gerçek EV paketi doğrulaması değildir.", "",
         "## Sonuçlar", "", "Üç seed (42, 123, 2026) ortalaması; her hücre eşit ağırlıklı. SOH hatası yüzde puan, RUL hatası döngü birimindedir.", "",
         "| Görev | Model | Makro MAE | Makro RMSE |", "|---|---|---:|---:|"]
for row in summary.itertuples():
    lines.append(f"| {row.target} | {row.model} | {row.macro_mae:.4f} | {row.macro_rmse:.4f} |")
lines += ["", "## Hücre ve EOL özeti", "", "| Hücre | Deşarj sayısı | İlk %80 geçişi |", "|---|---:|---:|"]
for cell, frame in targets.groupby("cell_id"):
    eol = frame.eol_cycle.iloc[0]
    lines.append(f"| {cell} | {len(frame)} | {int(eol) if pd.notna(eol) else 'Sansürlü'} |")
lines += ["", "## Yorum ve sınırlamalar", "",
          "- 636 deşarj kaydı işlendi; önceki şarjı olmayan üç kayıt SOH deneyine girmedi. SOH değerlendirmesi 633, RUL değerlendirmesi 265 satır içerir.",
          "- Kalite günlüğünde ayrıca B0018'in bir geçersiz şarj kaydı bulunur; sonraki geçerli şarj onu değiştirdiğinden ek bir deşarj dışlanmaz.",
          "- Mean sabit eğitim ortalamasıdır. RF ve XGBoost sabit ayarlı geliştirme modelleridir; kapsamlı model seçimi yapılmadı.",
          "- XGBoost'ta stokastik alt örnekleme kapalıdır; farklı seed'lerde aynı sonuç beklenir. Seed tekrarları yeni bağımsız hücreler değildir.",
          "- RUL yalnız ilk %80 eşik geçişinden önce değerlendirilir. %70 özgün NASA eşiğiyle yayınlanan skorlarla doğrudan kıyaslanamaz.",
          "- Nominal kapasite referansı, şarj protokolü ve döngü yaşı sonuçları etkileyebilir. Kimyalar arası genelleme çıkarımı yapılamaz.",
          "- Demo modelinin tüm pilot hücrelerle eğitilmesi, burada raporlanan hücre-dışı test tahminlerinden ayrı bir işlemdir.",
          "", "## Tekrar üretim", "", "README komutlarını çalıştırın; her koşuda yeni çıktı klasörü seçin. `scripts/report_pilot.py` varsayılan v2 koşusunu okur.",
          "Ham verinin kaynağı: [NASA PCoE](https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/).",
          "B. Saha ve K. Goebel (2007), Battery Data Set, NASA Ames Research Center.", ""]
(out / "nasa-pilot.md").write_text("\n".join(lines), encoding="utf-8")
for name in ["metrics.csv", "per_cell_metrics.csv", "coverage.csv", "splits.json", "config.json", "timings.csv"]:
    shutil.copyfile(root / name, out / name)
shutil.copyfile("data/raw/nasa-source.json", out / "nasa-source.json")
shutil.copyfile("data/processed/nasa/manifest.json", out / "nasa-files.json")
shutil.copyfile("data/processed/nasa/quality.json", out / "nasa-quality.json")
print(summary.to_string(index=False))
