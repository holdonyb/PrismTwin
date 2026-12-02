"use client";

import React from "react";
import { MousePointerClick, Network, Sparkles } from "lucide-react";
import { CSRGraphTelemetry, DistilledPolicySummary, Lang } from "@/types/prismtwin";

interface CSRGraphStripProps {
  telemetry: CSRGraphTelemetry;
  distillation: DistilledPolicySummary | null;
  selectedAction: string | null;
  spotlightLoading: boolean;
  lang: Lang;
  onOpenSpotlight: () => void;
  onSelectAction: (actionKey: string) => void;
}

export const CSRGraphStrip = React.memo(function CSRGraphStrip({
  telemetry,
  distillation,
  selectedAction,
  spotlightLoading,
  lang,
  onOpenSpotlight,
  onSelectAction,
}: CSRGraphStripProps) {
  const ad = telemetry.action_distribution;
  const segments = [
    {
      key: "REPOST_OUTRAGE",
      pct: ad.repost_outrage_pct,
      cnt: ad.counts.REPOST_OUTRAGE || 0,
      col: "#ff3b5c",
      labelZh: "转发预警",
      labelEn: "Repost",
    },
    {
      key: "QUOTE_MOCK",
      pct: ad.quote_mock_pct,
      cnt: ad.counts.QUOTE_MOCK || 0,
      col: "#e879f9",
      labelZh: "二创玩梗",
      labelEn: "Meme Mock",
    },
    {
      key: "QUERY_AI_SEARCH",
      pct: ad.query_ai_search_pct,
      cnt: ad.counts.QUERY_AI_SEARCH || 0,
      col: "#f59e0b",
      labelZh: "AI搜索核实",
      labelEn: "AI Search",
    },
    {
      key: "BOYCOTT_EXIT",
      pct: ad.boycott_exit_pct,
      cnt: ad.counts.BOYCOTT_EXIT || 0,
      col: "#ef4444",
      labelZh: "退单避雷",
      labelEn: "Boycott",
    },
    {
      key: "LIKE_ENDORSE",
      pct: ad.like_endorse_pct,
      cnt: ad.counts.LIKE_ENDORSE || 0,
      col: "#10b981",
      labelZh: "点赞背书",
      labelEn: "Endorse",
    },
    {
      key: "IGNORE",
      pct: ad.ignore_pct,
      cnt: ad.counts.IGNORE || 0,
      col: "#475569",
      labelZh: "划走观望",
      labelEn: "Ignore",
    },
  ];

  return (
    <div className="glass-panel space-y-2.5 rounded-2xl p-3.5 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-1.5">
          <Network className="h-3.5 w-3.5 text-cyan-400" />
          <span className="font-semibold text-white">
            {lang === "zh"
              ? `${telemetry.num_nodes.toLocaleString()} 异构个体离散动作涌现`
              : `${telemetry.num_nodes.toLocaleString()}-Agent Discrete Action Emergence`}
          </span>
          <span className="font-mono text-[10px] text-slate-400">
            · {telemetry.num_edges.toLocaleString()} {lang === "zh" ? "条 CSR 边" : "CSR edges"} (k̄={telemetry.avg_degree})
          </span>
        </div>
        <button
          onClick={onOpenSpotlight}
          className="flex items-center gap-1 rounded-full border border-cyan-400/35 bg-cyan-400/10 px-2.5 py-0.5 text-[10px] font-medium text-cyan-200 transition hover:bg-cyan-400/20"
        >
          <MousePointerClick className="h-3 w-3" />
          {lang === "zh" ? "点击下方任意动作抽检真实 #ID →" : "Click any action below to inspect #ID →"}
        </button>
      </div>

      {/* Multi-segment 6-action stacked bar */}
      <div className="flex h-2 w-full overflow-hidden rounded-full bg-white/[0.06]">
        {segments.map((seg) =>
          seg.pct > 0.2 ? (
            <button
              key={seg.key}
              type="button"
              onClick={() => onSelectAction(seg.key)}
              style={{ width: `${seg.pct}%`, backgroundColor: seg.col }}
              className="h-full cursor-pointer transition hover:brightness-125"
              title={`${lang === "zh" ? seg.labelZh : seg.labelEn}: ${seg.cnt.toLocaleString()} (${seg.pct}%)`}
            />
          ) : null
        )}
      </div>

      {/* Interactive Clickable Headcount Cards — clicking samples & wakes a real #ID who took this action! */}
      <div className="grid grid-cols-3 gap-1.5 sm:grid-cols-6">
        {segments.map((seg) => {
          const isSelected = selectedAction === seg.key;
          return (
            <button
              key={seg.key}
              type="button"
              onClick={() => onSelectAction(seg.key)}
              className={`group rounded-lg border px-2 py-1.5 text-left transition ${
                isSelected
                  ? "border-cyan-400 bg-cyan-400/15 shadow-[0_0_14px_rgba(34,211,238,0.22)]"
                  : "border-white/[0.07] bg-black/35 hover:border-cyan-400/50 hover:bg-white/[0.06]"
              }`}
            >
              <div className="flex items-center justify-between gap-1 text-[10px]">
                <span className="flex items-center gap-1 truncate text-slate-300 group-hover:text-white">
                  <span className="h-1.5 w-1.5 shrink-0 rounded-full" style={{ backgroundColor: seg.col }} />
                  <span className="truncate">{lang === "zh" ? seg.labelZh : seg.labelEn}</span>
                </span>
              </div>
              <div className="mt-0.5 flex items-baseline justify-between gap-1">
                <span className="font-mono text-[11px] font-semibold tabular-nums text-slate-100">
                  {seg.cnt.toLocaleString()}
                </span>
                <span className="font-mono text-[9px] text-cyan-300 opacity-80 group-hover:opacity-100">
                  {isSelected && spotlightLoading
                    ? "..."
                    : lang === "zh"
                    ? isSelected
                      ? "换1人↻"
                      : "抽检"
                    : "ID"}
                </span>
              </div>
            </button>
          );
        })}
      </div>

      {/* Online Policy Distiller Rulebook Summary */}
      {distillation && (
        <div className="rounded-xl border border-cyan-400/20 bg-cyan-400/[0.04] px-3 py-2 text-[11px] leading-relaxed text-slate-200">
          <div className="mb-0.5 flex items-center justify-between text-[10px] text-cyan-300">
            <span className="flex items-center gap-1 font-semibold">
              <Sparkles className="h-3 w-3" />
              {lang === "zh"
                ? "Gemini 3.5 在线编译策略张量 (64微画像 × 6动作)"
                : "Gemini 3.5 Distilled 64×6 Policy Tensor"}
            </span>
            <span className="font-mono text-slate-400">peer_gain={distillation.peer_cascade_gain}</span>
          </div>
          <p>{distillation.rulebook_summary[lang]}</p>
        </div>
      )}
    </div>
  );
});
