"use client";

import React, { useState } from "react";
import { Lang, QuantileBand, TickEnsemblePoint } from "@/types/prismtwin";

type MetricKey = "panic" | "trust" | "geo_pollution_pct" | "viral_reach_pct";

interface FanChartProps {
  timeline: TickEnsemblePoint[];
  baselineTimeline?: TickEnsemblePoint[] | null;
  metric: MetricKey;
  triggerTick: number;
  activeTick: number;
  onSelectTick?: (tick: number) => void;
  lang: Lang;
}

const METRIC_META: Record<
  MetricKey,
  { en: string; zh: string; stroke: string; glow: string; gradStart: string; gradEnd: string }
> = {
  panic: {
    en: "Panic Index · P10–P90 Envelope",
    zh: "恐慌指数 · P10–P90 概率扇形带",
    stroke: "#ff3b5c",
    glow: "rgba(255, 59, 92, 0.55)",
    gradStart: "rgba(255, 59, 92, 0.34)",
    gradEnd: "rgba(255, 59, 92, 0.02)",
  },
  trust: {
    en: "Brand Trust · P10–P90 Envelope",
    zh: "品牌信任度 · P10–P90 概率扇形带",
    stroke: "#10b981",
    glow: "rgba(16, 185, 129, 0.50)",
    gradStart: "rgba(16, 185, 129, 0.30)",
    gradEnd: "rgba(16, 185, 129, 0.02)",
  },
  geo_pollution_pct: {
    en: "AI-Search GEO Pollution %",
    zh: "AI 搜索 (GEO) 答案污染率 %",
    stroke: "#f59e0b",
    glow: "rgba(245, 158, 11, 0.50)",
    gradStart: "rgba(245, 158, 11, 0.30)",
    gradEnd: "rgba(245, 158, 11, 0.02)",
  },
  viral_reach_pct: {
    en: "For-You Viral Reach %",
    zh: "算法推荐流破圈触达率 %",
    stroke: "#22d3ee",
    glow: "rgba(34, 211, 238, 0.55)",
    gradStart: "rgba(34, 211, 238, 0.32)",
    gradEnd: "rgba(34, 211, 238, 0.02)",
  },
};

export const FanChart = React.memo(function FanChart({
  timeline,
  baselineTimeline,
  metric,
  triggerTick,
  activeTick,
  onSelectTick,
  lang,
}: FanChartProps) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null);

  if (!timeline.length) return null;

  const width = 680;
  const height = 188;
  const padL = 34;
  const padR = 14;
  const padT = 16;
  const padB = 24;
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
  const baselinePath =
    baselineTimeline && baselineTimeline.length === timeline.length
      ? baselineTimeline
          .map((pt, i) => `${i === 0 ? "M" : "L"}${toX(i).toFixed(1)},${toY(getBand(pt).p50).toFixed(1)}`)
          .join(" ")
      : null;

  const triggerX = toX(Math.min(triggerTick, maxIdx));
  const meta = METRIC_META[metric];
  const gradId = `fan-grad-${metric}`;
  const focusIdx = hoverIdx !== null ? hoverIdx : Math.min(activeTick, maxIdx);
  const focusPt = timeline[focusIdx];
  const focusBand = getBand(focusPt);
  const focusX = toX(focusIdx);
  const focusY = toY(focusBand.p50);

  return (
    <div className="w-full">
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2 text-xs">
        <span className="font-medium text-slate-300">{meta[lang]}</span>
        <div className="flex items-center gap-3 font-mono text-[11px] tabular-nums text-slate-400">
          <span className="text-slate-200">T+{focusPt.hour}h</span>
          <span>P10 {focusBand.p10}</span>
          <span className="font-semibold" style={{ color: meta.stroke }}>
            P50 {focusBand.p50}
          </span>
          <span>P90 {focusBand.p90}</span>
        </div>
      </div>

      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="w-full cursor-crosshair select-none overflow-visible"
        onMouseMove={(e) => {
          const rect = e.currentTarget.getBoundingClientRect();
          const relX = ((e.clientX - rect.left) / rect.width) * width;
          const rawIdx = Math.round(((relX - padL) / plotW) * maxIdx);
          const clamped = Math.max(0, Math.min(maxIdx, rawIdx));
          setHoverIdx(clamped);
        }}
        onClick={() => {
          if (hoverIdx !== null && onSelectTick) onSelectTick(hoverIdx);
        }}
        onMouseLeave={() => setHoverIdx(null)}
      >
        <defs>
          <linearGradient id={gradId} x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={meta.gradStart} />
            <stop offset="100%" stopColor={meta.gradEnd} />
          </linearGradient>
        </defs>

        {[0, 25, 50, 75, 100].map((v) => {
          const y = toY(v);
          return (
            <g key={v}>
              <line x1={padL} x2={width - padR} y1={y} y2={y} stroke="rgba(255,255,255,0.06)" />
              <text x={padL - 8} y={y + 3} textAnchor="end" fontSize="10" fill="#475569">
                {v}
              </text>
            </g>
          );
        })}

        {/* Blue Team Trigger Vertical Marker */}
        <line
          x1={triggerX}
          x2={triggerX}
          y1={padT}
          y2={height - padB}
          stroke="rgba(34, 211, 238, 0.55)"
          strokeWidth="1.2"
          strokeDasharray="3 4"
        />
        <text x={triggerX + 5} y={padT + 9} fontSize="10" fill="#22d3ee">
          {lang === "zh" ? `T+${triggerTick * 2}h 蓝方介入` : `T+${triggerTick * 2}h Blue Action`}
        </text>

        {/* Optional Do-Nothing Baseline Ghost Curve */}
        {baselinePath && (
          <path
            d={baselinePath}
            fill="none"
            stroke="rgba(148, 163, 184, 0.55)"
            strokeWidth="1.6"
            strokeDasharray="4 4"
          />
        )}

        {/* P10 - P90 Gradient Fan */}
        <polygon points={fanPolygon} fill={`url(#${gradId})`} />

        {/* Glowing P50 Median Curve */}
        <path
          d={medianPath}
          fill="none"
          stroke={meta.stroke}
          strokeWidth="2.4"
          strokeLinecap="round"
          style={{ filter: `drop-shadow(0 0 6px ${meta.glow})` }}
        />

        {/* Interactive Crosshair & Active Cursor */}
        <line
          x1={focusX}
          x2={focusX}
          y1={padT}
          y2={height - padB}
          stroke="rgba(255,255,255,0.18)"
          strokeWidth="1"
        />
        <circle cx={focusX} cy={focusY} r="4.5" fill="#03050a" stroke={meta.stroke} strokeWidth="2.2" />

        {/* X Axis Ticks */}
        {timeline
          .filter((_, idx) => idx % 4 === 0 || idx === timeline.length - 1)
          .map((pt) => (
            <text key={pt.tick} x={toX(pt.tick)} y={height - 6} textAnchor="middle" fontSize="10" fill="#475569">
              +{pt.hour}h
            </text>
          ))}
      </svg>
    </div>
  );
});
