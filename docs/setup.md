# Kurulum ve Tekrarlanabilirlik

## 1. Gereksinimler

- Python **3.13** (`.python-version`; `pyproject.toml` en az 3.11 ister ancak sürümler 3.13'te test edilmiştir)
- Yalnızca CPU yeterlidir; smoke deneyi birkaç saniyede biter.

## 2. Temiz ortamda kurulum

Linux / macOS:

```bash
python3.13 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Windows (PowerShell):

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Model aşamasında (XGBoost, PyTorch) ek bağımlılıklar `requirements-dl.txt` ile kurulur. Bu sürümler #13–#15'te test edildikten sonra birebir sabitlenecektir.

## 3. Doğrulama

```bash
pytest -q                                            # birim + uçtan uca testler
python -m src.cli run --config configs/smoke.yaml    # sentetik veriyle smoke deneyi
```

Yapılandırma değerleri komut satırından geçersiz kılınabilir:

```bash
python -m src.cli run --config configs/smoke.yaml --set seed=7 --set model.name=mean
```

Aynı adımlar GitHub Actions'ta (`.github/workflows/ci.yml`) her PR'da temiz bir Ubuntu ortamında çalıştırılır.

## 4. Proje yapısı

```
configs/          YAML yapılandırmaları (base.yaml + deneye özgü dosyalar, "extends" ile devralma)
src/
  data/           veri adaptörleri, sentetik veri, hücre bazlı split
  features/       öznitelik çıkarımı (#11)
  models/         model fabrikası (registry.py)
  evaluation/     metrikler ve değerlendirme
  utils/          seed, hash ve deney kayıt altyapısı
  config.py       yapılandırma yükleme
  pipeline.py     veri → split → model → değerlendirme → kayıt
  cli.py          komut satırı
tests/            pytest testleri
reports/          deney çıktıları (runs/ Git'e eklenmez)
app/              FastAPI / Streamlit (#19, #20)
data/             ham ve işlenmiş veri (Git'e eklenmez)
docs/             belgeler
```

## 5. Deney kaydı

Her çalıştırma `reports/runs/<deney_kimliği>/` klasörünü oluşturur:

| Dosya | İçerik |
|---|---|
| `config.yaml` | Birleştirilmiş (base + deney + komut satırı) yapılandırma |
| `run_info.json` | Deney kimliği, Git commit ve kirli çalışma ağacı bayrağı, seed, veri hash'i, split kimliği, model ayarları, başlangıç/bitiş zamanı, süre, cihaz (platform, CPU, hızlandırıcı), Python ve paket sürümleri, durum |
| `metrics.json` | Değerlendirme metrikleri |
| `predictions.csv` | Satır bazında `cell_id`, `cycle`, `y_true`, `y_pred` |

- **Veri hash'i:** modele giren tablonun sütun adları, tipleri ve değerlerinden SHA-256 (`hash_dataframe`). Ham dosyalar için `hash_files` kullanılır.
- **Split kimliği:** bölüm → hücre kimlikleri eşlemesinin sıradan bağımsız SHA-256 özetinin ilk 16 karakteri. Aynı kimlik, aynı hücrelerin aynı bölümlerde olduğunu garanti eder.
- `git.dirty = true` ise sonuç commit'lenmemiş kodla üretilmiştir; rapora giren deneylerde bu değer `false` olmalıdır.

## 6. Tekrarlanabilirlik toleransı

| Ortam | Beklenen | Test |
|---|---|---|
| Aynı makine, aynı seed, aynı yapılandırma, aynı paket sürümleri, CPU, scikit-learn modelleri | `data_hash`, `split_id` ve `predictions.csv` **birebir aynı** (tolerans 0) | `tests/test_pipeline.py::test_same_seed_and_config_reproduce` |
| Farklı işletim sistemi / CPU mimarisi / BLAS | Veri hash'i ve split kimliği aynı; tahminlerde kayan nokta farkı olabilir. Kabul: metriklerde göreli fark ≤ 1e-6 | Elle kontrol |
| XGBoost (#13), PyTorch (#14–#15) | Seed sabit, `torch.use_deterministic_algorithms(True)`; GPU'da birebir aynılık garanti edilmez. Kabul edilen tolerans ilgili issue'da ölçülüp buraya eklenecek | #13–#15 |

Farklı seed'lerle elde edilen sonuçların dağılımı (tekrarlar arası varyans) bir tekrarlanabilirlik sorunu değil, raporlanması gereken belirsizliktir (#18).

## 7. Git'e eklenmeyenler

`.gitignore` şu içerikleri dışarıda bırakır: `data/` altındaki tüm veri, model ağırlıkları (`*.pt`, `*.pkl`, `*.joblib` …), `reports/runs/`, ham veri biçimleri (`*.mat`, `*.h5`, `*.parquet` …), `.env` ve diğer gizli bilgiler, sanal ortamlar ve önbellekler.
