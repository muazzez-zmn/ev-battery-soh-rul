// POST /api/predict  — programatik tahmin uç noktası.
// Gövde: { csv: string, nominalAh: number, thresholdPct?: number, predictionCycle?: number }
// MODEL_API_URL tanımlıysa istek eğitilmiş modelleri sunan FastAPI servisine (#19) iletilir;
// tanımlı değilse referans model (lib/battery.ts) kullanılır.
import { NextResponse } from "next/server";
import { LIMITS, predictRul, readCellCsv } from "@/lib/battery";

export async function POST(req: Request) {
  let body: { csv?: unknown; nominalAh?: unknown; thresholdPct?: unknown; predictionCycle?: unknown };
  try {
    body = await req.json();
  } catch {
    return NextResponse.json({ error: "Gövde geçerli JSON değil." }, { status: 400 });
  }
  const nominal = Number(body.nominalAh);
  if (typeof body.csv !== "string" || !Number.isFinite(nominal) || nominal <= 0) {
    return NextResponse.json({ error: "csv (metin) ve pozitif nominalAh zorunlu." }, { status: 400 });
  }
  if (body.csv.length > LIMITS.maxBytes) {
    return NextResponse.json({ error: `En fazla ${LIMITS.maxBytes / 1e6} MB.` }, { status: 413 });
  }

  const upstream = process.env.MODEL_API_URL;
  if (upstream) {
    const r = await fetch(`${upstream.replace(/\/$/, "")}/predict`, {
      method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body),
    });
    return new NextResponse(await r.text(), { status: r.status, headers: { "content-type": "application/json" } });
  }

  const parsed = readCellCsv(body.csv, nominal);
  if (!parsed.data) return NextResponse.json({ issues: parsed.issues }, { status: 422 });
  const pred = predictRul(parsed.data, nominal, {
    thresholdPct: body.thresholdPct === undefined ? undefined : Number(body.thresholdPct),
    predictionCycle: body.predictionCycle === undefined ? undefined : Number(body.predictionCycle),
  });
  const { forecast: _forecast, ...summary } = pred;
  return NextResponse.json({
    model: "reference_curve_fit",
    issues: parsed.issues,
    prediction: { ...summary, rulHigh: pred.rulHigh === Infinity ? null : pred.rulHigh },
  });
}
