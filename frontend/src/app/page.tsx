"use client";

import dynamic from "next/dynamic";
import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Bot,
  Database,
  Globe,
  KeyRound,
  MessageSquare,
  Pause,
  Play,
  Radar,
  Scale,
  Search,
  Send,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { ContagionMap } from "@/components/ContagionMap";
import { FanChart } from "@/components/FanChart";
import {
  BenchmarkSuiteReport,
  BYOKConfig,
  ClusterNodeTelemetry,
  CompareResult,
  InterrogateResponse,
  Lang,
  ScenarioConfig,
  SimulationResult,
} from "@/types/prismtwin";

const BYOKDrawer = dynamic(
  () => import("@/components/BYOKDrawer").then((m) => m.BYOKDrawer),
  { ssr: false }
);

const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

interface DemoPayload {
  scenarios: ScenarioConfig[];
  comparisons: Record<string, CompareResult>;
  benchmark: BenchmarkSuiteReport;
}

export default function HomePage() {
  const [lang, setLang] = useState<Lang>("zh");
  const [backendOnline, setBackendOnline] = useState<boolean>(false);
  const [demoData, setDemoData] = useState<DemoPayload | null>(null);
  const [scenarios, setScenarios] = useState<ScenarioConfig[]>([]);
  const [selectedScenarioId, setSelectedScenarioId] = useState<string>("ev_battery_swarm");
  const [selectedStrategyId, setSelectedStrategyId] = useState<string>("engineering_teardown");
  const [populationSize, setPopulationSize] = useState<number>(10000);
  const [triggerHour, setTriggerHour] = useState<number>(6);
  const [swarmMultiplier, setSwarmMultiplier] = useState<number>(1.0);
  const [forYouWeight, setForYouWeight] = useState<number>(0.7);
  const [metric, setMetric] = useState<"panic" | "trust" | "geo_pollution_pct" | "viral_reach_pct">("panic");

  const [result, setResult] = useState<SimulationResult | null>(null);
  const [comparison, setComparison] = useState<CompareResult | null>(null);
  const [activeTick, setActiveTick] = useState<number>(23);
  const [playing, setPlaying] = useState<boolean>(false);

  const [byokOpen, setByokOpen] = useState<boolean>(false);
  const [byok, setByok] = useState<BYOKConfig>({
    enabled: false,
    base_url: "https://api.deepseek.com/v1",
    api_key: "",
    model: "deepseek-chat",
  });

  const [selectedCluster, setSelectedCluster] = useState<ClusterNodeTelemetry | null>(null);
  const [interrogateQ, setInterrogateQ] = useState<string>("");
  const [interrogateAns, setInterrogateAns] = useState<InterrogateResponse | null>(null);
  const [interrogating, setInterrogating] = useState<boolean>(false);

  const [loading, setLoading] = useState<boolean>(false);
  const [comparing, setComparing] = useState<boolean>(false);
  const abortRef = useRef<AbortController | null>(null);

  const currentScenario = useMemo(
    () => scenarios.find((s) => s.id === selectedScenarioId) || scenarios[0] || null,
    [scenarios, selectedScenarioId]
  );

  // Load saved BYOK config from browser localStorage
  useEffect(() => {
    try {
      const saved = localStorage.getItem("prismtwin_byok");
      if (saved) setByok(JSON.parse(saved));
    } catch {
      // ignore storage errors
    }
  }, []);

  const updateByok = useCallback((next: BYOKConfig) => {
    setByok(next);
    try {
      localStorage.setItem("prismtwin_byok", JSON.stringify(next));
    } catch {
      // ignore
    }
  }, []);

  // Parallel bootstrap: fetch CDN-cached /demoReplays.json AND probe live backend API
  useEffect(() => {
    let cancelled = false;
    fetch("/demoReplays.json")
      .then((r) => (r.ok ? r.json() : null))
      .then((payload: DemoPayload | null) => {
        if (cancelled || !payload) return;
        setDemoData(payload);
        setScenarios((prev) => (prev.length > 0 ? prev : payload.scenarios));
        const firstSc = payload.scenarios[0];
        if (firstSc) {
          const defStrat = firstSc.strategies[2]?.id || firstSc.strategies[0].id;
          setSelectedScenarioId(firstSc.id);
          setSelectedStrategyId(defStrat);
          setComparison(payload.comparisons[firstSc.id] || null);
          const defRun =
            payload.comparisons[firstSc.id]?.runs.find((r) => r.strategy_id === defStrat) ||
            payload.comparisons[firstSc.id]?.runs[0] ||
            null;
          if (defRun) {
            setResult(defRun);
            setActiveTick(defRun.ticks - 1);
          }
        }
      })
      .catch(() => {});

    fetch(`${API_BASE}/api/health`)
      .then((res) => {
        if (!res.ok) throw new Error("offline");
        return res.json();
      })
      .then(() => {
        if (cancelled) return;
        setBackendOnline(true);
        return fetch(`${API_BASE}/api/scenarios`);
      })
      .then((res) => (res && res.ok ? res.json() : null))
      .then((data: ScenarioConfig[] | null) => {
        if (!cancelled && data && data.length > 0) setScenarios(data);
      })
      .catch(() => {
        if (!cancelled) setBackendOnline(false);
      });

    return () => {
      cancelled = true;
    };
  }, []);

  // Smooth timeline playback
  useEffect(() => {
    if (!playing || !result) return;
    const maxTick = Math.max(result.ticks - 1, 1);
    const id = window.setInterval(() => {
      setActiveTick((prev) => {
        if (prev >= maxTick) {
          setPlaying(false);
          return maxTick;
        }
        return prev + 1;
      });
    }, 260);
    return () => window.clearInterval(id);
  }, [playing, result]);

  const activeClusters = useMemo(() => {
    if (!result) return [];
    if (result.cluster_frames && result.cluster_frames.length > 0) {
      const idx = Math.min(activeTick, result.cluster_frames.length - 1);
      return result.cluster_frames[idx];
    }
    return result.clusters;
  }, [result, activeTick]);

  const handleSelectCluster = useCallback((c: ClusterNodeTelemetry) => {
    setSelectedCluster(c);
    setInterrogateAns(null);
  }, []);

  const runSimulation = useCallback(
    async (
      scenarioId = selectedScenarioId,
      strategyId = selectedStrategyId,
      hour = triggerHour
    ) => {
      setSelectedCluster(null);
      setInterrogateAns(null);

      if (!backendOnline) {
        const demoRun =
          demoData?.comparisons[scenarioId]?.runs.find((r) => r.strategy_id === strategyId) ||
          demoData?.comparisons[scenarioId]?.runs[0];
        if (demoRun) {
          setResult(demoRun);
          setActiveTick(demoRun.ticks - 1);
        }
        return;
      }

      abortRef.current?.abort();
      const ctrl = new AbortController();
      abortRef.current = ctrl;

      setLoading(true);
      try {
        const res = await fetch(`${API_BASE}/api/simulations/run`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          signal: ctrl.signal,
          body: JSON.stringify({
            scenario_id: scenarioId,
            strategy_id: strategyId,
            trigger_tick: Math.round(hour / 2),
            population_size: populationSize,
            ensemble_size: 16,
            ticks: 24,
            red_swarm_multiplier: swarmMultiplier,
            for_you_weight: forYouWeight,
            seed: 42,
            byok: byok.enabled && byok.api_key ? byok : null,
          }),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data: SimulationResult = await res.json();
        setResult(data);
        setActiveTick(data.ticks - 1);
      } catch (err) {
        if ((err as Error).name !== "AbortError") {
          setBackendOnline(false);
        }
      } finally {
        setLoading(false);
      }
    },
    [
      backendOnline,
      byok,
      demoData,
      forYouWeight,
      populationSize,
      selectedScenarioId,
      selectedStrategyId,
      swarmMultiplier,
      triggerHour,
    ]
  );

  const runComparison = async () => {
    if (!currentScenario) return;
    if (!backendOnline) {
      setComparison(demoData?.comparisons[currentScenario.id] || null);
      return;
    }
    setComparing(true);
    try {
      const res = await fetch(`${API_BASE}/api/simulations/compare`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          scenario_id: currentScenario.id,
          strategy_ids: currentScenario.strategies.map((s) => s.id),
          trigger_tick: Math.round(triggerHour / 2),
          population_size: populationSize,
          ensemble_size: 12,
          ticks: 24,
          red_swarm_multiplier: swarmMultiplier,
          seed: 42,
        }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: CompareResult = await res.json();
      setComparison(data);
    } finally {
      setComparing(false);
    }
  };

  const handleInterrogate = async () => {
    if (!selectedCluster || !result) return;
    const question =
      interrogateQ.trim() ||
      (lang === "zh"
        ? "为什么你们这个群体在这个节点出现了当前的情绪变化？"
        : "Why did your audience cluster react this way to the Blue Team action?");
    setInterrogating(true);
    try {
      if (backendOnline) {
        const res = await fetch(`${API_BASE}/api/simulations/interrogate`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            run_id: result.run_id,
            scenario_id: result.scenario_id,
            strategy_id: result.strategy_id,
            archetype: selectedCluster.id,
            question,
            avg_sentiment: selectedCluster.avg_sentiment,
            panic_pct: selectedCluster.panic_pct,
            streisand_probability: result.summary.streisand_probability,
            byok: byok.enabled && byok.api_key ? byok : null,
          }),
        });
        if (res.ok) {
          setInterrogateAns(await res.json());
          return;
        }
      }
      setInterrogateAns({
        archetype: selectedCluster.id,
        persona_label: selectedCluster.label,
        llm_mode: "deterministic_fast",
        synthetic_watermark: true,
        answer: {
          en: `Representative of ${selectedCluster.label.en} (panic ${selectedCluster.panic_pct}%, sentiment ${selectedCluster.avg_sentiment}): Algorithmic exposure velocity and perceived comment consensus drove our stance shift.`,
          zh: `「${selectedCluster.label.zh}」代表反馈（恐慌率 ${selectedCluster.panic_pct}%，情绪均值 ${selectedCluster.avg_sentiment}）：推荐流高频推送与评论区共识决定了本群体的态度转向。`,
        },
      });
    } finally {
      setInterrogating(false);
    }
  };

  const handleScenarioChange = (id: string) => {
    const sc = scenarios.find((s) => s.id === id);
    if (!sc) return;
    setSelectedScenarioId(id);
    const defaultStrat = sc.strategies[2] || sc.strategies[0];
    setSelectedStrategyId(defaultStrat.id);
    setTriggerHour(defaultStrat.default_trigger_tick * 2);
    setComparison(demoData?.comparisons[id] || null);
    setPlaying(false);
    runSimulation(id, defaultStrat.id, defaultStrat.default_trigger_tick * 2);
  };

  const benchmark = demoData?.benchmark;

  return (
    <div className="min-h-screen bg-[#060913] text-slate-100">
      {byokOpen && (
        <BYOKDrawer
          open={byokOpen}
          onClose={() => setByokOpen(false)}
          config={byok}
          onChange={updateByok}
          lang={lang}
        />
      )}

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
                  v0.2 Open-Core
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${
                    backendOnline
                      ? "bg-emerald-500/15 text-emerald-300 ring-1 ring-emerald-500/30"
                      : "bg-amber-500/15 text-amber-300 ring-1 ring-amber-500/30"
                  }`}
                >
                  {backendOnline
                    ? lang === "zh"
                      ? "实时引擎已连接"
                      : "Live Engine Connected"
                    : lang === "zh"
                    ? "边缘秒开演示模式"
                    : "Instant Edge Demo"}
                </span>
              </div>
              <p className="text-xs text-slate-400">
                {lang === "zh"
                  ? "超大规模多智能体反事实叙事风洞 · 10万独立个体毫秒级 SIMD 推演"
                  : "Massive Multi-Agent Counterfactual Narrative Wind Tunnel · 100k SIMD Engine"}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              onClick={() => setByokOpen(true)}
              className={`flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium ${
                byok.enabled && byok.api_key
                  ? "border-emerald-500/50 bg-emerald-500/10 text-emerald-300"
                  : "border-slate-700 bg-slate-900 text-slate-300 hover:border-cyan-500/50"
              }`}
            >
              <KeyRound className="h-3.5 w-3.5" />
              {byok.enabled && byok.api_key ? "BYOK ON" : "BYOK LLM"}
            </button>
            <button
              onClick={() => setLang(lang === "zh" ? "en" : "zh")}
              className="flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:border-cyan-500/50"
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
                  ? "对撞中..."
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
          {/* Left Column: Blue Team Controls + DARPA Backtest Scorecard */}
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
                          <span className="text-xs font-semibold text-slate-100">{st.name[lang]}</span>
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

                <div className="mt-4 space-y-3 border-t border-slate-800 pt-4 text-xs">
                  <div>
                    <div className="mb-1 flex justify-between text-slate-300">
                      <span>{lang === "zh" ? "智能体规模 (Float32)" : "Agent Population"}</span>
                      <span className="font-mono text-emerald-300">{populationSize.toLocaleString()}</span>
                    </div>
                    <input
                      type="range"
                      min={5000}
                      max={100000}
                      step={5000}
                      value={populationSize}
                      onChange={(e) => setPopulationSize(Number(e.target.value))}
                      className="w-full accent-emerald-400"
                    />
                  </div>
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
                      <span>{lang === "zh" ? "红方 AI 水军强度" : "Red AI Swarm"}</span>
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
                      <span>{lang === "zh" ? "算法推荐流占比" : "For-You Weight"}</span>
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

            {benchmark && (
              <div className="rounded-xl border border-slate-800/90 bg-[#0c1222] p-4">
                <div className="mb-2 flex items-center justify-between">
                  <span className="flex items-center gap-1.5 text-xs font-semibold text-emerald-400">
                    <Database className="h-3.5 w-3.5" />
                    {lang === "zh" ? "DARPA 对齐回测基准" : "DARPA Backtest Score"}
                  </span>
                  <span className="font-mono text-[10px] text-slate-500">v{benchmark.version}</span>
                </div>
                <div className="grid grid-cols-3 gap-2 text-center">
                  <div className="rounded-lg bg-slate-900/80 p-2">
                    <div className="text-[10px] text-slate-400">EMD</div>
                    <div className="font-mono text-xs font-bold text-emerald-300">{benchmark.avg_emd}</div>
                  </div>
                  <div className="rounded-lg bg-slate-900/80 p-2">
                    <div className="text-[10px] text-slate-400">Pearson r</div>
                    <div className="font-mono text-xs font-bold text-cyan-300">{benchmark.avg_pearson_r}</div>
                  </div>
                  <div className="rounded-lg bg-slate-900/80 p-2">
                    <div className="text-[10px] text-slate-400">Brier</div>
                    <div className="font-mono text-xs font-bold text-amber-300">{benchmark.avg_brier}</div>
                  </div>
                </div>
              </div>
            )}
          </section>

          {/* Center Column */}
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
                    <div className="text-[10px] text-slate-500">P50: {result.summary.peak_panic_p50}%</div>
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
                      {result.population_size.toLocaleString()} · {result.summary.elapsed_ms}ms
                    </div>
                  </div>
                </div>

                <div>
                  <ContagionMap
                    clusters={activeClusters}
                    streisandProb={result.summary.streisand_probability}
                    activeHour={activeTick * 2}
                    selectedClusterId={selectedCluster?.id || null}
                    onSelectCluster={handleSelectCluster}
                    lang={lang}
                  />
                  <div className="mt-2 flex items-center gap-3 rounded-lg border border-slate-800/80 bg-[#0c1222] px-3 py-2 text-xs">
                    <button
                      onClick={() => {
                        if (activeTick >= result.ticks - 1) setActiveTick(0);
                        setPlaying(!playing);
                      }}
                      className="flex items-center gap-1 rounded bg-cyan-500/20 px-2.5 py-1 font-medium text-cyan-300 hover:bg-cyan-500/30"
                    >
                      {playing ? <Pause className="h-3.5 w-3.5" /> : <Play className="h-3.5 w-3.5" />}
                      {playing ? (lang === "zh" ? "暂停" : "Pause") : lang === "zh" ? "回放演化" : "Replay"}
                    </button>
                    <input
                      type="range"
                      min={0}
                      max={Math.max(result.ticks - 1, 1)}
                      value={activeTick}
                      onChange={(e) => {
                        setPlaying(false);
                        setActiveTick(Number(e.target.value));
                      }}
                      className="flex-1 accent-cyan-400"
                    />
                    <span className="w-14 text-right font-mono text-cyan-300">T+{activeTick * 2}h</span>
                  </div>
                </div>

                {selectedCluster && (
                  <div className="rounded-xl border border-cyan-500/40 bg-cyan-950/20 p-4">
                    <div className="mb-2 flex items-center justify-between text-xs">
                      <span className="flex items-center gap-1.5 font-semibold text-cyan-300">
                        <MessageSquare className="h-4 w-4" />
                        {lang === "zh"
                          ? `深度追问群体：${selectedCluster.label.zh}`
                          : `Interrogate Cluster: ${selectedCluster.label.en}`}
                      </span>
                      <span className="font-mono text-[11px] text-slate-400">
                        Panic {selectedCluster.panic_pct}% · Sent {selectedCluster.avg_sentiment}
                      </span>
                    </div>
                    <div className="flex gap-2">
                      <input
                        type="text"
                        value={interrogateQ}
                        onChange={(e) => setInterrogateQ(e.target.value)}
                        placeholder={
                          lang === "zh"
                            ? "例如：官方发声明后为什么你们还是决定观望/退单？"
                            : "e.g., Why did your group keep amplifying after the official statement?"
                        }
                        className="flex-1 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 focus:border-cyan-400 focus:outline-none"
                      />
                      <button
                        onClick={handleInterrogate}
                        disabled={interrogating}
                        className="flex items-center gap-1 rounded-lg bg-cyan-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-50"
                      >
                        <Send className="h-3.5 w-3.5" />
                        {interrogating ? "..." : lang === "zh" ? "追问" : "Ask"}
                      </button>
                    </div>
                    {interrogateAns && (
                      <div className="mt-3 rounded-lg border border-slate-800 bg-slate-950/80 p-3 text-xs leading-relaxed text-slate-200">
                        {interrogateAns.answer[lang]}
                        <div className="mt-1.5 text-[10px] text-slate-500">
                          {interrogateAns.llm_mode} · GB-45438-2025/C2PA-SIM
                        </div>
                      </div>
                    )}
                  </div>
                )}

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

          {/* Right Column */}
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
                        <button
                          key={r.run_id}
                          onClick={() => {
                            setSelectedStrategyId(r.strategy_id);
                            setResult(r);
                            setActiveTick(r.ticks - 1);
                          }}
                          className={`flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-left text-xs ${
                            isBest
                              ? "bg-emerald-500/15 ring-1 ring-emerald-500/40"
                              : "bg-slate-900/70 hover:bg-slate-800/80"
                          }`}
                        >
                          <span className="truncate pr-2 font-medium text-slate-200">
                            {st?.name[lang] || r.strategy_id}
                          </span>
                          <span className="font-mono text-[11px] text-slate-300">
                            {r.summary.escalation_risk_score}
                          </span>
                        </button>
                      );
                    })}
                </div>
              </div>
            )}

            {result?.geo_sources && result.geo_sources.length > 0 && (
              <div className="rounded-xl border border-slate-800/90 bg-[#0c1222] p-4">
                <h3 className="mb-2.5 flex items-center gap-1.5 text-xs font-semibold text-amber-300">
                  <Search className="h-3.5 w-3.5" />
                  {lang === "zh" ? "AI 搜索 Top-K 引用信源" : "AI-Search Top-K RAG Sources"}
                </h3>
                <div className="space-y-2">
                  {result.geo_sources.map((src) => (
                    <div
                      key={src.doc_id}
                      className="rounded-lg border border-slate-800/80 bg-slate-950/60 p-2 text-[11px]"
                    >
                      <div className="flex items-center justify-between">
                        <span className="truncate font-mono text-[10px] text-slate-400">
                          {src.domain_name}
                        </span>
                        <span
                          className={`rounded px-1 py-0.5 font-mono text-[9px] ${
                            src.stance < 0
                              ? "bg-rose-500/15 text-rose-300"
                              : "bg-emerald-500/15 text-emerald-300"
                          }`}
                        >
                          {src.stance < 0 ? "RISK" : "SAFE"} {src.authority}
                        </span>
                      </div>
                      <p className="mt-1 text-slate-300">{src.title[lang]}</p>
                    </div>
                  ))}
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
                  <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[9px] text-slate-400">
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
