"use client";

import { useEffect, useRef, useState } from "react";

type Pt = { t: number; soh: number };
export interface OwnerChartProps {
  startYear: number;      // aracın yeni olduğu yıl (ondalıklı olabilir)
  age: number;
  horizon: number;
  history: Pt[];
  mid: Pt[]; low: Pt[]; high: Pt[];
  improved: Pt[] | null;
  warrantyEnd: number | null; // araç yaşı cinsinden
  warrantySoh: number;
}

/** Yıllara göre batarya sağlığı: geçmiş, mevcut alışkanlıklarla tahmin, aralık ve iyileştirilmiş senaryo. */
export default function OwnerChart(p: OwnerChartProps) {
  const box = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState({ w: 720, h: 340 });
  useEffect(() => {
    if (!box.current) return;
    const ro = new ResizeObserver(([e]) => setSize({ w: e.contentRect.width, h: e.contentRect.height }));
    ro.observe(box.current);
    return () => ro.disconnect();
  }, []);

  const { w, h } = size;
  const narrow = w < 520;
  const m = { l: 44, r: narrow ? 12 : 20, t: 22, b: 34 };
  const lo = 50, hi = 100;
  const X = (t: number) => m.l + (t / p.horizon) * (w - m.l - m.r);
  const Y = (v: number) => m.t + (1 - (Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo)) * (h - m.t - m.b);
  const line = (pts: Pt[]) => pts.map((d) => `${X(d.t).toFixed(1)},${Y(d.soh).toFixed(1)}`).join(" ");
  const band = [...p.high.map((d) => `${X(d.t).toFixed(1)},${Y(d.soh).toFixed(1)}`), ...p.low.slice().reverse().map((d) => `${X(d.t).toFixed(1)},${Y(d.soh).toFixed(1)}`)].join(" ");
  const step = p.horizon > 16 ? (narrow ? 5 : 2) : narrow ? 3 : 2;
  const y0 = Math.ceil(p.startYear);
  const years: number[] = [];
  for (let y = y0; y - p.startYear <= p.horizon + 1e-9; y += 1) if ((y - y0) % step === 0) years.push(y);

  return (
    <div className="chart owner" ref={box} role="img" aria-label="Yıllara göre batarya sağlığı tahmini">
      <svg width={w} height={h}>
        {[50, 60, 70, 80, 90, 100].map((v) => (
          <g key={v}>
            <line x1={m.l} x2={w - m.r} y1={Y(v)} y2={Y(v)} className="grid" />
            <text x={m.l - 8} y={Y(v) + 4} textAnchor="end">%{v}</text>
          </g>
        ))}
        {years.map((y) => <text key={y} x={X(y - p.startYear)} y={h - 10} textAnchor="middle">{y}</text>)}
        <line x1={m.l} x2={w - m.r} y1={Y(80)} y2={Y(80)} className="thr" />
        <text x={m.l + 6} y={Y(80) + 16} className="thr-label">%80: belirgin menzil kaybı</text>
        <line x1={m.l} x2={w - m.r} y1={Y(p.warrantySoh)} y2={Y(p.warrantySoh)} className="wthr" />
        <text x={m.l + 6} y={Y(p.warrantySoh) + 16}>%{p.warrantySoh}: garanti eşiği</text>
        {p.warrantyEnd !== null && p.warrantyEnd > 0 && p.warrantyEnd <= p.horizon && (
          <g>
            <line x1={X(p.warrantyEnd)} x2={X(p.warrantyEnd)} y1={m.t} y2={h - m.b} className="now" />
            <text x={X(p.warrantyEnd) - 6} y={m.t - 6} textAnchor="end">garanti sonu</text>
          </g>
        )}
        <polygon points={band} className="band" />
        <polyline points={line(p.history)} className="past" />
        {p.improved && <polyline points={line(p.improved)} className="better" />}
        <polyline points={line(p.mid)} className="proj" />
        <line x1={X(p.age)} x2={X(p.age)} y1={m.t} y2={h - m.b} className="now" />
        <circle cx={X(p.age)} cy={Y(p.mid[0].soh)} r={6} className="today" />
        <text x={X(p.age) + 8} y={Y(p.mid[0].soh) - 10} className="today-label">bugün</text>
      </svg>
    </div>
  );
}
