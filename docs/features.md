# Öznitelikler (#11)

Kod: `src/features/build.py`. Katalog: [`docs/feature_catalog.csv`](feature_catalog.csv), kod içindeki `FEATURE_CATALOG` ile aynıdır; test bunu denetler.

```bash
python -m src.features.build --datasets nasa calce severson --data-root data/raw --out reports/real/features
```

Çıktı (öznitelik deposu):

- `features.csv.gz`: anahtarlar ve öznitelikler; etiket yok.
- `cycle_labels.csv.gz`, `cell_labels.csv`: #8 etiketleri.
- `cells.csv`, `feature_catalog.csv`, `feature_availability.csv` (veri seti başına doluluk), `info.json`.

## Kurallar

1. **Yalnız geçmiş:** `k` döngüsündeki satır yalnız `≤ k` döngülerinin verisini kullanır.
   - Hücrenin "başlangıcı", ilk 5 geçerli döngünün medyanıdır; `k < 5` iken o ana kadarki döngüler kullanılır.
   - Tüm ömür boyu min/max normalizasyonu ve geriye doldurma yoktur. Direnç yalnız ileri doldurulur.
   - Test: gelecek döngüler bozulduğunda geçmiş satırların öznitelikleri değişmiyor (`tests/test_features.py`).
2. **Göreli ölçek:** Veri setleri arası aktarımda mutlak değerler (ör. 10 dakikalık hızlı şarj ile 3 saatlik CC-CV) karşılaştırılamaz. Ortak öznitelikler hücrenin kendi başlangıcına oranlanır.
3. **Görev kuralları:**
   - **T1 (SOH):** Kapasite ve onu yeniden üreten her şey yasak. Buna kapasiteden türetilen öznitelikler, önceki döngünün kapasitesi ve sabit akımlı deşarj süresi dahildir.
   - **T2 (RUL):** Tahmin anına kadarki kapasite geçmişi kullanılabilir.
   - Kural `feature_columns()` içinde `check_feature_leakage` ile zorlanır.
4. **Ad biçimi:** `<kaynak sütun>__<dönüşüm>`. Türetilmiş adlar da sızıntı denetiminden kaçamaz.

## Kümeler

| Küme | Görev | İçerik |
|---|---|---|
| `common` | SOH, RUL | Yaş ve şarj süresi oranı (oran, 10 döngü ortalaması, 20 döngü eğimi, 20 döngü farkı, eksiklik) |
| `extended` | SOH, RUL | `common` + sıcaklık artışları + direnç (yöntem başına) |
| `history` | RUL | `common` + kapasite geçmişi (SOH, önceki SOH, ortalama, 20/50 döngü eğimi, düşüş) |
| `history_extended` | RUL | `history` + `extended` |

**Genişletilmiş özniteliklerin yeri:** Sıcaklık ve direnç her veri setinde aynı biçimde yoktur (bkz. `feature_availability.md`). Bu nedenle ana benchmark'a girmez, ayrı "extended" satırlarında raporlanır. Eksik değerler eğitim medyanıyla doldurulur ve eksiklik göstergesi modele ayrı girdi olarak verilir (`add_indicator=True`).

## Gerilim pencereleri neden ortak kümede yok

- **Eğri biçimleri farklı:** LFP (Severson) deşarj eğrisi 3,2–3,3 V civarında düz bir platodur. LCO (CALCE) ve NASA hücrelerinin eğrileri ise 4,2–2,7 V aralığında eğimlidir.
- **Aynı pencere aynı şeyi ölçmez:** Aynı gerilim penceresinde geçen süre, iki kimyada farklı SOC bölgelerine karşılık gelir.
- **Karar:** Ortak pencere fiziksel olarak karşılaştırılabilir olmadığı için zorla interpolasyon yapılmadı (#11 maddesi).
- **ΔQ(V):** Severson'a özgü ΔQ(V) öznitelikleri, ölçülen kapasiteye dayandığı için SOH göreviyle karıştırılmaz. Yalnız ayrı bir erken yaşam deneyi (T3) için uygundur.

## Katalog

| Öznitelik | Birim | Gerekli sensör | Küme | Maliyet | Sızıntı riski | Açıklama |
|---|---|---|---|---|---|---|
| `age__cycles` | döngü | döngü sayacı | common | yok | düşük | o ana kadarki geçerli döngü sayısı |
| `charge_time_s__rel` | oran | zaman | common | düşük | düşük | şarj süresi / hücrenin ilk 5 döngü medyanı |
| `charge_time_s__rel_mean10` | oran | zaman | common | düşük | düşük | son 10 döngü ortalaması |
| `charge_time_s__rel_slope20` | oran/100 döngü | zaman | common | düşük | düşük | son 20 döngü eğimi |
| `charge_time_s__rel_delta20` | oran | zaman | common | düşük | düşük | 10 döngü ortalamasının 20 döngü önceye göre farkı |
| `charge_time_s__missing` | 0/1 | zaman | common | yok | düşük | şarj süresi eksik |
| `temperature_mean_C__delta` | °C | hücre sıcaklığı | extended | orta | düşük | ortalama sıcaklık − başlangıç |
| `temperature_mean_C__delta_mean10` | °C | hücre sıcaklığı | extended | orta | düşük | son 10 döngü ortalaması |
| `temperature_max_C__delta` | °C | hücre sıcaklığı | extended | orta | düşük | en yüksek sıcaklık − başlangıç |
| `temperature_max_C__delta_mean10` | °C | hücre sıcaklığı | extended | orta | düşük | son 10 döngü ortalaması |
| `resistance_dc_pulse__rel` | oran | DC darbe direnci | extended | orta | düşük | son ölçüm / başlangıç (yalnız ileri doldurma) |
| `resistance_eis_re__rel` | oran | EIS | extended | yüksek | düşük | EIS Re son ölçüm / başlangıç |
| `resistance_eis_rct__rel` | oran | EIS | extended | yüksek | düşük | EIS Rct son ölçüm / başlangıç |
| `discharge_capacity_Ah__soh` | % | tam deşarj kapasitesi | history | yüksek | T1'de yasak | tahmin anındaki ölçülen SOH |
| `discharge_capacity_Ah__soh_lag1` | % | tam deşarj kapasitesi | history | yüksek | T1'de yasak | bir önceki döngünün SOH'u |
| `discharge_capacity_Ah__soh_mean10` | % | tam deşarj kapasitesi | history | yüksek | T1'de yasak | son 10 döngü ortalama SOH |
| `discharge_capacity_Ah__slope20` | %/100 döngü | tam deşarj kapasitesi | history | yüksek | T1'de yasak | son 20 döngü SOH eğimi |
| `discharge_capacity_Ah__slope50` | %/100 döngü | tam deşarj kapasitesi | history | yüksek | T1'de yasak | son 50 döngü SOH eğimi |
| `discharge_capacity_Ah__drop` | % puan | tam deşarj kapasitesi | history | yüksek | T1'de yasak | başlangıçtan bu yana SOH düşüşü |

Her öznitelik, tahmin döngüsü k'nin sonunda ve yalnız ≤ k döngülerinin verisiyle kullanılabilir.
