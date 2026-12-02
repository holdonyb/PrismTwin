"""Coupled Agentic + SIMD Monte Carlo Harness Runner (State Machine + Embodied LLM Agents)."""

from __future__ import annotations

from collections import OrderedDict
import asyncio
import hashlib
import time

from prismtwin.engine.simulator import run_ensemble_simulation
from prismtwin.harness.council_agents import run_agent_council_debate
from prismtwin.harness.interpreter_agent import run_interpreter_agent
from prismtwin.harness.vertex_client import DEFAULT_INTERPRETER_MODEL, get_llm_client
from prismtwin.models import (
    AgentTraceEntry,
    AgentTurnRecord,
    BilingualText,
    BlueStrategyOption,
    CausalStep,
    CustomTestRequest,
    CustomTestResult,
    DraftAnatomy,
    HarnessTelemetry,
    SimulationRequest,
    SyntheticPost,
)
from prismtwin.scenarios.catalog import SCENARIOS, get_scenario

# Semantic cache for identical (scenario, crisis, response, mode) LLM analyses (< 2 ms hit)
_AGENT_CACHE: OrderedDict[str, tuple[DraftAnatomy, list[AgentTurnRecord], list[AgentTraceEntry]]] = OrderedDict()
_MAX_AGENT_CACHE = 64


def _agent_cache_key(req: CustomTestRequest, crisis_text: str) -> str:
    byok_tag = f"byok:{req.byok.model}" if (req.byok and req.byok.enabled and req.byok.api_key) else "vertex"
    raw = f"{req.scenario_id}|{crisis_text.strip()}|{req.custom_response_text.strip()}|{req.trigger_tick}|{byok_tag}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _compile_coupled_strategy(
    response_text: str,
    anatomy: DraftAnatomy,
    council: list[AgentTurnRecord],
) -> BlueStrategyOption:
    """
    True Agent-to-State-Machine Coupling:
    Synthesize per-archetype belief pulls, Streisand probability, and credibility directly from
    Agent 0's framing diagnosis + Round 1 & Round 2 embodied Tier-1 Agent debate outcomes!
    """
    # Combine Interpreter priors (45%) + Actual Tier-1 Agent stance shifts across Round 1 & 2 (55%)
    arch_pulls: dict[str, float] = dict(anatomy.archetype_impulses)
    agent_deltas_by_arch: dict[str, list[float]] = {}
    meme_or_attack_count = 0
    avg_virality_neg = []

    for turn in council:
        agent_deltas_by_arch.setdefault(turn.archetype, []).append(turn.stance_delta)
        if turn.action in ("meme_mock", "repost_attack", "panic_sell") and turn.agent_id != "red_swarm_cmd":
            meme_or_attack_count += 1
            avg_virality_neg.append(turn.virality_push)

    for arch, deltas in agent_deltas_by_arch.items():
        agent_net = max(-1.0, min(1.0, sum(deltas)))
        prior = float(arch_pulls.get(arch, 0.0))
        arch_pulls[arch] = round(max(-1.0, min(1.0, 0.45 * prior + 0.55 * agent_net)), 3)

    # Check if @indep_auditor_lab (FactChecker) defended vs attacked
    auditor_turns = [t for t in council if t.agent_id == "kol_auditor"]
    auditor_endorsement = sum(t.stance_delta for t in auditor_turns) if auditor_turns else 0.0

    # Derive Streisand trigger risk from Interpreter + actual MemeMaker/Skeptic attack actions
    streisand_from_agents = min(1.0, meme_or_attack_count * 0.22)
    coupled_streisand = round(
        max(0.03, min(0.96, 0.55 * (anatomy.streisand_risk_score / 100.0) + 0.45 * streisand_from_agents)),
        3,
    )

    coupled_cred = round(
        max(
            -0.40,
            min(
                0.96,
                0.60 * (anatomy.evidence_score / 100.0)
                + 0.35 * auditor_endorsement
                - (0.28 if coupled_streisand >= 0.60 and anatomy.evidence_score < 45 else 0.0),
            ),
        ),
        3,
    )
    coupled_geo = round(
        max(0.05, min(0.98, 0.75 * (anatomy.geo_authority_score / 100.0) + 0.25 * max(0.0, auditor_endorsement))),
        3,
    )
    coupled_empathy = round(
        max(-0.40, min(0.90, (anatomy.empathy_score / 100.0) * 0.85 - (0.25 if coupled_streisand >= 0.60 else 0.0))),
        3,
    )
    swarm_boost = round(sum(avg_virality_neg) / max(len(avg_virality_neg), 1) * 0.35, 3) if avg_virality_neg else 0.0

    action_type = (
        "legal_takedown"
        if coupled_streisand >= 0.52
        else ("engineering_teardown" if coupled_cred >= 0.52 else "pr_press_release")
    )

    return BlueStrategyOption(
        id="custom_agentic_draft",
        name=BilingualText(en="Agent-Coupled Custom Draft", zh="智能体耦合压测方案"),
        description=BilingualText(en=response_text[:240], zh=response_text[:240]),
        action_type=action_type,
        default_trigger_tick=3,
        credibility_boost=coupled_cred,
        geo_authority_boost=coupled_geo,
        streisand_risk=coupled_streisand,
        empathy_score=coupled_empathy,
        cost_tier="medium",
        archetype_impulses=arch_pulls,
        swarm_virality_boost=swarm_boost,
    )


async def run_agentic_counterfactual_test(req: CustomTestRequest) -> CustomTestResult:
    """
    Full Hybrid Agentic + 100k SIMD State Machine Execution:
    1. Agent 0 (Vertex AI) performs semantic framing & quote-level landmine diagnosis.
    2. Agents 1-6 (Vertex AI parallel asyncio.gather) run a 2-round embodied reaction & cross-debate.
    3. Coupled Impulse Compiler maps real LLM debate outcomes into per-archetype vector pulls.
    4. WindTunnelEngine runs identical-seed 10k-100k SIMD Monte Carlo ensembles (Your Action vs Do Nothing).
    """
    base_scenario = get_scenario(req.scenario_id)
    crisis_text = (
        req.custom_crisis_text.strip()
        if (req.custom_crisis_text and req.custom_crisis_text.strip())
        else f"{base_scenario.seed_narrative.zh} ({base_scenario.seed_narrative.en})"
    )

    llm_t0 = time.perf_counter()
    cache_hit = False
    cache_key = _agent_cache_key(req, crisis_text)

    if req.use_agent_harness and cache_key in _AGENT_CACHE:
        _AGENT_CACHE.move_to_end(cache_key)
        anatomy, council, raw_traces = _AGENT_CACHE[cache_key]
        traces = [t.model_copy(update={"cached": True, "latency_ms": 0, "estimated_cost_usd": 0.0}) for t in raw_traces]
        cache_hit = True
    elif req.use_agent_harness:
        client = get_llm_client()
        # Run Agent 0 (Interpreter) and the 6-Agent Council concurrently to cut wall-clock latency by ~40%
        (anatomy, t0_trace), (council, council_traces) = await asyncio.gather(
            run_interpreter_agent(
                client=client,
                crisis_text=crisis_text,
                response_text=req.custom_response_text,
                scenario_title=f"{base_scenario.title.en} / {base_scenario.title.zh}",
                byok=req.byok,
            ),
            run_agent_council_debate(
                client=client,
                crisis_text=crisis_text,
                response_text=req.custom_response_text,
                anatomy=None,
                trigger_tick=req.trigger_tick,
                byok=req.byok,
            ),
        )
        traces = [t0_trace] + council_traces
        # Only cache if Vertex/BYOK actually ran live
        if any(t.provider in ("vertex_ai", "byok") for t in traces):
            _AGENT_CACHE[cache_key] = (anatomy, council, traces)
            if len(_AGENT_CACHE) > _MAX_AGENT_CACHE:
                _AGENT_CACHE.popitem(last=False)
    else:
        # Fast deterministic mode explicitly requested
        from prismtwin.engine.causal import analyze_custom_draft

        anatomy, _ = analyze_custom_draft(req.custom_response_text)
        council = []
        traces = [
            AgentTraceEntry(
                step="deterministic_only",
                agent_id="heuristic_parser",
                provider="heuristic_fallback",
                model="deterministic_policy",
                latency_ms=1,
            )
        ]

    llm_ms = int((time.perf_counter() - llm_t0) * 1000)

    # Compile real Agent outcomes into State-Machine Strategy
    coupled_strategy = _compile_coupled_strategy(req.custom_response_text, anatomy, council)

    # Run identical-seed 10k-100k SIMD Monte Carlo ensembles (Baseline vs Coupled Agentic Action)
    simd_t0 = time.perf_counter()
    scenario_copy = base_scenario.model_copy(deep=True)
    if req.custom_crisis_text and req.custom_crisis_text.strip():
        txt = req.custom_crisis_text.strip()
        scenario_copy.seed_narrative = BilingualText(en=txt, zh=txt)
    scenario_copy.strategies = [s for s in scenario_copy.strategies if s.id != coupled_strategy.id] + [coupled_strategy]

    ephemeral_id = f"_tmp_ag_{base_scenario.id}_{int(time.time() * 1000) % 100000}"
    scenario_copy.id = ephemeral_id
    SCENARIOS[ephemeral_id] = scenario_copy
    try:
        baseline = run_ensemble_simulation(
            SimulationRequest(
                scenario_id=ephemeral_id,
                strategy_id="do_nothing",
                trigger_tick=req.trigger_tick,
                population_size=req.population_size,
                ensemble_size=req.ensemble_size,
                ticks=req.ticks,
                red_swarm_multiplier=req.red_swarm_multiplier,
                for_you_weight=req.for_you_weight,
                seed=req.seed,
            )
        )
        custom_run = run_ensemble_simulation(
            SimulationRequest(
                scenario_id=ephemeral_id,
                strategy_id=coupled_strategy.id,
                trigger_tick=req.trigger_tick,
                population_size=req.population_size,
                ensemble_size=req.ensemble_size,
                ticks=req.ticks,
                red_swarm_multiplier=req.red_swarm_multiplier,
                for_you_weight=req.for_you_weight,
                seed=req.seed,
            )
        )
    finally:
        SCENARIOS.pop(ephemeral_id, None)

    simd_ms = int((time.perf_counter() - simd_t0) * 1000)
    custom_run.scenario_id = base_scenario.id
    baseline.scenario_id = base_scenario.id

    # Replace static sample_posts with REAL live LLM Agent Round-1 & Round-2 posts!
    if council:
        live_posts: list[SyntheticPost] = [
            SyntheticPost(
                id="post_t0_seed",
                tick=0,
                hour=0,
                author_handle="@crisis_origin",
                author_tier="red_swarm",
                archetype="MemeMaker",
                channel="for_you_video",
                stance=-0.88,
                virality_score=86.0,
                content=scenario_copy.seed_narrative,
            ),
            SyntheticPost(
                id="post_user_blue",
                tick=req.trigger_tick,
                hour=req.trigger_tick * 2,
                author_handle="@your_official_response",
                author_tier="blue_official",
                archetype="FactChecker",
                channel="social_feed",
                stance=0.75,
                virality_score=80.0,
                content=BilingualText(en=req.custom_response_text, zh=req.custom_response_text),
            ),
        ]
        for idx, turn in enumerate(council):
            live_posts.append(
                SyntheticPost(
                    id=f"agent_r{turn.round_num}_{idx}_{turn.agent_id}",
                    tick=min(req.ticks - 1, turn.hour // 2),
                    hour=turn.hour,
                    author_handle=turn.handle,
                    author_tier="red_swarm" if turn.agent_id == "red_swarm_cmd" else "tier1_kol",
                    archetype=turn.archetype,
                    channel="for_you_video" if turn.archetype == "MemeMaker" else "social_feed",
                    stance=turn.stance_after,
                    virality_score=round(turn.virality_push * 100.0, 1),
                    content=turn.public_post,
                )
            )
        custom_run.sample_posts = live_posts

    # Compute telemetry & counterfactual deltas
    panic_delta = round(custom_run.summary.peak_panic_p90 - baseline.summary.peak_panic_p90, 2)
    trust_delta = round(custom_run.summary.final_trust_p50 - baseline.summary.final_trust_p50, 2)
    geo_delta = round(custom_run.summary.final_geo_pollution_p50 - baseline.summary.final_geo_pollution_p50, 2)

    providers = {t.provider for t in traces}
    if "vertex_ai" in providers:
        engine_mode = "vertex_agentic_hybrid"
        custom_run.summary.llm_mode = "byok_hybrid"
    elif "byok" in providers:
        engine_mode = "byok_agentic_hybrid"
        custom_run.summary.llm_mode = "byok_hybrid"
    else:
        engine_mode = "heuristic_fallback"

    total_tokens = sum(t.prompt_tokens + t.output_tokens for t in traces)
    total_cost = round(sum(t.estimated_cost_usd for t in traces), 6)
    custom_run.summary.estimated_cost_usd = total_cost

    harness_telemetry = HarnessTelemetry(
        engine_mode=engine_mode,
        primary_model=next((t.model for t in traces if t.provider != "heuristic_fallback"), DEFAULT_INTERPRETER_MODEL),
        total_llm_calls=sum(1 for t in traces if t.provider != "heuristic_fallback"),
        total_tokens=total_tokens,
        total_cost_usd=total_cost,
        llm_latency_ms=llm_ms,
        simd_latency_ms=simd_ms,
        cache_hit=cache_hit,
        traces=traces,
    )

    # Build Agent-Grounded 4-Step Causal Attribution Chain
    base_by_id = {c.id: c for c in baseline.clusters}
    biggest_mover = max(
        custom_run.clusters,
        key=lambda c: abs(c.panic_pct - base_by_id[c.id].panic_pct),
    )
    mover_delta = round(biggest_mover.panic_pct - base_by_id[biggest_mover.id].panic_pct, 1)
    t_hour = req.trigger_tick * 2

    top_agent = max(council, key=lambda a: abs(a.stance_delta) + a.virality_push * 0.5) if council else None
    landmine_note_en = (
        f" Flagged landmine quote: '{anatomy.quote_landmines[0].quote}'."
        if anatomy.quote_landmines
        else ""
    )
    landmine_note_zh = (
        f" 抓出高危话柄：「{anatomy.quote_landmines[0].quote}」。"
        if anatomy.quote_landmines
        else ""
    )

    causal_chain = [
        CausalStep(
            stage="1_agent0_interpreter",
            hour=t_hour,
            title=BilingualText(
                en="Agent 0 Semantic Framing & Landmine Scan",
                zh="① 语义解读 Agent 拆解你的原话与话柄",
            ),
            detail=BilingualText(
                en=f"Evidence {anatomy.evidence_score}/100 · Empathy {anatomy.empathy_score}/100 · Streisand {anatomy.streisand_risk_score}% · GEO {anatomy.geo_authority_score}/100.{landmine_note_en}",
                zh=f"硬证据 {anatomy.evidence_score}/100 · 共情 {anatomy.empathy_score}/100 · 史翠珊风险 {anatomy.streisand_risk_score}% · AI信源 {anatomy.geo_authority_score}/100。{landmine_note_zh}",
            ),
            impact="negative" if anatomy.streisand_risk_score >= 55 else ("positive" if anatomy.evidence_score >= 55 else "neutral"),
        ),
        CausalStep(
            stage="2_tier1_debate",
            hour=min(46, t_hour + 4),
            title=BilingualText(
                en=f"6-Agent Council Debate Led by {top_agent.handle if top_agent else 'Tier-1 KOLs'}",
                zh=f"② 6 大具身智能体两轮交叉辩论（焦点：{top_agent.handle if top_agent else 'Tier-1'}）",
            ),
            detail=BilingualText(
                en=(
                    f"{top_agent.handle} triggered '{top_agent.action}' (stance shift {top_agent.stance_delta:+.2f}, virality {int(top_agent.virality_push * 100)}%) and injected real impulses into the 10k-100k vector population."
                    if top_agent
                    else "Tier-1 KOL agents evaluated the response and injected impulse vectors into downstream audiences."
                ),
                zh=(
                    f"{top_agent.handle} 做出「{top_agent.action}」动作（立场偏移 {top_agent.stance_delta:+.2f}，推流意愿 {int(top_agent.virality_push * 100)}%），辩论结果直接驱动下游 {req.population_size:,} 名状态机受众演化。"
                    if top_agent
                    else f"Tier-1 智能体评估后将立场脉冲注入 {req.population_size:,} 名下游状态机群体。"
                ),
            ),
            impact="negative" if (top_agent and top_agent.stance_delta < -0.15) else ("positive" if (top_agent and top_agent.stance_delta > 0.15) else "neutral"),
        ),
        CausalStep(
            stage="3_simd_cascade",
            hour=min(46, t_hour + 10),
            title=BilingualText(
                en=f"Downstream Cascade Tipping Point: {biggest_mover.label.en}",
                zh=f"③ 下游 {req.population_size:,} 状态机级联拐点：{biggest_mover.label.zh}",
            ),
            detail=BilingualText(
                en=f"Panic shifted {mover_delta:+.1f}% vs. silent baseline; AI-Search GEO pollution moved {geo_delta:+.1f}% (ending {custom_run.summary.final_geo_pollution_p50}%).",
                zh=f"该群体恐慌率相对沉默基准变化 {mover_delta:+.1f}%；AI 搜索引用池同步偏移 {geo_delta:+.1f}%（终态 {custom_run.summary.final_geo_pollution_p50}%）。",
            ),
            impact="negative" if mover_delta > 3 else ("positive" if mover_delta < -3 else "neutral"),
        ),
        CausalStep(
            stage="4_net_verdict",
            hour=48,
            title=BilingualText(
                en="48h Net Hybrid Verdict (Agent Debate × SIMD Ensemble)",
                zh="④ 48h 净因果裁决（智能体辩论 × 蒙特卡洛集合）",
            ),
            detail=BilingualText(
                en=f"P90 Panic {panic_delta:+.1f}% · Trust {trust_delta:+.1f} pts · Streisand Prob {custom_run.summary.streisand_probability}% ({harness_telemetry.engine_mode}).",
                zh=f"P90 峰值恐慌 {panic_delta:+.1f}% · 终态信任 {trust_delta:+.1f} 分 · 反弹概率 {custom_run.summary.streisand_probability}%（引擎：{harness_telemetry.engine_mode}）。",
            ),
            impact="negative" if panic_delta > 3 else ("positive" if panic_delta < -5 else "neutral"),
        ),
    ]

    return CustomTestResult(
        anatomy=anatomy,
        custom_run=custom_run,
        baseline_run=baseline,
        panic_delta_p90=panic_delta,
        trust_delta_p50=trust_delta,
        geo_delta_p50=geo_delta,
        causal_chain=causal_chain,
        agent_council=council,
        harness=harness_telemetry,
    )
