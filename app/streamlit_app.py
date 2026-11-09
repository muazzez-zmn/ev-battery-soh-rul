"""Run from repository root: python -m streamlit run app/streamlit_app.py."""
from pathlib import Path
import sys
import json
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from battery.inference import predict
from battery.schema import FEATURES

st.set_page_config(page_title="BatteryLab · SOH / RUL", page_icon="🔋", layout="wide")
st.title("🔋 BatteryLab")
st.caption("Elektrikli araç bataryaları için SOH / RUL araştırması · NASA geliştirme pilotu")
st.info("Bu sürüm dört laboratuvar hücresini inceler. CALCE/MIT genellemesi henüz uygulanmadı; sonuçlar gerçek EV paketleri için doğrulama değildir.")
results_tab, predict_tab, method_tab = st.tabs(["Deney sonuçları", "Tahmin demosu", "Yöntem ve kapsam"])
run_dir = ROOT / "runs/nasa-pilot-v2"

with results_tab:
    if not (run_dir / "metrics.csv").exists():
        st.warning("Henüz deney çıktısı yok. README'deki benchmark komutunu çalıştırın.")
    else:
        metrics = pd.read_csv(run_dir / "metrics.csv")
        predictions = pd.read_csv(run_dir / "predictions.csv")
        targets = pd.read_csv(run_dir / "targets.csv")
        a, b, c = st.columns(3)
        a.metric("Hücre", targets.cell_id.nunique())
        b.metric("Deşarj kaydı", len(targets))
        c.metric("Doğrulama", "Hücre bazlı")
        target = st.selectbox("Görev", ["soh_pct", "rul_cycles"], format_func=lambda x: "SOH (%)" if x == "soh_pct" else "RUL (döngü)")
        unit = "yüzde puan" if target == "soh_pct" else "döngü"
        subset = metrics[metrics.target == target]
        table = subset.groupby("model")[["macro_mae", "macro_rmse"]].mean()
        st.subheader(f"Hücrelere eşit ağırlık verilmiş hata · {unit}")
        st.caption("Üç seed ortalaması. Modeller sabit ayarlı; bu tablo nihai dış test sonucu değildir.")
        st.dataframe(table, width="stretch")
        st.bar_chart(table[["macro_mae"]])
        model = st.selectbox("Model", predictions.model.unique())
        cell = st.selectbox("Test hücresi", sorted(predictions.cell_id.unique()))
        chart = predictions[(predictions.target == target) & (predictions.model == model) & (predictions.cell_id == cell)]
        chart = chart.groupby("cycle_index")[["truth", "prediction"]].mean().rename(columns={"truth": "Gerçek", "prediction": "Tahmin"})
        st.line_chart(chart)
        st.caption("Her çizgideki hücre ilgili modelin eğitiminde yer almamıştır. Tahmin çizgisi seed ortalamasıdır.")
        st.download_button("Metrikleri CSV indir", metrics.to_csv(index=False), "metrics.csv", "text/csv")

with predict_tab:
    st.subheader("Önceden çıkarılmış şarj öznitelikleriyle tahmin")
    st.write("Bu ilk demo ham voltaj-zaman dosyası yerine her satırda bir döngünün şarj özetini bekler. Model yalnız 2 Ah NASA pilotu içindir.")
    st.code(",".join(FEATURES))
    st.download_button("Boş CSV şablonu", pd.DataFrame(columns=FEATURES).to_csv(index=False), "battery-template.csv", "text/csv")
    sample_path = ROOT / "data/processed/nasa/cycles.csv"
    if sample_path.exists():
        sample = pd.read_csv(sample_path)[FEATURES].dropna().head(1)
        st.download_button("Yerel NASA örnek satırını indir", sample.to_csv(index=False), "nasa-demo-input.csv", "text/csv")
        st.caption("Bu örnek demo modelinin eğitim verisinden gelir; yalnız arayüzü denemek içindir.")
    confirmed = st.checkbox("Veri, NASA pilotuyla aynı ölçüm/birim sözleşmesine uygun; model kapsamını okudum.")
    task = st.selectbox("Tahmin edilecek hedef", ["soh_pct", "rul_cycles"], key="predict_target")
    st.caption("RUL modeli yalnız %80 SOH ömür sonu öncesi durumlar içindir. Aralık kontrolü dağılım uyumunu garanti etmez. Tahminler güven aralığı içermez.")
    uploaded = st.file_uploader("Döngü özet CSV dosyası (en fazla 2 MB / 5000 satır)", type=["csv"])
    if uploaded is not None:
        if uploaded.size > 2_000_000:
            st.error("Dosya 2 MB sınırını aşıyor.")
        else:
            try:
                frame = pd.read_csv(uploaded)
                st.dataframe(frame.head(10))
                if st.button("Tahmin et", disabled=not confirmed):
                    result = predict(frame, ROOT / "runs/demo-model", task)
                    st.dataframe(result)
                    st.download_button("Tahminleri indir", result.to_csv(index=False), "predictions.csv", "text/csv")
                    st.caption("Demo modeli tüm uygun NASA pilot hücreleriyle eğitildi. Bu ekranın çıktısı bağımsız test metriği değildir. Yükleme diske kaydedilmez.")
            except (ValueError, FileNotFoundError, KeyError, pd.errors.ParserError) as exc:
                st.error(f"Tahmin hazırlanamadı: {exc}")

with method_tab:
    st.markdown((ROOT / "docs/protocol.md").read_text(encoding="utf-8"))
    st.markdown("**Sıradaki aşamalar:** CALCE ve MIT adaptörleri; ortak özellik kümesi; LSTM/Transformer; veri setleri arası dış test; FastAPI servisi.")
