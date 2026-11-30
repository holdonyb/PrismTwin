"use client";

import React from "react";
import { ClusterNodeTelemetry, Lang } from "@/types/prismtwin";

interface ContagionMapProps {
  clusters: ClusterNodeTelemetry[];
  streisandProb: number;
  lang: Lang;
}

const EDGES: [string, string][] = [
  ["MemeMaker", "Skeptic"],
  ["MemeMaker", "Opportunist"],
  ["Skeptic", "PanicTrader"],
  ["Opportunist", "PanicTrader"],
  ["Opportunist", "Loyalist"],
  ["FactChecker", "Opportunist"],
  ["FactChecker", "Loyalist"],
  ["FactChecker", "PanicTrader"],
];

function nodeColor(panicPct: number, avgSentiment: number): string {
  if (panicPct >= 55 || avgSentiment < -0.35) return "#f43f5e";
  if (panicPct >= 30 || avgSentiment < -0.1) return "#f59e0b";
  if (avgSentiment > 0.25) return "#10b981";
  return "#38bdf8";
}

export function ContagionMap({ clusters, streisandProb, lang }: ContagionMapProps) {
  const byId = Object.fromEntries(clusters.map((c) => [c.id, c]));

  return (
    <div className="relative overflow-hidden rounded-xl border border-slate-800/90 bg-[#070d1b] p-4">
      <div className="mb-2 flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold text-slate-100">
            {lang === "zh"
              ? "人群认知传染拓扑图（For-You 推荐赛马场）"
              : "Population Contagion Topology (For-You Velocity Pool)"}
          </h3>
          <p className="text-xs text-slate-400">
            {lang === "zh"
              ? "节点大小 = 人群占比；脉冲红圈 = 恐慌/情绪极化击穿阈值"
              : "Node radius = demographic share; pulsing crimson = panic escalation"}
          </p>
        </div>
        {streisandProb >= 35 && (
          <span className="rounded-full border border-rose-500/40 bg-rose-500/15 px-2.5 py-1 text-xs font-medium text-rose-300">
            {lang === "zh"
              ? `史翠珊反弹警报 ${streisandProb}%`
              : `Streisand Rebound ${streisandProb}%`}
          </span>
        )}
      </div>

      <svg viewBox="0 0 100 92" className="h-64 w-full">
        {/* Subtle tactical radar rings */}
        <circle cx="50" cy="48" r="22" fill="none" stroke="rgba(56,189,248,0.08)" strokeDasharray="2 2" />
        <circle cx="50" cy="48" r="38" fill="none" stroke="rgba(56,189,248,0.06)" strokeDasharray="2 2" />

        {/* Propagation arcs */}
        {EDGES.map(([aId, bId]) => {
          const a = byId[aId];
          const b = byId[bId];
          if (!a || !b) return null;
          const heat = (a.panic_pct + b.panic_pct) / 2;
          return (
            <line
              key={`${aId}-${bId}`}
              x1={a.x}
              y1={a.y}
              x2={b.x}
              y2={b.y}
              stroke={heat > 45 ? "rgba(244,63,94,0.38)" : "rgba(56,189,248,0.22)"}
              strokeWidth={heat > 45 ? "0.75" : "0.45"}
            />
          );
        })}

        {/* Cluster nodes */}
        {clusters.map((c) => {
          const color = nodeColor(c.panic_pct, c.avg_sentiment);
          const radius = Math.max(4.5, Math.min(8.5, 3.8 + c.share_pct * 0.16));
          return (
            <g key={c.id}>
              {c.panic_pct >= 40 && (
                <circle
                  cx={c.x}
                  cy={c.y}
                  r={radius + 2.5}
                  fill="none"
                  stroke={color}
                  strokeWidth="0.6"
                  opacity="0.45"
                />
              )}
              <circle
                cx={c.x}
                cy={c.y}
                r={radius}
                fill={color}
                fillOpacity="0.22"
                stroke={color}
                strokeWidth="0.85"
              />
              <text
                x={c.x}
                y={c.y + 0.8}
                textAnchor="middle"
                fontSize="2.7"
                fontWeight="700"
                fill="#f8fafc"
              >
                {Math.round(c.panic_pct)}%
              </text>
              <text
                x={c.x}
                y={c.y + radius + 3.6}
                textAnchor="middle"
                fontSize="2.6"
                fill="#cbd5e1"
              >
                {c.label[lang]}
              </text>
              <text
                x={c.x}
                y={c.y + radius + 6.4}
                textAnchor="middle"
                fontSize="2.1"
                fill="#64748b"
              >
                {lang === "zh"
                  ? `触达 ${Math.round(c.exposed_pct)}% · 占比 ${c.share_pct}%`
                  : `Reach ${Math.round(c.exposed_pct)}% · ${c.share_pct}%`}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
