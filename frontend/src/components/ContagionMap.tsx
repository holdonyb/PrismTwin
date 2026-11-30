"use client";

import React from "react";
import { ClusterNodeTelemetry, Lang } from "@/types/prismtwin";

interface ContagionMapProps {
  clusters: ClusterNodeTelemetry[];
  streisandProb: number;
  activeHour: number;
  selectedClusterId: string | null;
  onSelectCluster: (cluster: ClusterNodeTelemetry) => void;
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

export const ContagionMap = React.memo(function ContagionMap({
  clusters,
  streisandProb,
  activeHour,
  selectedClusterId,
  onSelectCluster,
  lang,
}: ContagionMapProps) {
  const byId = Object.fromEntries(clusters.map((c) => [c.id, c]));

  return (
    <div className="relative overflow-hidden rounded-xl border border-slate-800/90 bg-[#070d1b] p-4">
      <div className="mb-2 flex items-center justify-between gap-2">
        <div>
          <h3 className="text-sm font-semibold text-slate-100">
            {lang === "zh"
              ? `人群认知传染拓扑图 · T+${activeHour}h（点击节点追问群体动机）`
              : `Population Contagion Topology · T+${activeHour}h (Click node to interrogate)`}
          </h3>
          <p className="text-xs text-slate-400">
            {lang === "zh"
              ? "节点半径 = 人群占比；红色扩散圈 = 恐慌极化击穿阈值"
              : "Node radius = demographic share; crimson pulse = panic escalation"}
          </p>
        </div>
        {streisandProb >= 35 && (
          <span className="shrink-0 rounded-full border border-rose-500/40 bg-rose-500/15 px-2.5 py-1 text-xs font-medium text-rose-300">
            {lang === "zh"
              ? `史翠珊反弹 ${streisandProb}%`
              : `Streisand ${streisandProb}%`}
          </span>
        )}
      </div>

      <svg viewBox="0 0 100 92" className="h-64 w-full select-none">
        <circle cx="50" cy="48" r="22" fill="none" stroke="rgba(56,189,248,0.08)" strokeDasharray="2 2" />
        <circle cx="50" cy="48" r="38" fill="none" stroke="rgba(56,189,248,0.06)" strokeDasharray="2 2" />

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
              stroke={heat > 45 ? "rgba(244,63,94,0.42)" : "rgba(56,189,248,0.22)"}
              strokeWidth={heat > 45 ? "0.8" : "0.45"}
            />
          );
        })}

        {clusters.map((c) => {
          const color = nodeColor(c.panic_pct, c.avg_sentiment);
          const radius = Math.max(4.5, Math.min(8.5, 3.8 + c.share_pct * 0.16));
          const isSelected = selectedClusterId === c.id;
          return (
            <g
              key={c.id}
              onClick={() => onSelectCluster(c)}
              className="cursor-pointer transition-opacity hover:opacity-95"
            >
              {c.panic_pct >= 40 && (
                <circle
                  cx={c.x}
                  cy={c.y}
                  r={radius + 2.6}
                  fill="none"
                  stroke={color}
                  strokeWidth="0.65"
                  opacity="0.5"
                />
              )}
              {isSelected && (
                <circle
                  cx={c.x}
                  cy={c.y}
                  r={radius + 3.6}
                  fill="none"
                  stroke="#38bdf8"
                  strokeWidth="0.9"
                  strokeDasharray="1.5 1.2"
                />
              )}
              <circle
                cx={c.x}
                cy={c.y}
                r={radius}
                fill={color}
                fillOpacity="0.24"
                stroke={color}
                strokeWidth="0.9"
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
});
