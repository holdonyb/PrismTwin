"use client";

import React, { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Bot,
  Globe,
  Play,
  Radar,
  Scale,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { ContagionMap } from "@/components/ContagionMap";
import { FanChart } from "@/components/FanChart";
import {
  CompareResult,
  Lang,
  ScenarioConfig,
  SimulationResult,
} from "@/types/prismtwin";

const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export default function HomePage() {
  const [lang, setLang] = useState<Lang>("zh");
  const [scenarios, setScenarios] = useState<ScenarioConfig[]>([]);
  const [selectedScenarioId, setSelectedScenarioId] = useState<string>("ev_battery_swarm");
  const [selectedStrategyId, setSelectedStrategyId] = useState<string>("engineering_teardown");
  const [triggerHour, setTriggerHour] = useState<number>(6);
  const [swarmMultiplier, setSwarmMultiplier] = useState<number>(1.0);
  const [forYouWeight, setForYouWeight] = useState<number>(0.7);
  const [metric, setMetric] = useState<"panic" | "trust" | "geo_pollution_pct" | "viral_reach_pct">("panic");

  const [result, setResult] = useState<SimulationResult | null>(null);
  const [comparison, setComparison] = useState<CompareResult | null>(null);
  const [loading, setLoading] = useState<boolean>(false);
  const [comparing, setComparing] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const currentScenario = scenarios.find((s) => s.id === selectedScenarioId) || null;

  useEffect(() => {
    fetch(`${API_BASE}/api/scenarios`)
      .then((res) => {
        if (!res.ok) throw new Error("Failed to load scenarios");
        return res.json();
      })
      .then((data: ScenarioConfig[]) => {
        setScenarios(data);
        if (data.length > 0) {
          setSelectedScenarioId(data[0].id);
          setSelectedStrategyId(data[0].strategies[2]?.id || data[0].strategies[0].id);
          setTriggerHour((data[0].strategies[2]?.default_trigger_tick ?? 3) * 2);
        }
      })
      .catch(() => {
        setError(
          "Backend API unreachable at " +
            API_BASE +
            ". Start FastAPI with `uvicorn prismtwin.api.app:app --port 8000`."
        );
      });
  }, []);

  const runSimulation = async (
    scenarioId = selectedScenarioId,
    strategyId = selectedStrategyId,
    hour = triggerHour
  ) => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/simulations/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          scenario_id: scenarioId,
          strategy_id: strategyId,
          trigger_tick: Math.round(hour / 2),
          population_size: 10000,
          ensemble_size: 16,
          ticks: 24,
          red_swarm_multiplier: swarmMultiplier,
          for_you_weight: forYouWeight,
          seed: 42,
        }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: SimulationResult = await res.json();
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Simulation failed");
    } finally {
      setLoading(false);
    }
  };

  const runComparison = async () => {
    if (!currentScenario) return;
    setComparing(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/simulations/compare`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          scenario_id: currentScenario.id,
          strategy_ids: currentScenario.strategies.map((s) => s.id),
          trigger_tick: Math.round(triggerHour / 2),
          population_size: 10000,
          ensemble_size: 12,
          ticks: 24,
          red_swarm_multiplier: swarmMultiplier,
          seed: 42,
        }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: CompareResult = await res.json();
      setComparison(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Comparison failed");
    } finally {
      setComparing(false);
    }
  };

  useEffect(() => {
    if (scenarios.length > 0 && selectedScenarioId && selectedStrategyId && !result) {
      runSimulation(selectedScenarioId, selectedStrategyId, triggerHour);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scenarios]);

  const handleScenarioChange = (id: string) => {
    const sc = scenarios.find((s) => s.id === id);
    if (!sc) return;
    setSelectedScenarioId(id);
    const defaultStrat = sc.strategies[2] || sc.strategies[0];
    setSelectedStrategyId(defaultStrat.id);
    setTriggerHour(defaultStrat.default_trigger_tick * 2);
    setComparison(null);
    runSimulation(id, defaultStrat.id, defaultStrat.default_trigger_tick * 2);
  };

  return (
    <div className="min-h-screen bg-[#060913] text-slate-100">
      {/* Top Tactical Command Bar */}
      <header className="sticky top-0 z-20 border-b border-slate-800/80 bg-[#060913]/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-cyan-500/15 ring-1 ring-cyan-400/30">
              <Radar className="h-5 w-5 text-cyan-400" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <h1 className="text-base font-bold tracking-tight text-white">PrismTwin</h1>
                <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-cyan-300">
                  v0.1 OSS
                </span>
              </div>
              <p className="text-xs text-slate-400">
                {lang === "zh"
                  ? "开源反事实叙事风洞 · 10,000 分层智能体蒙特卡洛沙盘"
                  : "Open-Core Counterfactual Narrative Wind Tunnel · 10k Tiered Ensemble"}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setLang(lang === "zh" ? "en" : "zh")}
              className="flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-200 hover:border-cyan-500/50"
            >
              <Globe className="h-3.5 w-3.5 text-cyan-400" />
              {lang === "zh" ? "EN / 中文" : "中文 / EN"}
            </button>
            <button
              onClick={runComparison}
              disabled={comparing || !currentScenario}
              className="flex items-center gap-1.5 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-xs font-semibold text-amber-300 hover:bg-amber-500/20 disabled:opacity-50"
            >
              <Scale className="h-3.5 w-3.5" />
              {comparing
                ? lang === "zh"
                  ? "全策略对撞中..."
                  : "Comparing..."
                : lang === "zh"
                ? "4策略平行对撞"
                : "Compare All 4"}
            </button>
            <button
              onClick={() => runSimulation()}
              disabled={loading || !currentScenario}
              className="flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3.5 py-1.5 text-xs font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
            >
              <Play className="h-3.5 w-3.5 fill-current" />
              {loading
                ? lang === "zh"
                  ? "推演中..."
                  : "Running..."
                : lang === "zh"
                ? "启动集合推演"
                : "Run Ensemble"}
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-7xl px-4 py-5">
        {error && (
          <div className="mb-4 rounded-xl border border-rose-500/40 bg-rose-950/40 px-4 py-3 text-xs text-rose-200">
            {error}
          </div>
        )}

        {/* Scenario Switcher Tabs */}
        <div className="mb-5 grid grid-cols-1 gap-3 md:grid-cols-3">
          {scenarios.map((sc) => {
            const active = sc.id === selectedScenarioId;
            return (
              <button
                key={sc.id}
                onClick={() => handleScenarioChange(sc.id)}
                className={`rounded-xl border p-3.5 text-left transition ${
                  active
                    ? "border-cyan-400/70 bg-cyan-950/25 shadow-[0_0_24px_rgba(34,211,238,0.12)]"
                    : "border-slate-800/80 bg-[#0c1222] hover:border-slate-700"
                }`}
              >
                <div className="mb-1 flex items-center justify-between">
                  <span className="text-xs font-semibold text-white">{sc.title[lang]}</span>
                  <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">
                    {sc.domain}
                  </span>
                </div>
                <p className="line-clamp-2 text-xs text-slate-400">{sc.subtitle[lang]}</p>
              </button>
            );
          })}
        </div>

        {/* Main 3-Column War Room */}
        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          {/* Left Column: Blue Team Controls & Sliders */}
          <section className="space-y-4 lg:col-span-3">
            {currentScenario && (
              <div className="rounded-xl border border-slate-800/90 bg-[#0c1222] p-4">
                <h2 className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-cyan-400">
                  <ShieldCheck className="h-4 w-4" />
                  {lang === "zh" ? "蓝方反事实预案注入" : "Blue Team Counterfactuals"}
                </h2>
                <div className="space-y-2">
                  {currentScenario.strategies.map((st) => {
                    const active = st.id === selectedStrategyId;
                    return (
                      <button
                        key={st.id}
                        onClick={() => {
                          setSelectedStrategyId(st.id);
                          runSimulation(currentScenario.id, st.id, triggerHour);
                        }}
                        className={`w-full rounded-lg border p-2.5 text-left transition ${
                          active
                            ? "border-cyan-400 bg-cyan-500/10"
                            : "border-slate-800 bg-slate-900/60 hover:border-slate-700"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-1">
                          <span className="text-xs font-semibold text-slate-100">
                            {st.name[lang]}
                          </span>
                          {st.streisand_risk >= 0.5 && (
                            <span className="rounded bg-rose-500/20 px-1.5 py-0.5 text-[10px] text-rose-300">
                              {lang === "zh" ? "反弹高危" : "Rebound"}
                            </span>
                          )}
                        </div>
                        <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
                          {st.description[lang]}
                        </p>
                      </button>
                    );
                  })}
                </div>

                {/* Wind Tunnel Parameters */}
                <div className="mt-4 space-y-3 border-t border-slate-800 pt-4 text-xs">
                  <div>
                    <div className="mb-1 flex justify-between text-slate-300">
                      <span>{lang === "zh" ? "干预介入时间" : "Intervention Timing"}</span>
                      <span className="font-mono text-cyan-300">T+{triggerHour}h</span>
                    </div>
                    <input
                      type="range"
                      min={2}
                      max={24}
                      step={2}
                      value={triggerHour}
                      onChange={(e) => setTriggerHour(Number(e.target.value))}
                      className="w-full accent-cyan-400"
                    />
                  </div>

                  <div>
                    <div className="mb-1 flex justify-between text-slate-300">
                      <span>{lang === "zh" ? "红方 AI 水军强度" : "Red AI Swarm Intensity"}</span>
                      <span className="font-mono text-rose-300">{swarmMultiplier.toFixed(1)}x</span>
                    </div>
                    <input
                      type="range"
                      min={0.2}
                      max={1.8}
                      step={0.2}
                      value={swarmMultiplier}
                      onChange={(e) => setSwarmMultiplier(Number(e.target.value))}
                      className="w-full accent-rose-500"
                    />
                  </div>

                  <div>
                    <div className="mb-1 flex justify-between text-slate-300">
                      <span>{lang === "zh" ? "算法推荐流占比 (For-You)" : "For-You Feed Weight"}</span>
                      <span className="font-mono text-amber-300">{Math.round(forYouWeight * 100)}%</span>
                    </div>
                    <input
                      type="range"
                      min={0.2}
                      max={0.95}
                      step={0.05}
                      value={forYouWeight}
                      onChange={(e) => setForYouWeight(Number(e.target.value))}
                      className="w-full accent-amber-400"
                    />
                  </div>
                </div>
              </div>
            )}
          </section>

          {/* Center Column: Telemetry KPIs + Contagion Map + Fan Chart */}
          <section className="space-y-4 lg:col-span-6">
            {result && (
              <>
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  <div className="rounded-xl border border-slate-800/90 bg-[#0c1222] p-3">
                    <div className="text-[11px] text-slate-400">
                      {lang === "zh" ? "P90 峰值恐慌" : "P90 Peak Panic"}
                    </div>
                    <div className="mt-1 text-xl font-bold text-rose-400">
                      {result.summary.peak_panic_p90}%
                    </div>
                    <div className="text-[10px] text-slate-500">
                      P50: {result.summary.peak_panic_p50}%
                    </div>
                  </div>
                  <div className="rounded-xl border border-slate-800/90 bg-[#0c1222] p-3">
                    <div className="text-[11px] text-slate-400">
                      {lang === "zh" ? "48h 终态信任" : "48h Final Trust"}
                    </div>
                    <div className="mt-1 text-xl font-bold text-emerald-400">
                      {result.summary.final_trust_p50}
                    </div>
                    <div className="text-[10px] text-slate-500">/ 100</div>
                  </div>
                  <div className="rounded-xl border border-slate-800/90 bg-[#0c1222] p-3">
                    <div className="text-[11px] text-slate-400">
                      {lang === "zh" ? "AI搜索污染度" : "GEO Pollution"}
                    </div>
                    <div className="mt-1 text-xl font-bold text-amber-400">
                      {result.summary.final_geo_pollution_p50}%
                    </div>
                    <div className="text-[10px] text-slate-500">RAG Top-K</div>
                  </div>
                  <div className="rounded-xl border border-slate-800/90 bg-[#0c1222] p-3">
                    <div className="text-[11px] text-slate-400">
                      {lang === "zh" ? "综合尾部风险" : "Escalation Risk"}
                    </div>
                    <div className="mt-1 text-xl font-bold text-cyan-300">
                      {result.summary.escalation_risk_score}
                    </div>
                    <div className="text-[10px] text-slate-500">
                      {result.ensemble_size} worlds · {result.summary.elapsed_ms}ms
                    </div>
                  </div>
                </div>

                <ContagionMap
                  clusters={result.clusters}
                  streisandProb={result.summary.streisand_probability}
                  lang={lang}
                />

                <div className="rounded-xl border border-slate-800/90 bg-[#0c1222] p-4">
                  <div className="mb-3 flex flex-wrap gap-1.5">
                    {(
                      [
                        ["panic", "Panic", "恐慌指数"],
                        ["trust", "Trust", "品牌信任"],
                        ["geo_pollution_pct", "GEO Pollution", "AI搜索污染"],
                        ["viral_reach_pct", "Viral Reach", "推荐流触达"],
                      ] as const
                    ).map(([k, enL, zhL]) => (
                      <button
                        key={k}
                        onClick={() => setMetric(k)}
                        className={`rounded-md px-2.5 py-1 text-xs font-medium transition ${
                          metric === k
                            ? "bg-cyan-500/20 text-cyan-300 ring-1 ring-cyan-500/40"
                            : "bg-slate-900 text-slate-400 hover:text-slate-200"
                        }`}
                      >
                        {lang === "zh" ? zhL : enL}
                      </button>
                    ))}
                  </div>
                  <FanChart
                    timeline={result.timeline}
                    metric={metric}
                    triggerTick={result.trigger_tick}
                    lang={lang}
                  />
                </div>
              </>
            )}
          </section>

          {/* Right Column: Comparison Leaderboard + Watermarked Synthetic Feed */}
          <section className="space-y-4 lg:col-span-3">
            {comparison && currentScenario && (
              <div className="rounded-xl border border-amber-500/35 bg-amber-950/15 p-4">
                <h3 className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-amber-300">
                  <Sparkles className="h-4 w-4" />
                  {lang === "zh" ? "4策略平行对撞结论" : "Counterfactual Strategy Matrix"}
                </h3>
                <p className="mb-3 text-[11px] leading-relaxed text-amber-100/90">
                  {comparison.recommendation_reason[lang]}
                </p>
                <div className="space-y-1.5">
                  {[...comparison.runs]
                    .sort((a, b) => a.summary.escalation_risk_score - b.summary.escalation_risk_score)
                    .map((r) => {
                      const st = currentScenario.strategies.find((s) => s.id === r.strategy_id);
                      const isBest = r.strategy_id === comparison.recommended_strategy_id;
                      return (
                        <div
                          key={r.run_id}
                          className={`flex items-center justify-between rounded-lg px-2.5 py-1.5 text-xs ${
                            isBest
                              ? "bg-emerald-500/15 ring-1 ring-emerald-500/40"
                              : "bg-slate-900/70"
                          }`}
                        >
                          <span className="truncate pr-2 font-medium text-slate-200">
                            {st?.name[lang] || r.strategy_id}
                          </span>
                          <span className="font-mono text-[11px] text-slate-300">
                            {r.summary.escalation_risk_score}
                          </span>
                        </div>
                      );
                    })}
                </div>
              </div>
            )}

            {result && (
              <div className="rounded-xl border border-slate-800/90 bg-[#0c1222] p-4">
                <div className="mb-3 flex items-center justify-between">
                  <h3 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-200">
                    <Activity className="h-4 w-4 text-cyan-400" />
                    {lang === "zh" ? "沙盒演进情报流" : "Synthetic Discourse Feed"}
                  </h3>
                  <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[9px] font-mono text-slate-400">
                    GB-45438-SIM
                  </span>
                </div>

                <div className="space-y-3">
                  {result.sample_posts.map((post) => (
                    <div
                      key={post.id}
                      className="rounded-lg border border-slate-800/80 bg-slate-950/60 p-2.5 text-xs"
                    >
                      <div className="mb-1 flex items-center justify-between gap-2">
                        <span className="flex items-center gap-1 font-mono text-[11px] text-cyan-300">
                          {post.author_tier === "red_swarm" && (
                            <Bot className="h-3 w-3 text-rose-400" />
                          )}
                          {post.author_handle}
                        </span>
                        <span className="text-[10px] text-slate-500">T+{post.hour}h</span>
                      </div>
                      <p className="text-[11px] leading-relaxed text-slate-300">
                        {post.content[lang]}
                      </p>
                      <div className="mt-1.5 flex items-center justify-between text-[10px] text-slate-500">
                        <span>{post.channel}</span>
                        <span className="text-amber-400/80">
                          {lang === "zh" ? "合成推演水印" : "SYNTHETIC SIM"}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>

                <div className="mt-4 rounded-lg border border-slate-800 bg-slate-900/50 p-2.5 text-[10px] leading-relaxed text-slate-400">
                  <div className="mb-1 flex items-center gap-1 font-semibold text-slate-300">
                    <AlertTriangle className="h-3 w-3 text-amber-400" />
                    {lang === "zh" ? "安全与推演边界声明" : "Sandbox Notice"}
                  </div>
                  {result.watermark_notice[lang]}
                </div>
              </div>
            )}
          </section>
        </div>
      </main>
    </div>
  );
}
