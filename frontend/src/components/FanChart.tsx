"use client";

import React from "react";
import { Lang, QuantileBand, TickEnsemblePoint } from "@/types/prismtwin";

type MetricKey = "panic" | "trust" | "geo_pollution_pct" | "viral_reach_pct";

interface FanChartProps {
  timeline: TickEnsemblePoint[];
  metric: MetricKey;
  triggerTick: number;
  lang: Lang;
}

const METRIC_META: Record<
  MetricKey,
  { en: string; zh: string; stroke: string; fill: string }
> = {
  panic: {
    en: "Panic Index (P10–P90)",
    zh: "恐慌指数分布带 (P10–P90)",
    stroke: "#f43f5e",
    fill: "rgba(244, 63, 94, 0.22)",
  },
  trust: {
    en: "Brand Trust (P10–P90)",
    zh: "品牌信任度分布带 (P10–P90)",
    stroke: "#10b981",
    fill: "rgba(16, 185, 129, 0.20)",
  },
  geo_pollution_pct: {
    en: "AI-Search GEO Pollution %",
    zh: "AI搜索 (GEO) 答案污染率 %",
    stroke: "#f59e0b",
    fill: "rgba(245, 158, 11, 0.22)",
  },
  viral_reach_pct: {
    en: "For-You Viral Reach %",
    zh: "推荐流破圈触达率 %",
    stroke: "#38bdf8",
    fill: "rgba(56, 189, 248, 0.22)",
  },
};

export const FanChart = React.memo(function FanChart({ timeline, metric, triggerTick, lang }: FanChartProps) {
  if (!timeline.length) return null;

  const width = 640;
  const height = 220;
  const padL = 38;
  const padR = 16;
  const padT = 18;
  const padB = 28;
  const plotW = width - padL - padR;
  const plotH = height - padT - padB;

  const maxIdx = Math.max(timeline.length - 1, 1);
  const toX = (idx: number) => padL + (idx / maxIdx) * plotW;
  const toY = (val: number) => padT + plotH - (Math.min(Math.max(val, 0), 100) / 100) * plotH;

  const getBand = (pt: TickEnsemblePoint): QuantileBand => pt[metric];

  const p90Pts = timeline.map((pt, i) => `${toX(i).toFixed(1)},${toY(getBand(pt).p90).toFixed(1)}`);
  const p10Pts = [...timeline]
    .reverse()
    .map((pt, revI) => {
      const i = timeline.length - 1 - revI;
      return `${toX(i).toFixed(1)},${toY(getBand(pt).p10).toFixed(1)}`;
    });

  const fanPolygon = [...p90Pts, ...p10Pts].join(" ");
  const medianPath = timeline
    .map((pt, i) => `${i === 0 ? "M" : "L"}${toX(i).toFixed(1)},${toY(getBand(pt).p50).toFixed(1)}`)
    .join(" ");

  const triggerX = toX(Math.min(triggerTick, maxIdx));
  const meta = METRIC_META[metric];

  return (
    <div className="w-full">
      <div className="mb-2 flex items-center justify-between text-xs text-slate-400">
        <span className="font-medium text-slate-200">{meta[lang]}</span>
        <div className="flex items-center gap-3">
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-2 w-4 rounded-sm" style={{ backgroundColor: meta.fill }} />
            P10–P90
          </span>
          <span className="flex items-center gap-1.5">
            <span className="inline-block h-0.5 w-4" style={{ backgroundColor: meta.stroke }} />
            P50
          </span>
        </div>
      </div>

      <svg viewBox={`0 0 ${width} ${height}`} className="w-full overflow-visible">
        {[0, 25, 50, 75, 100].map((v) => {
          const y = toY(v);
          return (
            <g key={v}>
              <line x1={padL} x2={width - padR} y1={y} y2={y} stroke="rgba(148,163,184,0.12)" strokeDasharray="3 3" />
              <text x={padL - 8} y={y + 3} textAnchor="end" fontSize="10" fill="#64748b">
                {v}
              </text>
            </g>
          );
        })}

        {/* Blue Team Trigger Marker */}
        <line
          x1={triggerX}
          x2={triggerX}
          y1={padT}
          y2={height - padB}
          stroke="#38bdf8"
          strokeWidth="1.4"
          strokeDasharray="4 3"
        />
        <text x={triggerX + 4} y={padT + 10} fontSize="10" fill="#38bdf8">
          {lang === "zh" ? `T+${triggerTick * 2}h 蓝方介入` : `T+${triggerTick * 2}h Blue Action`}
        </text>

        {/* P10 - P90 Shaded Fan */}
        <polygon points={fanPolygon} fill={meta.fill} />

        {/* P50 Median Curve */}
        <path d={medianPath} fill="none" stroke={meta.stroke} strokeWidth="2.4" strokeLinecap="round" />

        {/* X Axis Hour Ticks */}
        {timeline
          .filter((_, idx) => idx % 4 === 0 || idx === timeline.length - 1)
          .map((pt) => (
            <text
              key={pt.tick}
              x={toX(pt.tick)}
              y={height - 8}
              textAnchor="middle"
              fontSize="10"
              fill="#64748b"
            >
              +{pt.hour}h
            </text>
          ))}
      </svg>
    </div>
  );
});
