# data/

Bu klasörün içeriği Git'e **eklenmez** (yalnızca bu dosya izlenir).

| Klasör | İçerik |
|---|---|
| `data/raw/` | Kaynaktan indirilen, değiştirilmemiş ham dosyalar (NASA, CALCE, Severson) |
| `data/interim/` | Adaptörlerin ürettiği ortak şemaya dönüştürülmüş ara tablolar |
| `data/processed/` | Öznitelik çıkarımı sonrası modele girecek tablolar |

Ham veri `data_manifest.csv` üzerinden indirilir ve SHA-256 ile doğrulanır:

```bash
python -m src.data.acquire download      # NASA + CALCE
python -m src.data.acquire extract --dataset nasa
python -m src.data.acquire verify
```

Kaynaklar, lisans/atıf koşulları ve hücre envanteri: `docs/data_sources.md`.
