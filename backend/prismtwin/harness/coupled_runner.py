"""Coupled v0.6 Agentic + CSR Graph + 64-Persona Policy Distillation + Real-Time NDJSON Streaming Runner."""

from __future__ import annotations

from collections import OrderedDict
from collections.abc import AsyncIterator
import asyncio
import hashlib
import json
import time
import numpy as np

from prismtwin.engine.causal import analyze_custom_draft
from prismtwin.engine.simulator import run_ensemble_simulation
from prismtwin.framework.micro_personas import compile_deterministic_policy_matrix
from prismtwin.harness.council_agents import run_agent_council_debate
from prismtwin.harness.grassroots_agents import hydrate_grassroots_cohort
from prismtwin.harness.interpreter_agent import run_interpreter_agent
from prismtwin.harness.policy_distiller import _fallback_distillation, run_policy_distiller_agent
from prismtwin.harness.vertex_client import DEFAULT_INTERPRETER_MODEL, get_llm_client
from prismtwin.models import (
    AgentTraceEntry,
    AgentTurnRecord,
    BilingualText,
    BlueStrategyOption,
    CausalStep,
    CustomTestRequest,
    CustomTestResult,
    DistilledPolicySummary,
    DraftAnatomy,
    HarnessTelemetry,
    SimulationRequest,
    SyntheticPost,
)
from prismtwin.scenarios.catalog import SCENARIOS, get_scenario

_AGENT_CACHE: OrderedDict[
    str,
    tuple[DraftAnatomy, list[AgentTurnRecord], list[list[float]], float, DistilledPolicySummary, list[AgentTraceEntry]],
] = OrderedDict()
_MAX_AGENT_CACHE = 64


def _agent_cache_key(req: CustomTestRequest, crisis_text: str) -> str:
    byok_tag = f"byok:{req.byok.model}" if (req.byok and req.byok.enabled and req.byok.api_key) else "vertex35"
    raw = f"v061|{req.scenario_id}|{crisis_text.strip()}|{req.custom_response_text.strip()}|{req.trigger_tick}|{byok_tag}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _compile_coupled_strategy(
    response_text: str,
    anatomy: DraftAnatomy,
    council: list[AgentTurnRecord],
    distilled_matrix: list[list[float]] | None = None,
    peer_cascade_gain: float = 0.36,
) -> BlueStrategyOption:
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

    auditor_turns = [t for t in council if t.agent_id == "kol_auditor"]
    auditor_endorsement = sum(t.stance_delta for t in auditor_turns) if auditor_turns else 0.0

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
        name=BilingualText(en="Agent-Coupled Custom Draft", zh="智能体策略蒸馏方案"),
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
        distilled_policy_matrix=distilled_matrix,
        peer_cascade_gain=peer_cascade_gain,
    )


def _run_dual_csr_ensembles_sync(
    base_scenario_id: str,
    coupled_strategy: BlueStrategyOption,
    req: CustomTestRequest,
) -> tuple:
    base_scenario = get_scenario(base_scenario_id)
    scenario_copy = base_scenario.model_copy(deep=True)
    if req.custom_crisis_text and req.custom_crisis_text.strip():
        txt = req.custom_crisis_text.strip()
        scenario_copy.seed_narrative = BilingualText(en=txt, zh=txt)
    scenario_copy.strategies = [s for s in scenario_copy.strategies if s.id != coupled_strategy.id] + [coupled_strategy]

    ephemeral_id = f"_tmp_ag_{base_scenario.id}_{int(time.time() * 1000000) % 1000000}"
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

    custom_run.scenario_id = base_scenario.id
    baseline.scenario_id = base_scenario.id
    return baseline, custom_run, scenario_copy.seed_narrative


async def iter_agentic_counterfactual_events(req: CustomTestRequest) -> AsyncIterator[dict]:
    """
    Stream live incremental simulation events (for NDJSON SSE UI progress):
    boot -> anatomy -> distillation -> council -> csr_done -> complete.
    """
    base_scenario = get_scenario(req.scenario_id)
    crisis_text = (
        req.custom_crisis_text.strip()
        if (req.custom_crisis_text and req.custom_crisis_text.strip())
        else f"{base_scenario.seed_narrative.zh} ({base_scenario.seed_narrative.en})"
    )

    yield {
        "event": "stage",
        "step": 1,
        "pct": 10,
        "msg_zh": f"已连接 Vertex AI ({DEFAULT_INTERPRETER_MODEL})：并发启动原话雷区拆解、64微画像策略蒸馏与 6大V两轮辩论...",
        "msg_en": f"Connected to Vertex AI ({DEFAULT_INTERPRETER_MODEL}): running Agent 0, 64-Persona Distiller & 6-KOL Debate...",
    }

    llm_t0 = time.perf_counter()
    cache_hit = False
    cache_key = _agent_cache_key(req, crisis_text)
    prelim_anatomy, prelim_strat = analyze_custom_draft(req.custom_response_text)
    client = get_llm_client()

    if req.use_agent_harness and cache_key in _AGENT_CACHE:
        _AGENT_CACHE.move_to_end(cache_key)
        anatomy, council, policy_mat_list, peer_gain, policy_summary, raw_traces = _AGENT_CACHE[cache_key]
        traces = [t.model_copy(update={"cached": True, "latency_ms": 0, "estimated_cost_usd": 0.0}) for t in raw_traces]
        cache_hit = True
        yield {
            "event": "anatomy",
            "step": 2,
            "pct": 35,
            "msg_zh": "命中语义缓存：已完成原话雷区扫描与 64×6 策略张量加载",
            "msg_en": "Semantic cache hit: loaded Agent 0 framing & 64×6 policy tensor",
            "anatomy": anatomy.model_dump(),
        }
        yield {
            "event": "council",
            "step": 3,
            "pct": 62,
            "msg_zh": f"6 大核心大V两轮交叉辩论就绪（共 {len(council)} 条交锋）",
            "msg_en": f"6-KOL 2-round debate ready ({len(council)} turns)",
            "agent_council": [c.model_dump() for c in council],
            "policy_distillation": policy_summary.model_dump(),
        }
    elif req.use_agent_harness:
        t_a0 = asyncio.create_task(
            run_interpreter_agent(
                client=client,
                crisis_text=crisis_text,
                response_text=req.custom_response_text,
                scenario_title=f"{base_scenario.title.en} / {base_scenario.title.zh}",
                byok=req.byok,
            )
        )
        t_dist = asyncio.create_task(
            run_policy_distiller_agent(
                client=client,
                crisis_text=crisis_text,
                response_text=req.custom_response_text,
                scenario=base_scenario,
                base_strategy=prelim_strat,
                anatomy=prelim_anatomy,
                byok=req.byok,
            )
        )
        t_council = asyncio.create_task(
            run_agent_council_debate(
                client=client,
                crisis_text=crisis_text,
                response_text=req.custom_response_text,
                anatomy=None,
                trigger_tick=req.trigger_tick,
                byok=req.byok,
            )
        )

        pending = {t_a0, t_dist, t_council}
        anatomy = prelim_anatomy
        t0_trace = None
        raw_mat_list = []
        peer_gain = 0.36
        policy_summary = None
        dist_trace = None
        council: list[AgentTurnRecord] = []
        council_traces: list[AgentTraceEntry] = []

        while pending:
            done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
            for d in done:
                if d is t_a0:
                    anatomy, t0_trace = d.result()
                    yield {
                        "event": "anatomy",
                        "step": 2,
                        "pct": 30,
                        "msg_zh": f"Agent 0 拆解完成（证据 {anatomy.evidence_score} · 史翠珊风险 {anatomy.streisand_risk_score}%），正在等待大V交叉辩论...",
                        "msg_en": f"Agent 0 complete (Evidence {anatomy.evidence_score}, Streisand {anatomy.streisand_risk_score}%)",
                        "anatomy": anatomy.model_dump(),
                    }
                elif d is t_dist:
                    raw_mat_list, peer_gain, policy_summary, dist_trace = d.result()
                    yield {
                        "event": "distillation",
                        "step": 2,
                        "pct": 46,
                        "msg_zh": f"64微画像×6动作策略张量蒸馏完成（圈层传染增益 {peer_gain}）...",
                        "msg_en": f"Distilled 64×6 conditional policy tensor (peer gain {peer_gain})",
                        "policy_distillation": policy_summary.model_dump(),
                    }
                elif d is t_council:
                    council, council_traces = d.result()
                    yield {
                        "event": "council",
                        "step": 3,
                        "pct": 66,
                        "msg_zh": f"6 大核心大V两轮交叉辩论完成（共 {len(council)} 条真实发言），开始驱动 {req.population_size:,} 人 CSR 图谱...",
                        "msg_en": f"6-KOL debate complete ({len(council)} posts); launching {req.population_size:,}-node CSR graph...",
                        "agent_council": [c.model_dump() for c in council],
                    }

        assert policy_summary is not None and t0_trace is not None and dist_trace is not None
        temp_coupled = _compile_coupled_strategy(req.custom_response_text, anatomy, council)
        det_prelim = compile_deterministic_policy_matrix(prelim_strat, base_scenario)
        det_coupled = compile_deterministic_policy_matrix(temp_coupled, base_scenario)
        reanchored = np.clip(np.asarray(raw_mat_list, dtype=np.float32) + (det_coupled - det_prelim), -3.5, 3.5)
        policy_mat_list = reanchored.round(4).tolist()

        traces = [t0_trace, dist_trace] + council_traces
        if any(t.provider in ("vertex_ai", "byok") for t in traces):
            _AGENT_CACHE[cache_key] = (anatomy, council, policy_mat_list, peer_gain, policy_summary, traces)
            if len(_AGENT_CACHE) > _MAX_AGENT_CACHE:
                _AGENT_CACHE.popitem(last=False)
    else:
        anatomy = prelim_anatomy
        council = []
        policy_mat_list, peer_gain, policy_summary = _fallback_distillation(prelim_strat, base_scenario, anatomy)
        traces = [
            AgentTraceEntry(
                step="deterministic_only",
                agent_id="heuristic_parser",
                provider="heuristic_fallback",
                model="deterministic_policy",
                latency_ms=1,
            )
        ]

    coupled_strategy = _compile_coupled_strategy(
        req.custom_response_text,
        anatomy,
        council,
        distilled_matrix=policy_mat_list,
        peer_cascade_gain=peer_gain,
    )

    yield {
        "event": "stage",
        "step": 4,
        "pct": 74,
        "msg_zh": f"正在并行演算 {req.ensemble_size} 个平行宇宙 × {req.population_size:,} 个体 × ~{req.population_size * 12:,} 条 CSR 社交边...",
        "msg_en": f"Simulating {req.ensemble_size} worlds × {req.population_size:,} agents × ~{req.population_size * 12:,} CSR edges...",
    }

    simd_t0 = time.perf_counter()
    baseline, custom_run, seed_narr = await asyncio.to_thread(
        _run_dual_csr_ensembles_sync,
        base_scenario.id,
        coupled_strategy,
        req,
    )
    simd_ms = int((time.perf_counter() - simd_t0) * 1000)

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
                content=seed_narr,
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

    yield {
        "event": "csr_done",
        "step": 5,
        "pct": 88,
        "msg_zh": f"CSR 48h 图谱演化完成（耗时 {simd_ms}ms），正在用 Gemini 3.5 Flash-Lite 具身唤醒 6 位草根 #ID 原声...",
        "msg_en": f"CSR 48h contagion finished ({simd_ms}ms); hydrating 6 grassroots #ID voices...",
        "custom_run": custom_run.model_dump(),
        "baseline_run": baseline.model_dump(),
    }

    live_llm_ok = req.use_agent_harness and (
        cache_hit or any(t.provider in ("vertex_ai", "byok") for t in traces)
    )
    grassroots_voices, grass_traces = await hydrate_grassroots_cohort(
        client=client,
        profiles=custom_run.spotlight_samples[:8],
        crisis_text=crisis_text,
        response_text=req.custom_response_text,
        use_llm=live_llm_ok,
        byok=req.byok,
    )
    traces.extend(grass_traces)
    llm_ms = max(1, int((time.perf_counter() - llm_t0) * 1000) - simd_ms)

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

    base_by_id = {c.id: c for c in baseline.clusters}
    biggest_mover = max(
        custom_run.clusters,
        key=lambda c: abs(c.panic_pct - base_by_id[c.id].panic_pct),
    )
    mover_delta = round(biggest_mover.panic_pct - base_by_id[biggest_mover.id].panic_pct, 1)
    t_hour = req.trigger_tick * 2

    top_agent = max(council, key=lambda a: abs(a.stance_delta) + a.virality_push * 0.5) if council else None
    landmine_note_en = f" Flagged landmine quote: '{anatomy.quote_landmines[0].quote}'." if anatomy.quote_landmines else ""
    landmine_note_zh = f" 抓出高危话柄：「{anatomy.quote_landmines[0].quote}」。" if anatomy.quote_landmines else ""

    gt = custom_run.graph_telemetry
    edges_num = gt.num_edges if gt else req.population_size * 12
    act_counts = gt.action_distribution.counts if gt else {}
    ai_q_n = act_counts.get("QUERY_AI_SEARCH", 0)
    repost_n = act_counts.get("REPOST_OUTRAGE", 0) + act_counts.get("QUOTE_MOCK", 0)

    causal_chain = [
        CausalStep(
            stage="1_agent0_and_distiller",
            hour=t_hour,
            title=BilingualText(
                en="Agent 0 Framing + 64-Persona Policy Distillation",
                zh="① Agent 0 话柄拆解 + 64类微画像在线策略蒸馏",
            ),
            detail=BilingualText(
                en=(
                    f"Evidence {anatomy.evidence_score}/100 · Streisand {anatomy.streisand_risk_score}% · "
                    f"Compiled 64×6 conditional action tensor (peer gain {peer_gain}).{landmine_note_en}"
                ),
                zh=(
                    f"硬证据 {anatomy.evidence_score}/100 · 史翠珊风险 {anatomy.streisand_risk_score}% · "
                    f"在线编译 64×6 离散动作策略张量（圈层传染增益 {peer_gain}）。{landmine_note_zh}"
                ),
            ),
            impact="negative" if anatomy.streisand_risk_score >= 55 else ("positive" if anatomy.evidence_score >= 55 else "neutral"),
        ),
        CausalStep(
            stage="2_tier1_debate",
            hour=min(46, t_hour + 4),
            title=BilingualText(
                en=f"6-Agent Hub Debate Led by {top_agent.handle if top_agent else 'Tier-1 KOLs'}",
                zh=f"② 6 大核心大V两轮交叉辩论（焦点：{top_agent.handle if top_agent else 'Tier-1'}）",
            ),
            detail=BilingualText(
                en=(
                    f"{top_agent.handle} triggered '{top_agent.action}' ({top_agent.stance_delta:+.2f}), seeding scale-free hub edges across {edges_num:,} CSR links."
                    if top_agent
                    else f"Tier-1 hubs injected stance signals across {edges_num:,} CSR social graph links."
                ),
                zh=(
                    f"{top_agent.handle} 触发「{top_agent.action}」（偏移 {top_agent.stance_delta:+.2f}），沿幂律大V关注边向 {edges_num:,} 条 CSR 社交关系广播。"
                    if top_agent
                    else f"Tier-1 节点沿 {edges_num:,} 条 CSR 真实社交边注入立场信号。"
                ),
            ),
            impact="negative" if (top_agent and top_agent.stance_delta < -0.15) else ("positive" if (top_agent and top_agent.stance_delta > 0.15) else "neutral"),
        ),
        CausalStep(
            stage="3_csr_cascade",
            hour=min(46, t_hour + 10),
            title=BilingualText(
                en=f"CSR Graph Contagion & Discrete Actions: {biggest_mover.label.en}",
                zh=f"③ {edges_num:,} 边 CSR 圈层传染与离散动作：{biggest_mover.label.zh}",
            ),
            detail=BilingualText(
                en=(
                    f"{repost_n:,} individuals executed REPOST/MOCK and {ai_q_n:,} queried AI Search; "
                    f"{biggest_mover.label.en} panic shifted {mover_delta:+.1f}% vs. silent baseline."
                ),
                zh=(
                    f"全网共 {repost_n:,} 名个体触发转发/二创玩梗、{ai_q_n:,} 人主动检索 AI 搜索核实；"
                    f"{biggest_mover.label.zh}恐慌率较沉默基准变化 {mover_delta:+.1f}%。"
                ),
            ),
            impact="negative" if mover_delta > 3 else ("positive" if mover_delta < -3 else "neutral"),
        ),
        CausalStep(
            stage="4_net_verdict",
            hour=48,
            title=BilingualText(
                en="48h Net Verdict (CSR Society × Grassroots Hydration)",
                zh="④ 48h 净因果裁决（CSR 图谱涌现 × 草根个体具身抽检）",
            ),
            detail=BilingualText(
                en=f"P90 Panic {panic_delta:+.1f}% · Trust {trust_delta:+.1f} pts · GEO {geo_delta:+.1f}% · Rebound {custom_run.summary.streisand_probability}%.",
                zh=f"P90 峰值恐慌 {panic_delta:+.1f}% · 终态信任 {trust_delta:+.1f} 分 · AI搜索污染 {geo_delta:+.1f}% · 反弹概率 {custom_run.summary.streisand_probability}%。",
            ),
            impact="negative" if panic_delta > 3 else ("positive" if panic_delta < -5 else "neutral"),
        ),
    ]

    final_res = CustomTestResult(
        anatomy=anatomy,
        custom_run=custom_run,
        baseline_run=baseline,
        panic_delta_p90=panic_delta,
        trust_delta_p50=trust_delta,
        geo_delta_p50=geo_delta,
        causal_chain=causal_chain,
        agent_council=council,
        grassroots_voices=grassroots_voices,
        policy_distillation=policy_summary,
        harness=harness_telemetry,
    )
    yield {
        "event": "complete",
        "step": 6,
        "pct": 100,
        "msg_zh": "全链路风洞推演完成！正在自动回放 48h 传染过程...",
        "msg_en": "Counterfactual wind-tunnel simulation complete!",
        "result": final_res.model_dump(),
    }


async def stream_ndjson_custom_test(req: CustomTestRequest) -> AsyncIterator[str]:
    async for payload in iter_agentic_counterfactual_events(req):
        yield json.dumps(payload, ensure_ascii=False) + "\n"


async def run_agentic_counterfactual_test(req: CustomTestRequest) -> CustomTestResult:
    final_payload: dict | None = None
    async for payload in iter_agentic_counterfactual_events(req):
        if payload.get("event") == "complete":
            final_payload = payload["result"]
    assert final_payload is not None
    return CustomTestResult.model_validate(final_payload)
