import type { Metadata } from "next";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import PredictTool from "@/components/PredictTool";

export const metadata: Metadata = { title: "Tahmin · Batarya Ömrü" };

const sample = readFileSync(join(process.cwd(), "public", "ornek-sentetik-hucre.csv"), "utf8");

export default function TahminPage() {
  return (
    <div className="page">
      <span className="kicker">Araştırma · uzman aracı</span>
      <h1>Hücre verisiyle kalan ömür tahmini</h1>
      <p className="lede narrow">Döngü verisini yükleyin, nominal kapasiteyi girin ve tahmin anını seçin. Sayfa açılışta sentetik bir örnek hücreyle gelir; tüm hesap tarayıcınızda yapılır, dosyanız sunucuya gönderilmez.</p>
      <PredictTool initialCsv={sample} />
      <details className="help">
        <summary>Dosya biçimi ve sık karşılaşılan hatalar</summary>
        <ul>
          <li><b>Zorunlu kolonlar:</b> <code>cycle</code> (veya <code>cycle_index</code>, <code>döngü</code>) ve <code>discharge_capacity_Ah</code> (veya <code>capacity_Ah</code>). Kapasite mAh ise kolon adı <code>discharge_capacity_mAh</code> olmalı; otomatik çevrilir.</li>
          <li><b>Biçim:</b> Virgül veya noktalı virgül ayraçlı CSV. Noktalı virgüllü dosyalarda ondalık virgül (Türkçe Excel) desteklenir.</li>
          <li><b>En az 30 döngü</b> gerekir; daha kısa geçmişten eğilim kestirilmez.</li>
          <li><b>En fazla 5 MB / 20 000 satır.</b> Ham zaman serisi yerine döngü özeti yükleyin.</li>
          <li>Aynı döngü numarası iki kez geçerse dosya reddedilir; sırasız döngüler sıralanır ve uyarı verilir.</li>
        </ul>
      </details>
    </div>
  );
}
