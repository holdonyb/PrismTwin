"use client";

import React, { useEffect, useState } from "react";
import {
  Dices,
  GitBranch,
  Microscope,
  Send,
  Sparkles,
  UserCheck,
} from "lucide-react";
import {
  AgentSpotlightResponse,
  GrassrootsVoiceRecord,
  IndividualAgentProfile,
  Lang,
} from "@/types/prismtwin";

interface AgentSpotlightPanelProps {
  lang: Lang;
  populationSize: number;
  spotlightSamples: IndividualAgentProfile[];
  grassrootsVoices: GrassrootsVoiceRecord[];
  activeSpotlight: AgentSpotlightResponse | null;
  spotlightLoading: boolean;
  onInspectAgent: (agentIndex: number, question?: string, hydrateLlm?: boolean) => void;
}

function actionBadgeStyle(action: string): string {
  switch (action) {
    case "LIKE_ENDORSE":
      return "bg-emerald-500/15 text-emerald-300 border-emerald-400/30";
    case "QUOTE_MOCK":
    case "REPOST_OUTRAGE":
    case "BOYCOTT_EXIT":
      return "bg-[#ff3b5c]/15 text-rose-300 border-[#ff3b5c]/30";
    case "QUERY_AI_SEARCH":
      return "bg-amber-400/15 text-amber-300 border-amber-400/30";
    default:
      return "bg-white/10 text-slate-300 border-white/15";
  }
}

export const AgentSpotlightPanel = React.memo(function AgentSpotlightPanel({
  lang,
  populationSize,
  spotlightSamples,
  grassrootsVoices,
  activeSpotlight,
  spotlightLoading,
  onInspectAgent,
}: AgentSpotlightPanelProps) {
  const [inputIndex, setInputIndex] = useState<string>("3842");
  const [customQ, setCustomQ] = useState<string>("");

  const maxIdx = Math.max(0, populationSize - 1);
  const currentProfile = activeSpotlight?.profile || spotlightSamples[0] || null;

  useEffect(() => {
    if (activeSpotlight?.profile) {
      setInputIndex(String(activeSpotlight.profile.agent_index));
    }
  }, [activeSpotlight]);

  const triggerIdLookup = (idx: number, hydrate = true) => {
    const clamped = Math.max(0, Math.min(maxIdx, Math.floor(idx)));
    setInputIndex(String(clamped));
    onInspectAgent(clamped, customQ.trim() || undefined, hydrate);
  };

  return (
    <div className="max-h-[620px] space-y-3 overflow-y-auto pr-1 text-xs">
      {/* 1. Arbitrary #ID Microscope Selector Bar */}
      <div className="rounded-xl border border-cyan-400/25 bg-cyan-400/[0.04] p-3">
        <div className="mb-2 flex items-center justify-between">
          <span className="flex items-center gap-1.5 font-semibold text-cyan-200">
            <Microscope className="h-3.5 w-3.5 text-cyan-400" />
            {lang === "zh"
              ? `个体显微镜 · 抽检 #0 ~ #${maxIdx.toLocaleString()}`
              : `Agent Microscope · #0 ~ #${maxIdx.toLocaleString()}`}
          </span>
          <button
            onClick={() => triggerIdLookup(Math.floor(Math.random() * populationSize), true)}
            disabled={spotlightLoading}
            className="flex items-center gap-1 rounded-full border border-white/15 bg-white/[0.05] px-2.5 py-0.5 text-[10px] font-medium text-slate-200 hover:border-cyan-400/50 hover:text-white disabled:opacity-40"
          >
            <Dices className="h-3 w-3 text-cyan-300" />
            {lang === "zh" ? "随机抽检 #ID" : "Random #ID"}
          </button>
        </div>

        <div className="flex gap-1.5">
          <div className="relative flex-1">
            <span className="pointer-events-none absolute left-2.5 top-1/2 -translate-y-1/2 font-mono text-[11px] text-cyan-400">
              #
            </span>
            <input
              type="number"
              min={0}
              max={maxIdx}
              value={inputIndex}
              onChange={(e) => setInputIndex(e.target.value)}
              className="w-full rounded-lg border border-white/12 bg-black/55 py-1.5 pl-6 pr-2 font-mono text-xs text-white focus:border-cyan-400/60 focus:outline-none"
            />
          </div>
          <button
            onClick={() => triggerIdLookup(Number(inputIndex) || 0, true)}
            disabled={spotlightLoading}
            className="flex items-center gap-1 rounded-lg bg-cyan-400 px-3 py-1.5 text-[11px] font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:opacity-40"
          >
            <Sparkles className="h-3 w-3" />
            {spotlightLoading
              ? lang === "zh"
                ? "唤醒中..."
                : "Hydrating..."
              : lang === "zh"
              ? "具身唤醒该个体"
              : "Hydrate #ID"}
          </button>
        </div>

        {spotlightSamples.length > 0 && (
          <div className="mt-2 flex flex-wrap gap-1">
            {spotlightSamples.slice(0, 6).map((sp) => {
              const isCur = currentProfile?.agent_index === sp.agent_index;
              return (
                <button
                  key={sp.agent_index}
                  onClick={() => triggerIdLookup(sp.agent_index, true)}
                  className={`rounded-full border px-2 py-0.5 font-mono text-[10px] transition ${
                    isCur
                      ? "border-cyan-400 bg-cyan-400/20 text-cyan-200"
                      : "border-white/10 bg-white/[0.03] text-slate-400 hover:border-white/25 hover:text-white"
                  }`}
                >
                  #{String(sp.agent_index).padStart(5, "0")}
                </button>
              );
            })}
          </div>
        )}
      </div>

      {/* 2. Selected Individual #ID Full CSR Ego-Graph & Diary Card */}
      {currentProfile && (
        <div className="space-y-2.5 rounded-xl border border-white/[0.09] bg-white/[0.025] p-3">
          <div className="flex flex-wrap items-center justify-between gap-1.5">
            <div className="flex items-center gap-1.5">
              <span className="rounded bg-cyan-400/15 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-cyan-300">
                #{String(currentProfile.agent_index).padStart(5, "0")}
              </span>
              <span className="font-mono text-[11px] font-semibold text-white">{currentProfile.handle}</span>
              <span className="text-[10px] text-slate-400">{currentProfile.age_bracket}</span>
            </div>
            <span
              className={`rounded-full border px-2 py-0.5 font-mono text-[10px] font-medium ${actionBadgeStyle(
                currentProfile.primary_action
              )}`}
            >
              {currentProfile.action_label[lang]}
            </span>
          </div>

          <div className="text-[11px] font-medium text-slate-200">{currentProfile.micro_label[lang]}</div>

          <div className="grid grid-cols-3 gap-1.5 rounded-lg bg-black/40 p-2 font-mono text-[10px]">
            <div>
              <div className="text-slate-500">{lang === "zh" ? "CSR 好友恐慌" : "CSR Peers Panic"}</div>
              <div className="mt-0.5 font-semibold text-rose-300">
                {currentProfile.panicking_friends} / {currentProfile.out_degree}
              </div>
            </div>
            <div>
              <div className="text-slate-500">{lang === "zh" ? "好友圈立场均值" : "Peer Stance"}</div>
              <div className="mt-0.5 font-semibold text-slate-200">
                {currentProfile.peer_mean_stance >= 0 ? "+" : ""}
                {currentProfile.peer_mean_stance.toFixed(2)}
              </div>
            </div>
            <div>
              <div className="text-slate-500">{lang === "zh" ? "个体立场变化" : "Belief Shift"}</div>
              <div className="mt-0.5 font-semibold text-cyan-300">
                {currentProfile.belief_initial.toFixed(2)} → {currentProfile.belief_final.toFixed(2)}
              </div>
            </div>
          </div>

          {/* Clickable CSR Ego-Neighbors — Walk across the 50,000-node social graph! */}
          {currentProfile.ego_neighbors.length > 0 && (
            <div>
              <div className="mb-1 flex items-center gap-1 text-[10px] font-medium text-slate-400">
                <GitBranch className="h-3 w-3 text-cyan-400" />
                {lang === "zh"
                  ? "CSR 真实社交连接（点击任意好友 #ID 顺藤摸瓜跳转）："
                  : "CSR Social Connections (click any peer #ID to hop across graph):"}
              </div>
              <div className="flex flex-wrap gap-1">
                {currentProfile.ego_neighbors.slice(0, 6).map((nbr) => (
                  <button
                    key={nbr.neighbor_index}
                    onClick={() => triggerIdLookup(nbr.neighbor_index, true)}
                    className="rounded-md border border-white/10 bg-black/45 px-2 py-0.5 font-mono text-[10px] text-slate-300 transition hover:border-cyan-400/60 hover:text-cyan-200"
                    title={nbr.micro_label[lang]}
                  >
                    #{String(nbr.neighbor_index).padStart(5, "0")} ·{" "}
                    <span className={nbr.stance < -0.25 ? "text-rose-300" : nbr.stance > 0.2 ? "text-emerald-300" : "text-slate-400"}>
                      {nbr.stance >= 0 ? "+" : ""}
                      {nbr.stance.toFixed(2)}
                    </span>
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* 48h Personal Diary */}
          <div className="space-y-1 rounded-lg border border-white/[0.06] bg-black/35 p-2 text-[10px] text-slate-300">
            {currentProfile.diary.map((entry, idx) => (
              <div key={idx} className="leading-relaxed">
                · {entry[lang]}
              </div>
            ))}
          </div>

          {/* Live 1-on-1 Embodied Interview Box */}
          <div className="pt-1">
            <div className="flex gap-1.5">
              <input
                type="text"
                value={customQ}
                onChange={(e) => setCustomQ(e.target.value)}
                placeholder={
                  lang === "zh"
                    ? `直接问 #${String(currentProfile.agent_index).padStart(5, "0")}：怎么改回应你才不会退单？`
                    : `Ask #${String(currentProfile.agent_index).padStart(5, "0")} directly...`
                }
                className="flex-1 rounded-lg border border-white/10 bg-black/55 px-2.5 py-1.5 text-[11px] text-white placeholder:text-slate-500 focus:border-cyan-400/60 focus:outline-none"
              />
              <button
                onClick={() => triggerIdLookup(currentProfile.agent_index, true)}
                disabled={spotlightLoading}
                className="flex items-center gap-1 rounded-lg border border-cyan-400/40 bg-cyan-400/15 px-2.5 py-1.5 text-[11px] font-medium text-cyan-200 hover:bg-cyan-400/25 disabled:opacity-40"
              >
                <Send className="h-3 w-3" />
                {lang === "zh" ? "对话" : "Ask"}
              </button>
            </div>

            {activeSpotlight && activeSpotlight.profile.agent_index === currentProfile.agent_index && (
              <div className="mt-2 space-y-1.5 rounded-lg border border-cyan-400/25 bg-cyan-400/[0.06] p-2.5">
                <div className="flex items-center justify-between text-[10px] text-cyan-300">
                  <span className="flex items-center gap-1 font-semibold">
                    <UserCheck className="h-3 w-3" />
                    {lang === "zh" ? "第一人称具身回答" : "Embodied First-Person Reply"}
                  </span>
                  <span className="font-mono text-[9px] text-slate-400">{activeSpotlight.llm_mode}</span>
                </div>
                <p className="text-xs leading-relaxed text-slate-100">{activeSpotlight.hydrated_reply[lang]}</p>
                <div className="rounded bg-black/40 px-2 py-1 text-[10px] text-emerald-300">
                  <span className="font-semibold">
                    {lang === "zh" ? "态度反转条件：" : "Flip Condition: "}
                  </span>
                  {activeSpotlight.flip_condition[lang]}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* 3. Scheme C: 8 Sampled Grassroots Representative Voices */}
      {grassrootsVoices.length > 0 && (
        <div className="space-y-2 pt-1">
          <div className="flex items-center justify-between text-[11px] font-semibold text-slate-300">
            <span>
              {lang === "zh"
                ? `草根代表并发原声（${grassrootsVoices.length} 位真实 #ID 抽样）`
                : `Grassroots Voices (${grassrootsVoices.length} Sampled #IDs)`}
            </span>
            <span className="font-mono text-[10px] text-slate-500">
              {lang === "zh" ? "点击卡片查看图谱" : "Click to inspect"}
            </span>
          </div>
          {grassrootsVoices.map((gv) => (
            <button
              key={gv.agent_index}
              onClick={() => triggerIdLookup(gv.agent_index, true)}
              className="w-full rounded-xl border border-white/[0.07] bg-white/[0.02] p-2.5 text-left transition hover:border-cyan-400/40 hover:bg-white/[0.04]"
            >
              <div className="mb-1 flex flex-wrap items-center justify-between gap-1">
                <div className="flex items-center gap-1.5">
                  <span className="rounded bg-white/10 px-1.5 py-0.5 font-mono text-[9px] text-cyan-300">
                    #{String(gv.agent_index).padStart(5, "0")}
                  </span>
                  <span className="font-mono text-[10px] font-semibold text-slate-200">{gv.handle}</span>
                  <span className="font-mono text-[9px] text-rose-300">
                    {lang === "zh" ? `好友恐慌 ${gv.friends_panicking_ratio}` : `Peers ${gv.friends_panicking_ratio}`}
                  </span>
                </div>
                <span
                  className={`rounded-full border px-1.5 py-0.5 font-mono text-[9px] ${actionBadgeStyle(
                    gv.discrete_action
                  )}`}
                >
                  {gv.action_label[lang]}
                </span>
              </div>
              <p className="text-xs leading-relaxed text-slate-100">{gv.comment[lang]}</p>
              <div className="mt-1 text-[10px] text-slate-400">{gv.inner_reason[lang]}</div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
});
