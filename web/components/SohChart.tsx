"use client";

import { useEffect, useRef, useState } from "react";

export interface ChartProps {
  history: { cycle: number; soh: number }[];
  future: { cycle: number; soh: number }[]; // tahmin anından sonraki gerçek ölçümler (varsa)
  forecast: { cycle: number; soh: number }[];
  threshold: number;
  nowCycle: number;
  eolCycle: number | null;
  actualEol: number | null;
}

/** Geçmiş SOH, tahmin eğrisi ve (yalnız veri verilmişse) gerçek değerler. */
export default function SohChart(p: ChartProps) {
  const box = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState({ w: 720, h: 360 });
  useEffect(() => {
    if (!box.current) return;
    const ro = new ResizeObserver(([e]) => setSize({ w: e.contentRect.width, h: e.contentRect.height }));
    ro.observe(box.current);
    return () => ro.disconnect();
  }, []);

  const { w, h } = size;
  const narrow = w < 520;
  const m = { l: 44, r: narrow ? 14 : 24, t: 18, b: 36 };
  const all = [...p.history, ...p.future, ...p.forecast];
  const x0 = Math.min(...all.map((d) => d.cycle));
  const x1 = Math.max(...all.map((d) => d.cycle), p.eolCycle ?? 0);
  const lo = Math.min(60, Math.floor(Math.min(...all.map((d) => d.soh)) / 10) * 10);
  const hi = Math.max(105, Math.ceil(Math.max(...all.map((d) => d.soh)) / 5) * 5);
  const X = (c: number) => m.l + ((c - x0) / Math.max(1, x1 - x0)) * (w - m.l - m.r);
  const Y = (v: number) => m.t + (1 - (v - lo) / (hi - lo)) * (h - m.t - m.b);
  const line = (pts: { cycle: number; soh: number }[]) => pts.map((d) => `${X(d.cycle).toFixed(1)},${Y(d.soh).toFixed(1)}`).join(" ");
  const yTicks = Array.from({ length: Math.floor((hi - lo) / 10) + 1 }, (_, i) => lo + i * 10);
  const span = x1 - x0, raw = span / (narrow ? 4 : 8), mag = 10 ** Math.floor(Math.log10(Math.max(raw, 1)));
  const stepX = [1, 2, 5, 10].map((k) => k * mag).find((s) => s >= raw) ?? raw;
  const xTicks: number[] = [];
  for (let c = Math.ceil(x0 / stepX) * stepX; c <= x1; c += stepX) xTicks.push(c);

  return (
    <div className="chart" ref={box} role="img" aria-label="SOH geçmişi ve tahmin grafiği">
      <svg width={w} height={h}>
        {yTicks.map((v) => (
          <g key={v}>
            <line x1={m.l} x2={w - m.r} y1={Y(v)} y2={Y(v)} className="grid" />
            <text x={m.l - 8} y={Y(v) + 4} textAnchor="end">{v}</text>
          </g>
        ))}
        {xTicks.map((c) => <text key={c} x={X(c)} y={h - 12} textAnchor="middle">{c}</text>)}
        <text x={m.l} y={m.t - 6}>SOH %</text>
        <line x1={m.l} x2={w - m.r} y1={Y(p.threshold)} y2={Y(p.threshold)} className="thr" />
        <text x={w - m.r} y={Y(p.threshold) - 6} textAnchor="end" className="thr-label">EOL eşiği %{p.threshold}</text>
        <line x1={X(p.nowCycle)} x2={X(p.nowCycle)} y1={m.t} y2={h - m.b} className="now" />
        <text x={X(p.nowCycle) + 6} y={m.t + 12} className="now-label">tahmin anı</text>
        {p.future.length > 0 && <polyline points={line(p.future)} className="actual" />}
        <polyline points={line(p.history)} className="hist" />
        {p.forecast.length > 0 && <polyline points={line(p.forecast)} className="fc" />}
        {p.eolCycle !== null && <circle cx={X(p.eolCycle)} cy={Y(p.threshold)} r={7} className="eol" />}
        {p.actualEol !== null && p.future.length > 0 && (
          <rect x={X(p.actualEol) - 5} y={Y(p.threshold) - 5} width={10} height={10} className="eol-actual" />
        )}
      </svg>
    </div>
  );
}
