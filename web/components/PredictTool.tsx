"use client";

import { useMemo, useState } from "react";
import SohChart from "./SohChart";
import { LIMITS, predictRul, readCellCsv, sohOf, type ParseResult } from "@/lib/battery";

const SAMPLE_URL = "/ornek-sentetik-hucre.csv";
const fmt = (x: number, d = 0) => x.toLocaleString("tr-TR", { minimumFractionDigits: d, maximumFractionDigits: d });

export default function PredictTool({ initialCsv }: { initialCsv?: string }) {
  const [fileName, setFileName] = useState(initialCsv ? "ornek-sentetik-hucre.csv (sentetik örnek)" : "");
  const [text, setText] = useState(initialCsv ?? "");
  const [size, setSize] = useState(initialCsv?.length ?? 0);
  const [nominal, setNominal] = useState(1.1);
  const [threshold, setThreshold] = useState(80);
  const [cut, setCut] = useState<number | null>(initialCsv ? 200 : null);

  const parsed: ParseResult | null = useMemo(() => (text ? readCellCsv(text, nominal, size) : null), [text, nominal, size]);
  const data = parsed?.data ?? null;
  const last = data ? data.cycles[data.cycles.length - 1] : 0;
  const first = data ? data.cycles[Math.min(LIMITS.minHistory - 1, data.cycles.length - 1)] : 0;
  const nowCycle = data ? Math.min(Math.max(cut ?? last, first), last) : 0;
  const pred = useMemo(() => (data ? predictRul(data, nominal, { thresholdPct: threshold, predictionCycle: nowCycle }) : null), [data, nominal, threshold, nowCycle]);

  async function onFile(f: File | undefined) {
    if (!f) return;
    setFileName(f.name);
    setSize(f.size);
    setText(f.size > LIMITS.maxBytes ? " " : await f.text());
    setCut(null);
  }
  async function loadSample() {
    const r = await fetch(SAMPLE_URL);
    const t = await r.text();
    setFileName("ornek-sentetik-hucre.csv (sentetik örnek)");
    setSize(t.length);
    setText(t);
    setNominal(1.1);
    setCut(200);
  }

  const soh = data ? sohOf(data.capacityAh, nominal) : [];
  const history = data ? data.cycles.map((c, i) => ({ cycle: c, soh: soh[i] })).filter((d) => d.cycle <= nowCycle) : [];
  const future = data ? data.cycles.map((c, i) => ({ cycle: c, soh: soh[i] })).filter((d) => d.cycle > nowCycle) : [];
  const errors = parsed?.issues.filter((i) => i.level === "error") ?? [];
  const warnings = parsed?.issues.filter((i) => i.level === "warning") ?? [];

  return (
    <div className="tool">
      <aside className="panel inputs">
        <h2>1. Veriyi yükle</h2>
        <label className="drop" htmlFor="file">
          <input id="file" className="sr-only" type="file" accept=".csv,text/csv" onChange={(e) => onFile(e.target.files?.[0])} />
          <b>CSV dosyası seç</b>
          <span>Döngü başına bir satır: <code>cycle</code>, <code>discharge_capacity_Ah</code> (isteğe bağlı <code>temperature_max_C</code>)</span>
        </label>
        <div className="row">
          <button type="button" className="btn ghost" onClick={loadSample}>Örnek hücreyi yükle</button>
          <a className="link" href={SAMPLE_URL} download>Örnek dosyayı indir</a>
        </div>
        {fileName && <p className="file">{fileName}</p>}

        <h2>2. Hücreyi tanımla</h2>
        <label className="field" htmlFor="nominal">Nominal kapasite (Ah)
          <input id="nominal" type="number" min={0.05} max={500} step={0.01} value={nominal}
            onChange={(e) => setNominal(Math.max(0.05, Number(e.target.value) || 0.05))} />
        </label>
        <label className="field" htmlFor="thr">Ömür sonu eşiği
          <select id="thr" value={threshold} onChange={(e) => setThreshold(Number(e.target.value))}>
            {[70, 75, 80, 85, 90].map((t) => <option key={t} value={t}>SOH %{t}{t === 80 ? " (ana protokol)" : ""}</option>)}
          </select>
        </label>
        {data && (
          <label className="field" htmlFor="cut">Tahmin anı: {fmt(nowCycle)}. döngü
            <input id="cut" type="range" min={first} max={last} value={nowCycle} onChange={(e) => setCut(Number(e.target.value))} />
            <span className="hint">Bu döngüden sonraki veriler modele verilmez; varsa gerçek değerle karşılaştırılır.</span>
          </label>
        )}
      </aside>

      <section className="results">
        {!parsed && (
          <div className="empty">
            <h2>Tahmin için bir hücre seçin</h2>
            <p>Kendi döngü verinizi yükleyin ya da sentetik örnek hücreyle aracı deneyin.</p>
          </div>
        )}
        {errors.length > 0 && (
          <div className="alert error" role="alert">
            <h3>Bu dosyayla tahmin yapılamıyor</h3>
            <ul>{errors.map((e) => <li key={e.code}>{e.message}</li>)}</ul>
          </div>
        )}
        {warnings.length > 0 && (
          <div className="alert warn"><ul>{warnings.map((e) => <li key={e.code}>{e.message}</li>)}</ul></div>
        )}

        {data && pred && (
          <>
            <div className="cards">
              <div className="card"><span>Şu anki SOH</span><b>%{fmt(pred.sohNow, 1)}</b><small>{fmt(nowCycle)}. döngü, son 5 döngü medyanı</small></div>
              <div className="card accent">
                <span>Kalan ömür (RUL)</span>
                <b>{pred.rul === null ? "—" : `${fmt(pred.rul)} döngü`}</b>
                <small>{pred.status === "ok" ? `%10–90 aralığı: ${fmt(pred.rulLow!)}–${pred.rulHigh === Infinity ? "∞" : fmt(pred.rulHigh!)}` : pred.status === "eol_reached" ? "Ömür sonuna ulaşılmış" : "Kestirilemedi"}</small>
              </div>
              <div className="card"><span>Tahmini EOL</span><b>{pred.eolCycle === null ? "—" : `${fmt(pred.eolCycle)}. döngü`}</b><small>SOH &lt; %{threshold}, 3 döngü kalıcı</small></div>
              {pred.actual && (
                <div className="card"><span>Gerçek değer</span>
                  <b>{pred.actual.rul === null ? "EOL yok" : `${fmt(pred.actual.rul)} döngü`}</b>
                  <small>{pred.actual.error === null ? "Veride eşiğe ulaşılmamış" : `Tahmin hatası ${pred.actual.error > 0 ? "+" : ""}${fmt(pred.actual.error)} döngü`}</small>
                </div>
              )}
            </div>
            <p className="msg">{pred.message}</p>
            <SohChart history={history} future={future} forecast={pred.forecast} threshold={threshold}
              nowCycle={nowCycle} eolCycle={pred.status === "ok" ? pred.eolCycle : null} actualEol={pred.actual?.eolCycle ?? null} />
            <div className="legend">
              <span><i className="l-hist" />Geçmiş (modele verilen)</span>
              <span><i className="l-fc" />Tahmin</span>
              {future.length > 0 && <span><i className="l-act" />Gerçek (yalnız karşılaştırma)</span>}
            </div>

            <div className="split">
              <div className="panel">
                <h3>Model</h3>
                <dl>
                  <dt>Tür</dt><dd>Referans model: kapasite geçmişine {pred.model === "exponential" ? "üstel" : "doğrusal"} bozulma eğrisi</dd>
                  <dt>Gerekli geçmiş</dt><dd>En az {LIMITS.minHistory} döngü; son %40'lık bölüme uydurulur</dd>
                  <dt>Uyum hatası</dt><dd>{pred.fitRmsePct === null ? "—" : `RMSE %${fmt(pred.fitRmsePct, 2)} SOH`}</dd>
                  <dt>Aralık</dt><dd>Kalıntı bootstrap'ı; yalnız uydurma belirsizliğini içerir, modelin yapısal hatasını içermez</dd>
                  <dt>Kapsam</dt><dd>Laboratuvar hücreleri (NASA, CALCE, MIT-Stanford). RF, XGBoost ve LSTM modelleri eğitildikçe buraya eklenecek.</dd>
                </dl>
              </div>
              <div className="panel">
                <h3>Veri önizleme</h3>
                <div className="scroll">
                  <table>
                    <thead><tr>{parsed!.headers.map((hd) => <th key={hd}>{hd}</th>)}</tr></thead>
                    <tbody>{parsed!.preview.slice(0, 6).map((r, i) => <tr key={i}>{r.map((c, j) => <td key={j}>{c}</td>)}</tr>)}</tbody>
                  </table>
                </div>
                <p className="hint">{fmt(data.cycles.length)} döngü · kapasite kolonu “{data.capacityColumn}”{data.convertedFromMah ? " (mAh → Ah çevrildi)" : ""}{data.temperatureC ? " · sıcaklık var" : ""}</p>
              </div>
            </div>
          </>
        )}
      </section>
    </div>
  );
}
