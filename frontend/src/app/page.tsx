"use client";

import dynamic from "next/dynamic";
import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Activity,
  ArrowRight,
  Bot,
  Globe,
  KeyRound,
  MessageSquare,
  Pause,
  PenLine,
  Play,
  Radar,
  Scale,
  Search,
  Send,
  ShieldCheck,
  Sparkles,
  X,
} from "lucide-react";
import { FanChart } from "@/components/FanChart";
import { SwarmCanvas } from "@/components/SwarmCanvas";
import {
  BenchmarkSuiteReport,
  BYOKConfig,
  CausalStep,
  ClusterNodeTelemetry,
  CompareResult,
  CustomTestResult,
  DraftAnatomy,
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

const DRAFT_STARTERS = [
  {
    labelZh: "硬核数据+第三方直播",
    labelEn: "Raw Logs + Live Lab",
    textZh:
      "我们已在4小时内完整公开涉事车辆原始BMS电池日志，并邀请第三方检测实验室今晚8点直播拆解核验，同时上线官网Schema安全白皮书，对受影响用户无条件赔付。",
    textEn:
      "Within 4h we released raw unedited BMS telemetry logs and invited an independent third-party lab for a live teardown, alongside a schema-marked safety whitepaper and full refund guarantee.",
  },
  {
    labelZh: "强硬发律师函删帖",
    labelEn: "Legal Takedown Threat",
    textZh:
      "网传视频纯属恶意抹黑与不实言论，我司法务部已向全部造谣者发律师函起诉，并要求平台立即删帖封号、追究法律责任。",
    textEn:
      "These viral clips are malicious defamation. Our legal team has issued cease-and-desist takedown notices and will sue anyone reposting false rumors.",
  },
  {
    labelZh: "纯套话模板通稿",
    labelEn: "Generic PR Statement",
    textZh:
      "公司高度重视用户反馈，始终秉承质量第一的理念，目前一切生产经营正常，请大家不信谣不传谣。",
    textEn:
      "We take customer feedback seriously and remain committed to quality. Operations remain normal and we ask the public not to spread unverified rumors.",
  },
];

export default function HomePage() {
  const [lang, setLang] = useState<Lang>("zh");
  const [backendOnline, setBackendOnline] = useState<boolean>(false);
  const [demoData, setDemoData] = useState<DemoPayload | null>(null);
  const [scenarios, setScenarios] = useState<ScenarioConfig[]>([]);
  const [selectedScenarioId, setSelectedScenarioId] = useState<string>("ev_battery_swarm");
  const [selectedStrategyId, setSelectedStrategyId] = useState<string>("engineering_teardown");
  const [inputMode, setInputMode] = useState<"custom" | "preset">("custom");

  // User free-form crisis & response composer
  const [customCrisis, setCustomCrisis] = useState<string>("");
  const [customDraft, setCustomDraft] = useState<string>(DRAFT_STARTERS[0].textZh);
  const [draftAnatomy, setDraftAnatomy] = useState<DraftAnatomy | null>(null);
  const [causalChain, setCausalChain] = useState<CausalStep[]>([]);
  const [baselineRun, setBaselineRun] = useState<SimulationResult | null>(null);

  const [populationSize, setPopulationSize] = useState<number>(10000);
  const [triggerHour, setTriggerHour] = useState<number>(6);
  const [swarmMultiplier, setSwarmMultiplier] = useState<number>(1.0);
  const [forYouWeight, setForYouWeight] = useState<number>(0.7);
  const [metric, setMetric] = useState<"panic" | "trust" | "geo_pollution_pct" | "viral_reach_pct">("panic");
  const [rightTab, setRightTab] = useState<"causal" | "compare" | "geo" | "feed">("causal");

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

  useEffect(() => {
    try {
      const saved = localStorage.getItem("prismtwin_byok");
      if (saved) setByok(JSON.parse(saved));
    } catch {
      // ignore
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

  // Build transparent causal steps for preset strategies too
  const buildPresetCausal = useCallback(
    (run: SimulationResult, base: SimulationResult | null, sc: ScenarioConfig | null): CausalStep[] => {
      if (!base || !sc) return [];
      const strat = sc.strategies.find((s) => s.id === run.strategy_id);
      const pDelta = +(run.summary.peak_panic_p90 - base.summary.peak_panic_p90).toFixed(1);
      const tDelta = +(run.summary.final_trust_p50 - base.summary.final_trust_p50).toFixed(1);
      const gDelta = +(run.summary.final_geo_pollution_p50 - base.summary.final_geo_pollution_p50).toFixed(1);
      const baseMap = Object.fromEntries(base.clusters.map((c) => [c.id, c]));
      const mover = [...run.clusters].sort(
        (a, b) =>
          Math.abs(b.panic_pct - (baseMap[b.id]?.panic_pct ?? 0)) -
          Math.abs(a.panic_pct - (baseMap[a.id]?.panic_pct ?? 0))
      )[0];
      const mDelta = mover ? +(mover.panic_pct - (baseMap[mover.id]?.panic_pct ?? 0)).toFixed(1) : 0;
      const h = run.trigger_tick * 2;
      return [
        {
          stage: "1",
          hour: h,
          title: {
            en: `Blue Team Injects: ${strat?.name.en || run.strategy_id}`,
            zh: `① 蓝方在 T+${h}h 注入预案：${strat?.name.zh || run.strategy_id}`,
          },
          detail: {
            en: `Credibility ${Math.round((strat?.credibility_boost ?? 0) * 100)} · GEO Authority ${Math.round((strat?.geo_authority_boost ?? 0) * 100)} · Streisand Risk ${Math.round((strat?.streisand_risk ?? 0) * 100)}%.`,
            zh: `可信度增益 ${Math.round((strat?.credibility_boost ?? 0) * 100)} · AI信源权威 ${Math.round((strat?.geo_authority_boost ?? 0) * 100)} · 史翠珊反弹风险 ${Math.round((strat?.streisand_risk ?? 0) * 100)}%。`,
          },
          impact: (strat?.streisand_risk ?? 0) >= 0.5 ? "negative" : (strat?.credibility_boost ?? 0) >= 0.5 ? "positive" : "neutral",
        },
        {
          stage: "2",
          hour: Math.min(46, h + 4),
          title: {
            en: `Tipping-Point Cluster: ${mover?.label.en || ""}`,
            zh: `② 先导转向群体：${mover?.label.zh || ""}`,
          },
          detail: {
            en: `Panic shifted ${mDelta >= 0 ? "+" : ""}${mDelta}% vs. staying silent, reshaping downstream For-You feed velocity.`,
            zh: `该群体恐慌率相对「沉默观望」变化 ${mDelta >= 0 ? "+" : ""}${mDelta}%，直接改变了推荐流赛马速率。`,
          },
          impact: mDelta > 3 ? "negative" : mDelta < -3 ? "positive" : "neutral",
        },
        {
          stage: "3",
          hour: Math.min(46, h + 10),
          title: { en: "AI-Search (GEO) Retrieval Shift", zh: "③ AI 搜索 (GEO) 引用池净变化" },
          detail: {
            en: `GEO pollution changed ${gDelta >= 0 ? "+" : ""}${gDelta}% vs. baseline (final ${run.summary.final_geo_pollution_p50}%).`,
            zh: `大模型搜索污染率较不作为基准变化 ${gDelta >= 0 ? "+" : ""}${gDelta}%（终态 ${run.summary.final_geo_pollution_p50}%）。`,
          },
          impact: gDelta > 3 ? "negative" : gDelta < -5 ? "positive" : "neutral",
        },
        {
          stage: "4",
          hour: 48,
          title: { en: "48h Net Causal Delta vs. Do Nothing", zh: "④ 48h 净因果收益（对比沉默基准线）" },
          detail: {
            en: `P90 Panic ${pDelta >= 0 ? "+" : ""}${pDelta}% · Trust ${tDelta >= 0 ? "+" : ""}${tDelta} pts · Streisand ${run.summary.streisand_probability}%.`,
            zh: `P90 恐慌 ${pDelta >= 0 ? "+" : ""}${pDelta}% · 终态信任 ${tDelta >= 0 ? "+" : ""}${tDelta} 分 · 反弹概率 ${run.summary.streisand_probability}%。`,
          },
          impact: pDelta > 3 ? "negative" : pDelta < -5 ? "positive" : "neutral",
        },
      ];
    },
    []
  );

  // Parallel bootstrap: Edge CDN /demoReplays.json + live backend probe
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
          const cmp = payload.comparisons[firstSc.id] || null;
          setComparison(cmp);
          const base = cmp?.runs.find((r) => r.strategy_id === "do_nothing") || null;
          const defRun =
            cmp?.runs.find((r) => r.strategy_id === defStrat) || cmp?.runs[0] || null;
          setBaselineRun(base);
          if (defRun) {
            setResult(defRun);
            setActiveTick(defRun.ticks - 1);
            setCausalChain(buildPresetCausal(defRun, base, firstSc));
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
  }, [buildPresetCausal]);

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
    }, 240);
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

  const runCustomDraftTest = async () => {
    if (!customDraft.trim() || !currentScenario) return;
    setSelectedCluster(null);
    setInterrogateAns(null);
    setRightTab("causal");
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/simulations/custom_test`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          scenario_id: currentScenario.id,
          custom_crisis_text: customCrisis.trim() || null,
          custom_response_text: customDraft.trim(),
          trigger_tick: Math.round(triggerHour / 2),
          population_size: populationSize,
          ensemble_size: 12,
          ticks: 24,
          red_swarm_multiplier: swarmMultiplier,
          for_you_weight: forYouWeight,
          seed: 42,
        }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data: CustomTestResult = await res.json();
      setDraftAnatomy(data.anatomy);
      setResult(data.custom_run);
      setBaselineRun(data.baseline_run);
      setCausalChain(data.causal_chain);
      setActiveTick(data.custom_run.ticks - 1);
    } finally {
      setLoading(false);
    }
  };

  const runSimulation = useCallback(
    async (
      scenarioId = selectedScenarioId,
      strategyId = selectedStrategyId,
      hour = triggerHour
    ) => {
      setSelectedCluster(null);
      setInterrogateAns(null);
      setDraftAnatomy(null);

      const cmpBase =
        demoData?.comparisons[scenarioId]?.runs.find((r) => r.strategy_id === "do_nothing") ||
        baselineRun;

      if (!backendOnline) {
        const demoRun =
          demoData?.comparisons[scenarioId]?.runs.find((r) => r.strategy_id === strategyId) ||
          demoData?.comparisons[scenarioId]?.runs[0];
        if (demoRun) {
          setResult(demoRun);
          setBaselineRun(cmpBase);
          setActiveTick(demoRun.ticks - 1);
          const sc = scenarios.find((s) => s.id === scenarioId) || currentScenario;
          setCausalChain(buildPresetCausal(demoRun, cmpBase, sc));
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
        const sc = scenarios.find((s) => s.id === scenarioId) || currentScenario;
        setCausalChain(buildPresetCausal(data, cmpBase, sc));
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
      baselineRun,
      buildPresetCausal,
      byok,
      currentScenario,
      demoData,
      forYouWeight,
      populationSize,
      scenarios,
      selectedScenarioId,
      selectedStrategyId,
      swarmMultiplier,
      triggerHour,
    ]
  );

  const runComparison = async () => {
    if (!currentScenario) return;
    setRightTab("compare");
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
      const base = data.runs.find((r) => r.strategy_id === "do_nothing") || null;
      if (base) setBaselineRun(base);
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
    const cmp = demoData?.comparisons[id] || null;
    setComparison(cmp);
    setBaselineRun(cmp?.runs.find((r) => r.strategy_id === "do_nothing") || null);
    setPlaying(false);
    runSimulation(id, defaultStrat.id, defaultStrat.default_trigger_tick * 2);
  };

  const panicDelta =
    result && baselineRun ? +(result.summary.peak_panic_p90 - baselineRun.summary.peak_panic_p90).toFixed(1) : null;
  const trustDelta =
    result && baselineRun ? +(result.summary.final_trust_p50 - baselineRun.summary.final_trust_p50).toFixed(1) : null;
  const geoDelta =
    result && baselineRun
      ? +(result.summary.final_geo_pollution_p50 - baselineRun.summary.final_geo_pollution_p50).toFixed(1)
      : null;

  return (
    <div className="min-h-screen text-slate-100">
      {byokOpen && (
        <BYOKDrawer
          open={byokOpen}
          onClose={() => setByokOpen(false)}
          config={byok}
          onChange={updateByok}
          lang={lang}
        />
      )}

      {/* Slim 56px Translucent Command Bar */}
      <header className="sticky top-0 z-30 border-b border-white/[0.07] bg-[#03050a]/80 backdrop-blur-2xl">
        <div className="mx-auto flex max-w-[1520px] flex-wrap items-center justify-between gap-3 px-4 py-2.5">
          <div className="flex items-center gap-3">
            <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-cyan-400/30 bg-cyan-400/10">
              <Radar className="h-4 w-4 text-cyan-300" />
            </div>
            <div className="flex items-center gap-2.5">
              <span className="text-sm font-semibold tracking-tight text-white">PrismTwin</span>
              <span className="flex items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.03] px-2 py-0.5 text-[11px] text-slate-300">
                <span
                  className={`h-1.5 w-1.5 rounded-full ${
                    backendOnline ? "bg-emerald-400 shadow-[0_0_8px_#34d399]" : "bg-amber-400"
                  }`}
                />
                {backendOnline ? (lang === "zh" ? "实时引擎" : "Live SIMD") : lang === "zh" ? "边缘演示" : "Edge Demo"}
              </span>
            </div>
          </div>

          {/* Compact Segmented Scenario Switcher */}
          <div className="flex items-center gap-1 rounded-full border border-white/[0.08] bg-white/[0.025] p-1">
            {scenarios.map((sc) => {
              const active = sc.id === selectedScenarioId;
              const shortLabel =
                sc.id === "ev_battery_swarm"
                  ? lang === "zh"
                    ? "电车谣言 · 水军围剿"
                    : "EV Swarm Siege"
                  : sc.id === "short_seller_flash"
                  ? lang === "zh"
                    ? "做空小作文狙击"
                    : "Short-Seller Flash"
                  : lang === "zh"
                  ? "AI搜索 GEO 投毒"
                  : "GEO Poisoning";
              return (
                <button
                  key={sc.id}
                  onClick={() => handleScenarioChange(sc.id)}
                  className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                    active ? "bg-white text-slate-950 shadow-sm" : "text-slate-400 hover:text-white"
                  }`}
                >
                  {shortLabel}
                </button>
              );
            })}
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => setByokOpen(true)}
              className={`flex items-center gap-1.5 rounded-full border px-3 py-1.5 text-xs font-medium transition ${
                byok.enabled && byok.api_key
                  ? "border-emerald-400/50 bg-emerald-400/10 text-emerald-300"
                  : "border-white/10 bg-white/[0.03] text-slate-300 hover:border-white/25 hover:text-white"
              }`}
            >
              <KeyRound className="h-3.5 w-3.5" />
              BYOK
            </button>
            <button
              onClick={() => setLang(lang === "zh" ? "en" : "zh")}
              className="flex items-center gap-1.5 rounded-full border border-white/10 bg-white/[0.03] px-3 py-1.5 text-xs font-medium text-slate-300 transition hover:border-white/25 hover:text-white"
            >
              <Globe className="h-3.5 w-3.5 text-cyan-400" />
              {lang === "zh" ? "EN" : "中文"}
            </button>
            <button
              onClick={runComparison}
              disabled={comparing || !currentScenario}
              className="flex items-center gap-1.5 rounded-full border border-white/15 bg-white/[0.05] px-3.5 py-1.5 text-xs font-medium text-white transition hover:border-cyan-400/50 hover:bg-cyan-400/10 disabled:opacity-40"
            >
              <Scale className="h-3.5 w-3.5 text-cyan-300" />
              {comparing ? "..." : lang === "zh" ? "4策略对撞" : "Compare 4"}
            </button>
          </div>
        </div>
      </header>

      {/* Main Spatial Observatory Grid */}
      <main className="mx-auto grid max-w-[1520px] grid-cols-1 gap-4 px-4 py-4 lg:grid-cols-12">
        {/* Left Glass Rail: Free-Form Composer OR Preset Playbooks */}
        <aside className="flex flex-col gap-3 lg:col-span-3">
          {currentScenario && (
            <div className="glass-panel rounded-2xl p-4">
              {/* Mode Toggle: Custom Free-Form vs Presets */}
              <div className="mb-3 grid grid-cols-2 gap-1 rounded-xl border border-white/[0.08] bg-white/[0.025] p-1 text-xs">
                <button
                  onClick={() => setInputMode("custom")}
                  className={`flex items-center justify-center gap-1.5 rounded-lg py-1.5 font-medium transition ${
                    inputMode === "custom" ? "bg-cyan-400 text-slate-950" : "text-slate-400 hover:text-white"
                  }`}
                >
                  <PenLine className="h-3.5 w-3.5" />
                  {lang === "zh" ? "自由写文案" : "Custom Draft"}
                </button>
                <button
                  onClick={() => setInputMode("preset")}
                  className={`flex items-center justify-center gap-1.5 rounded-lg py-1.5 font-medium transition ${
                    inputMode === "preset" ? "bg-white/15 text-white" : "text-slate-400 hover:text-white"
                  }`}
                >
                  <ShieldCheck className="h-3.5 w-3.5" />
                  {lang === "zh" ? "预置预案" : "Presets"}
                </button>
              </div>

              {inputMode === "custom" ? (
                <div className="space-y-3">
                  <div>
                    <label className="mb-1 block text-[11px] font-medium text-slate-400">
                      {lang === "zh" ? "① 突发危机/谣言（可留空沿用当前剧本）" : "① Crisis / Rumor (optional override)"}
                    </label>
                    <input
                      type="text"
                      value={customCrisis}
                      onChange={(e) => setCustomCrisis(e.target.value)}
                      placeholder={
                        lang === "zh"
                          ? "如：TikTok 突然疯传我们出海耳机电池起火..."
                          : "e.g., Viral TikTok claims our headphones overheated..."
                      }
                      className="w-full rounded-xl border border-white/10 bg-black/50 px-3 py-2 text-xs text-white placeholder:text-slate-500 focus:border-cyan-400/60 focus:outline-none"
                    />
                  </div>

                  <div>
                    <div className="mb-1 flex items-center justify-between">
                      <label className="text-[11px] font-medium text-slate-300">
                        {lang === "zh" ? "② 写下你准备发布的公关/澄清/动作" : "② Draft Your Response / Action"}
                      </label>
                    </div>
                    <textarea
                      rows={4}
                      value={customDraft}
                      onChange={(e) => setCustomDraft(e.target.value)}
                      className="w-full resize-none rounded-xl border border-white/12 bg-black/55 p-2.5 text-xs leading-relaxed text-slate-100 focus:border-cyan-400/60 focus:outline-none"
                    />
                    <div className="mt-1.5 flex flex-wrap gap-1">
                      {DRAFT_STARTERS.map((s) => (
                        <button
                          key={s.labelEn}
                          onClick={() => setCustomDraft(lang === "zh" ? s.textZh : s.textEn)}
                          className="rounded-full border border-white/10 bg-white/[0.03] px-2 py-0.5 text-[10px] text-slate-300 hover:border-cyan-400/50 hover:text-white"
                        >
                          {lang === "zh" ? s.labelZh : s.labelEn}
                        </button>
                      ))}
                    </div>
                  </div>

                  <button
                    onClick={runCustomDraftTest}
                    disabled={loading || !customDraft.trim()}
                    className="flex w-full items-center justify-center gap-1.5 rounded-xl bg-cyan-400 py-2.5 text-xs font-semibold text-slate-950 shadow-[0_0_24px_rgba(34,211,238,0.3)] transition hover:bg-cyan-300 disabled:opacity-40"
                  >
                    <Play className="h-3.5 w-3.5 fill-current" />
                    {loading
                      ? lang === "zh"
                        ? "正在双平行世界对比压测..."
                        : "Running Counterfactual Delta..."
                      : lang === "zh"
                      ? "压测我的文案（对比沉默基准）"
                      : "Stress-Test Draft vs. Baseline"}
                  </button>

                  {/* Transparent 4-Lever Input Anatomy */}
                  {draftAnatomy && (
                    <div className="rounded-xl border border-white/[0.08] bg-white/[0.025] p-3 text-[11px]">
                      <div className="mb-2 font-medium text-cyan-300">
                        {lang === "zh" ? "引擎已将你的文案拆解为 4 项力学参数：" : "How the engine parsed your words:"}
                      </div>
                      <div className="space-y-1.5">
                        {[
                          { label: lang === "zh" ? "硬证据可信度" : "Evidence", val: draftAnatomy.evidence_score, col: "#22d3ee" },
                          { label: lang === "zh" ? "共情安抚力" : "Empathy", val: draftAnatomy.empathy_score, col: "#10b981" },
                          { label: lang === "zh" ? "史翠珊反弹风险" : "Streisand Risk", val: draftAnatomy.streisand_risk_score, col: "#ff3b5c" },
                          { label: lang === "zh" ? "AI搜索信源权重" : "GEO Authority", val: draftAnatomy.geo_authority_score, col: "#f59e0b" },
                        ].map((bar) => (
                          <div key={bar.label}>
                            <div className="mb-0.5 flex justify-between text-[10px]">
                              <span className="text-slate-400">{bar.label}</span>
                              <span className="font-mono tabular-nums text-slate-200">{bar.val}/100</span>
                            </div>
                            <div className="h-1 w-full overflow-hidden rounded-full bg-white/[0.08]">
                              <div className="h-full rounded-full" style={{ width: `${bar.val}%`, backgroundColor: bar.col }} />
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <div className="space-y-1.5">
                  {currentScenario.strategies.map((st) => {
                    const active = st.id === selectedStrategyId;
                    return (
                      <button
                        key={st.id}
                        onClick={() => {
                          setSelectedStrategyId(st.id);
                          runSimulation(currentScenario.id, st.id, triggerHour);
                        }}
                        className={`w-full rounded-xl border px-3 py-2.5 text-left transition ${
                          active
                            ? "border-cyan-400/60 bg-cyan-400/[0.08]"
                            : "border-transparent bg-white/[0.025] hover:border-white/10"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className={`text-xs font-medium ${active ? "text-white" : "text-slate-200"}`}>
                            {st.name[lang]}
                          </span>
                          {st.streisand_risk >= 0.5 && (
                            <span className="shrink-0 rounded-full bg-[#ff3b5c]/15 px-2 py-0.5 text-[10px] font-medium text-rose-300">
                              {lang === "zh" ? "反弹高危" : "Rebound"}
                            </span>
                          )}
                        </div>
                        <p className="mt-1 line-clamp-2 text-[11px] leading-relaxed text-slate-400">
                          {st.description[lang]}
                        </p>
                      </button>
                    );
                  })}
                </div>
              )}

              {/* Precision Hairline Sliders */}
              <div className="mt-4 space-y-3 border-t border-white/[0.07] pt-3.5 text-xs">
                <div>
                  <div className="mb-1 flex justify-between">
                    <span className="text-slate-400">{lang === "zh" ? "智能体规模" : "Agents (float32)"}</span>
                    <span className="font-mono tabular-nums text-white">{populationSize.toLocaleString()}</span>
                  </div>
                  <input
                    type="range"
                    min={5000}
                    max={100000}
                    step={5000}
                    value={populationSize}
                    onChange={(e) => setPopulationSize(Number(e.target.value))}
                    className="prism-slider"
                  />
                </div>
                <div>
                  <div className="mb-1 flex justify-between">
                    <span className="text-slate-400">{lang === "zh" ? "蓝方介入时刻" : "Intervention Hour"}</span>
                    <span className="font-mono tabular-nums text-cyan-300">T+{triggerHour}h</span>
                  </div>
                  <input
                    type="range"
                    min={2}
                    max={24}
                    step={2}
                    value={triggerHour}
                    onChange={(e) => setTriggerHour(Number(e.target.value))}
                    className="prism-slider"
                  />
                </div>
                <div>
                  <div className="mb-1 flex justify-between">
                    <span className="text-slate-400">{lang === "zh" ? "红方 AI 水军强度" : "Red Swarm Power"}</span>
                    <span className="font-mono tabular-nums text-rose-300">{swarmMultiplier.toFixed(1)}×</span>
                  </div>
                  <input
                    type="range"
                    min={0.2}
                    max={1.8}
                    step={0.2}
                    value={swarmMultiplier}
                    onChange={(e) => setSwarmMultiplier(Number(e.target.value))}
                    className="prism-slider prism-slider-crimson"
                  />
                </div>
                <div>
                  <div className="mb-1 flex justify-between">
                    <span className="text-slate-400">{lang === "zh" ? "算法推荐流占比" : "For-You Feed Ratio"}</span>
                    <span className="font-mono tabular-nums text-slate-200">{Math.round(forYouWeight * 100)}%</span>
                  </div>
                  <input
                    type="range"
                    min={0.2}
                    max={0.95}
                    step={0.05}
                    value={forYouWeight}
                    onChange={(e) => setForYouWeight(Number(e.target.value))}
                    className="prism-slider"
                  />
                </div>
              </div>
            </div>
          )}
        </aside>

        {/* Center Living Spatial Stage */}
        <section className="flex flex-col gap-3.5 lg:col-span-6">
          {result && (
            <>
              {/* Telemetry Strip with Counterfactual Delta vs Do Nothing */}
              <div className="glass-panel grid grid-cols-2 divide-x divide-white/[0.07] rounded-2xl sm:grid-cols-4">
                <div className="px-4 py-3">
                  <div className="text-[11px] text-slate-400">{lang === "zh" ? "P90 峰值恐慌" : "P90 Peak Panic"}</div>
                  <div className="mt-0.5 flex items-baseline gap-2">
                    <span
                      className={`font-mono text-2xl font-semibold tabular-nums ${
                        result.summary.peak_panic_p90 >= 45 ? "text-[#ff3b5c]" : "text-white"
                      }`}
                    >
                      {result.summary.peak_panic_p90}%
                    </span>
                  </div>
                  {panicDelta !== null && (
                    <div
                      className={`font-mono text-[10px] tabular-nums ${
                        panicDelta < 0 ? "text-emerald-400" : panicDelta > 0 ? "text-[#ff3b5c]" : "text-slate-500"
                      }`}
                    >
                      {panicDelta >= 0 ? "+" : ""}
                      {panicDelta}% vs {lang === "zh" ? "沉默" : "silent"}
                    </div>
                  )}
                </div>

                <div className="px-4 py-3">
                  <div className="text-[11px] text-slate-400">{lang === "zh" ? "48h 终态信任" : "48h Final Trust"}</div>
                  <div className="mt-0.5 font-mono text-2xl font-semibold tabular-nums text-white">
                    {result.summary.final_trust_p50}
                  </div>
                  {trustDelta !== null && (
                    <div
                      className={`font-mono text-[10px] tabular-nums ${
                        trustDelta > 0 ? "text-emerald-400" : trustDelta < 0 ? "text-[#ff3b5c]" : "text-slate-500"
                      }`}
                    >
                      {trustDelta >= 0 ? "+" : ""}
                      {trustDelta} vs {lang === "zh" ? "沉默" : "silent"}
                    </div>
                  )}
                </div>

                <div className="px-4 py-3">
                  <div className="text-[11px] text-slate-400">{lang === "zh" ? "AI 搜索污染度" : "GEO Pollution"}</div>
                  <div
                    className={`mt-0.5 font-mono text-2xl font-semibold tabular-nums ${
                      result.summary.final_geo_pollution_p50 >= 40 ? "text-amber-300" : "text-white"
                    }`}
                  >
                    {result.summary.final_geo_pollution_p50}%
                  </div>
                  {geoDelta !== null && (
                    <div
                      className={`font-mono text-[10px] tabular-nums ${
                        geoDelta < 0 ? "text-emerald-400" : geoDelta > 0 ? "text-[#ff3b5c]" : "text-slate-500"
                      }`}
                    >
                      {geoDelta >= 0 ? "+" : ""}
                      {geoDelta}% vs {lang === "zh" ? "沉默" : "silent"}
                    </div>
                  )}
                </div>

                <div className="px-4 py-3">
                  <div className="text-[11px] text-slate-400">{lang === "zh" ? "综合尾部风险" : "Tail Risk Score"}</div>
                  <div className="mt-0.5 font-mono text-2xl font-semibold tabular-nums text-cyan-300">
                    {result.summary.escalation_risk_score}
                  </div>
                  <div className="font-mono text-[10px] tabular-nums text-slate-500">
                    {result.ensemble_size}w · {result.summary.elapsed_ms}ms
                  </div>
                </div>
              </div>

              {/* 60fps Living Swarm Particle Field + Floating Playback Scrubber */}
              <div className="relative">
                <SwarmCanvas
                  clusters={activeClusters}
                  streisandProb={result.summary.streisand_probability}
                  activeTick={activeTick}
                  triggerTick={result.trigger_tick}
                  populationSize={result.population_size}
                  selectedClusterId={selectedCluster?.id || null}
                  onSelectCluster={handleSelectCluster}
                  lang={lang}
                />
                <div className="absolute bottom-3 left-1/2 flex w-[92%] max-w-lg -translate-x-1/2 items-center gap-3 rounded-full border border-white/15 bg-[#050812]/85 px-3.5 py-1.5 backdrop-blur-xl">
                  <button
                    onClick={() => {
                      if (activeTick >= result.ticks - 1) setActiveTick(0);
                      setPlaying(!playing);
                    }}
                    className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-cyan-400 text-slate-950 transition hover:bg-cyan-300"
                  >
                    {playing ? <Pause className="h-3 w-3 fill-current" /> : <Play className="h-3 w-3 fill-current" />}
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
                    className="prism-slider flex-1"
                  />
                  <span className="w-12 text-right font-mono text-[11px] font-semibold tabular-nums text-cyan-300">
                    T+{activeTick * 2}h
                  </span>
                </div>
              </div>

              {selectedCluster && (
                <div className="glass-panel rounded-2xl border-cyan-400/40 p-4">
                  <div className="mb-2.5 flex items-center justify-between text-xs">
                    <div className="flex items-center gap-2">
                      <MessageSquare className="h-4 w-4 text-cyan-400" />
                      <span className="font-semibold text-white">{selectedCluster.label[lang]}</span>
                      <span className="font-mono text-[11px] tabular-nums text-slate-400">
                        Panic {selectedCluster.panic_pct}% · Sent {selectedCluster.avg_sentiment}
                      </span>
                    </div>
                    <button
                      onClick={() => setSelectedCluster(null)}
                      className="rounded-full p-1 text-slate-400 hover:bg-white/10 hover:text-white"
                    >
                      <X className="h-3.5 w-3.5" />
                    </button>
                  </div>
                  <div className="flex gap-2">
                    <input
                      type="text"
                      value={interrogateQ}
                      onChange={(e) => setInterrogateQ(e.target.value)}
                      placeholder={
                        lang === "zh"
                          ? "追问该群体：为什么看到官方回应后仍然恐慌/转向？"
                          : "Ask this cluster: Why did you shift stance after the Blue Team action?"
                      }
                      className="flex-1 rounded-xl border border-white/10 bg-black/50 px-3 py-2 text-xs text-white placeholder:text-slate-500 focus:border-cyan-400/60 focus:outline-none"
                    />
                    <button
                      onClick={handleInterrogate}
                      disabled={interrogating}
                      className="flex items-center gap-1.5 rounded-xl bg-cyan-400 px-3.5 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-300 disabled:opacity-40"
                    >
                      <Send className="h-3.5 w-3.5" />
                      {interrogating ? "..." : lang === "zh" ? "追问" : "Ask"}
                    </button>
                  </div>
                  {interrogateAns && (
                    <div className="mt-3 rounded-xl border border-white/[0.07] bg-white/[0.03] p-3 text-xs leading-relaxed text-slate-200">
                      {interrogateAns.answer[lang]}
                    </div>
                  )}
                </div>
              )}

              {/* FanChart with Dashed Do-Nothing Baseline Ghost Line */}
              <div className="glass-panel rounded-2xl p-4">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-1 rounded-full border border-white/[0.08] bg-white/[0.02] p-0.5">
                    {(
                      [
                        ["panic", "Panic", "恐慌指数"],
                        ["trust", "Trust", "品牌信任"],
                        ["geo_pollution_pct", "GEO", "AI搜索污染"],
                        ["viral_reach_pct", "Reach", "推荐流触达"],
                      ] as const
                    ).map(([k, enL, zhL]) => (
                      <button
                        key={k}
                        onClick={() => setMetric(k)}
                        className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                          metric === k ? "bg-white/15 text-white" : "text-slate-400 hover:text-slate-200"
                        }`}
                      >
                        {lang === "zh" ? zhL : enL}
                      </button>
                    ))}
                  </div>
                  {baselineRun && (
                    <span className="flex items-center gap-1.5 text-[11px] text-slate-400">
                      <span className="inline-block h-0 w-4 border-t border-dashed border-slate-400" />
                      {lang === "zh" ? "虚线 = 不作为沉默基准" : "Dashed = Do-Nothing Baseline"}
                    </span>
                  )}
                </div>
                <FanChart
                  timeline={result.timeline}
                  baselineTimeline={baselineRun?.timeline || null}
                  metric={metric}
                  triggerTick={result.trigger_tick}
                  activeTick={activeTick}
                  onSelectTick={(t) => {
                    setPlaying(false);
                    setActiveTick(t);
                  }}
                  lang={lang}
                />
              </div>
            </>
          )}
        </section>

        {/* Right Tabbed Glass Intelligence Dock (Default Tab: Causal Chain!) */}
        <aside className="flex flex-col gap-3 lg:col-span-3">
          <div className="glass-panel flex flex-1 flex-col rounded-2xl p-4">
            <div className="mb-4 grid grid-cols-4 gap-1 rounded-xl border border-white/[0.07] bg-white/[0.02] p-1 text-[11px]">
              <button
                onClick={() => setRightTab("causal")}
                className={`rounded-lg py-1.5 font-medium transition ${
                  rightTab === "causal" ? "bg-cyan-400/20 text-cyan-300" : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {lang === "zh" ? "因果链" : "Why"}
              </button>
              <button
                onClick={() => setRightTab("compare")}
                className={`rounded-lg py-1.5 font-medium transition ${
                  rightTab === "compare" ? "bg-white/15 text-white" : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {lang === "zh" ? "对撞" : "Matrix"}
              </button>
              <button
                onClick={() => setRightTab("geo")}
                className={`rounded-lg py-1.5 font-medium transition ${
                  rightTab === "geo" ? "bg-white/15 text-white" : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {lang === "zh" ? "AI信源" : "GEO"}
              </button>
              <button
                onClick={() => setRightTab("feed")}
                className={`rounded-lg py-1.5 font-medium transition ${
                  rightTab === "feed" ? "bg-white/15 text-white" : "text-slate-400 hover:text-slate-200"
                }`}
              >
                {lang === "zh" ? "情报流" : "Feed"}
              </button>
            </div>

            {/* Tab 0: Explicit Step-by-Step Causal Attribution Chain */}
            {rightTab === "causal" && (
              <div className="space-y-3">
                <div className="text-[11px] leading-relaxed text-slate-400">
                  {lang === "zh"
                    ? "透明拆解你的输入如何一步步推动 10,000+ 智能体与 AI 搜索产生净变化："
                    : "Step-by-step causal trace showing how your action bent the simulation vs. staying silent:"}
                </div>
                {causalChain.map((step) => {
                  const dotCol =
                    step.impact === "positive"
                      ? "bg-emerald-400"
                      : step.impact === "negative"
                      ? "bg-[#ff3b5c]"
                      : "bg-cyan-400";
                  return (
                    <div
                      key={step.stage}
                      className="rounded-xl border border-white/[0.07] bg-white/[0.025] p-3 text-xs"
                    >
                      <div className="mb-1 flex items-center justify-between gap-2">
                        <span className="flex items-center gap-1.5 font-semibold text-white">
                          <span className={`h-2 w-2 shrink-0 rounded-full ${dotCol}`} />
                          {step.title[lang]}
                        </span>
                        <span className="shrink-0 font-mono text-[10px] tabular-nums text-slate-500">
                          T+{step.hour}h
                        </span>
                      </div>
                      <p className="text-[11px] leading-relaxed text-slate-300">{step.detail[lang]}</p>
                    </div>
                  );
                })}
                {draftAnatomy && draftAnatomy.detected_cues.length > 0 && (
                  <div className="rounded-xl border border-cyan-400/20 bg-cyan-400/[0.04] p-3 text-[11px]">
                    <div className="mb-1.5 flex items-center gap-1 font-medium text-cyan-300">
                      <ArrowRight className="h-3.5 w-3.5" />
                      {lang === "zh" ? "命中的关键文案信号" : "Detected Linguistic Signals"}
                    </div>
                    <ul className="space-y-1 text-slate-300">
                      {draftAnatomy.detected_cues.map((cue, idx) => (
                        <li key={idx}>· {cue[lang]}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}

            {/* Tab 1: Strategy Matrix */}
            {rightTab === "compare" && comparison && currentScenario && (
              <div className="flex flex-1 flex-col">
                <p className="mb-4 text-xs leading-relaxed text-slate-300">
                  {comparison.recommendation_reason[lang]}
                </p>
                <div className="space-y-2.5">
                  {[...comparison.runs]
                    .sort((a, b) => a.summary.escalation_risk_score - b.summary.escalation_risk_score)
                    .map((r, rankIdx) => {
                      const st = currentScenario.strategies.find((s) => s.id === r.strategy_id);
                      const isBest = r.strategy_id === comparison.recommended_strategy_id;
                      const isActive = r.strategy_id === selectedStrategyId;
                      const pct = Math.min(100, Math.max(8, r.summary.escalation_risk_score));
                      return (
                        <button
                          key={r.run_id}
                          onClick={() => {
                            setSelectedStrategyId(r.strategy_id);
                            setResult(r);
                            setActiveTick(r.ticks - 1);
                            setCausalChain(buildPresetCausal(r, baselineRun, currentScenario));
                          }}
                          className={`w-full rounded-xl border p-3 text-left transition ${
                            isActive
                              ? "border-cyan-400/50 bg-cyan-400/[0.08]"
                              : "border-white/[0.06] bg-white/[0.02] hover:border-white/15"
                          }`}
                        >
                          <div className="flex items-center justify-between gap-2 text-xs">
                            <span className="truncate font-medium text-white">
                              {rankIdx + 1}. {st?.name[lang] || r.strategy_id}
                            </span>
                            <span
                              className={`font-mono font-semibold tabular-nums ${
                                isBest ? "text-emerald-300" : pct > 45 ? "text-[#ff3b5c]" : "text-slate-300"
                              }`}
                            >
                              {r.summary.escalation_risk_score}
                            </span>
                          </div>
                          <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-white/[0.07]">
                            <div
                              className="h-full rounded-full"
                              style={{
                                width: `${pct}%`,
                                backgroundColor: isBest ? "#10b981" : pct > 45 ? "#ff3b5c" : "#22d3ee",
                              }}
                            />
                          </div>
                          <div className="mt-1.5 flex justify-between font-mono text-[10px] tabular-nums text-slate-400">
                            <span>P90 Panic {r.summary.peak_panic_p90}%</span>
                            <span>GEO {r.summary.final_geo_pollution_p50}%</span>
                          </div>
                        </button>
                      );
                    })}
                </div>
              </div>
            )}

            {/* Tab 2: GEO Citations */}
            {rightTab === "geo" && result?.geo_sources && (
              <div className="space-y-2.5">
                {result.geo_sources.map((src) => (
                  <div
                    key={src.doc_id}
                    className="rounded-xl border border-white/[0.07] bg-white/[0.025] p-3 text-xs"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="truncate font-mono text-[11px] text-slate-400">{src.domain_name}</span>
                      <span
                        className={`rounded-full px-2 py-0.5 font-mono text-[10px] font-medium ${
                          src.stance < 0 ? "bg-[#ff3b5c]/15 text-rose-300" : "bg-emerald-500/15 text-emerald-300"
                        }`}
                      >
                        {src.stance < 0 ? "RISK" : "SAFE"} · {src.authority}
                      </span>
                    </div>
                    <p className="mt-1.5 text-xs leading-relaxed text-slate-200">{src.title[lang]}</p>
                  </div>
                ))}
              </div>
            )}

            {/* Tab 3: Synthetic Feed */}
            {rightTab === "feed" && result && (
              <div className="space-y-2.5 overflow-y-auto pr-0.5">
                {result.sample_posts.map((post) => (
                  <div
                    key={post.id}
                    className="rounded-xl border border-white/[0.07] bg-white/[0.025] p-3 text-xs"
                  >
                    <div className="mb-1 flex items-center justify-between gap-2">
                      <span className="flex items-center gap-1.5 font-mono text-[11px] text-cyan-300">
                        {post.author_tier === "red_swarm" && <Bot className="h-3.5 w-3.5 text-[#ff3b5c]" />}
                        {post.author_handle}
                      </span>
                      <span className="font-mono text-[10px] tabular-nums text-slate-500">T+{post.hour}h</span>
                    </div>
                    <p className="text-xs leading-relaxed text-slate-300">{post.content[lang]}</p>
                  </div>
                ))}
              </div>
            )}

            {result && (
              <div className="mt-auto border-t border-white/[0.07] pt-3 text-[10px] leading-relaxed text-slate-500">
                <span className="font-mono text-slate-400">GB-45438-2025 / C2PA-SIM</span> ·{" "}
                {result.watermark_notice[lang]}
              </div>
            )}
          </div>
        </aside>
      </main>
    </div>
  );
}
