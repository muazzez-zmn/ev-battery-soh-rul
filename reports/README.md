# reports/

- `reports/runs/<deney_kimliği>/` — her deneyin çıktıları (Git'e eklenmez):
  `config.yaml`, `run_info.json`, `metrics.json`, `predictions.csv`
- `reports/eda/` — keşifsel analiz çıktıları (`python -m src.analysis.eda run`, bkz. `docs/eda.md`); yalnız kaynak eğitim/doğrulama hücrelerinden
- `reports/figures/`, `reports/tables/` — rapora girecek, seçilmiş ve küçük boyutlu çıktılar (Git'e eklenebilir)

Rapora giren her tablo/şekil, üretildiği deney kimliğini belirtmelidir.
