"""WindTunnelEngine: Modular 10k-100k+ Multi-Agent Monte Carlo Ensemble Orchestrator."""

from __future__ import annotations

import time
import uuid
import numpy as np

from prismtwin.framework.geo_rag import GEORagSimulator
from prismtwin.framework.population import ARCHETYPE_NAMES, ARCHETYPE_SPECS, PopulationRegistry
from prismtwin.framework.recsys import ForYouRecSys, LivePost
from prismtwin.framework.swarm import RedSwarmBandit
from prismtwin.models import (
    BilingualText,
    BlueStrategyOption,
    ClusterNodeTelemetry,
    CompareRequest,
    CompareResult,
    GEOSourceCitation,
    QuantileBand,
    ScenarioConfig,
    SimulationRequest,
    SimulationResult,
    SimulationSummary,
    SyntheticPost,
    TickEnsemblePoint,
)
from prismtwin.scenarios.catalog import get_scenario


class WindTunnelEngine:
    """
    Production-grade modular multi-agent orchestrator uniting:
    - PopulationRegistry (Tier-1 Anchors + Tier-2 Expressive + Tier-3 10k-100k Vector Agents)
    - ForYouRecSys (Horse-race velocity pool + platform moderation + Streisand rebound)
    - GEORagSimulator (40-source AI-Search citation & pollution dynamics)
    - RedSwarmBandit (Adaptive malicious AI swarm)
    """

    def simulate_world(
        self,
        scenario: ScenarioConfig,
        strategy: BlueStrategyOption,
        trigger_tick: int,
        population_size: int,
        ticks: int,
        red_swarm_multiplier: float,
        for_you_weight: float,
        rng: np.random.Generator,
    ) -> dict:
        pop = PopulationRegistry.build_from_scenario(scenario, population_size, rng)
        t3 = pop.tier3_vector
        t2 = pop.tier2_cohort

        kol_luck = float(np.clip(rng.normal(1.0, 0.16), 0.65, 1.45))
        recsys = ForYouRecSys(
            for_you_weight=for_you_weight,
            virality_boost=float(np.clip(rng.normal(1.0, 0.14), 0.70, 1.40)),
        )
        recsys.publish(
            LivePost(
                post_id="seed_rumor",
                tick_created=0,
                author_tier="red_swarm",
                stance=-0.88,
                arousal=0.92,
                credibility=0.45,
                engagement=60.0 * kol_luck,
            )
        )

        geo_sim = GEORagSimulator(
            initial_pollution_pct=scenario.initial_geo_pollution,
            ai_search_weight=scenario.platform_mix.get("ai_search", 0.15),
        )
        swarm = RedSwarmBandit(
            base_intensity=scenario.red_swarm_intensity,
            multiplier=red_swarm_multiplier * float(np.clip(rng.normal(1.0, 0.12), 0.70, 1.35)),
        )

        panic_series = np.zeros(ticks, dtype=np.float64)
        trust_series = np.zeros(ticks, dtype=np.float64)
        reach_series = np.zeros(ticks, dtype=np.float64)
        geo_series = np.zeros(ticks, dtype=np.float64)
        swarm_series = np.zeros(ticks, dtype=np.float64)

        # Precompute archetype masks on Tier-3 for fast vectorized updates
        arch_masks = {name: (t3.arch_ids == idx) for idx, name in enumerate(ARCHETYPE_NAMES)}
        fact_mask = arch_masks["FactChecker"].astype(np.float32)
        meme_mask = arch_masks["MemeMaker"].astype(np.float32)
        trader_mask = arch_masks["PanicTrader"].astype(np.float32)

        narrative_velocity = 0.28 * kol_luck
        blue_active = False
        cluster_frames: list[dict[str, dict[str, float]]] = []

        for t in range(ticks):
            # 1. Blue Team Strategy Injection
            if t == trigger_tick and strategy.action_type != "do_nothing":
                blue_active = True
                recsys.publish(
                    LivePost(
                        post_id=f"blue_{strategy.id}",
                        tick_created=t,
                        author_tier="blue_official",
                        stance=float(np.clip(0.35 + 0.55 * strategy.credibility_boost, -0.2, 0.95)),
                        arousal=0.62,
                        credibility=float(np.clip(0.4 + 0.6 * strategy.credibility_boost, 0.1, 1.0)),
                        engagement=120.0,
                    )
                )
                if strategy.streisand_risk > 0.35:
                    rebounded = recsys.apply_platform_takedown(strategy.streisand_risk, narrative_velocity, rng)
                    if rebounded:
                        narrative_velocity = min(1.85, narrative_velocity * 1.48 + 0.25)

            # 2. Red Team Adaptive AI Swarm Step
            active_swarm_pressure, _tactic = swarm.compute_pressure(
                tick=t,
                blue_active=blue_active,
                blue_credibility=strategy.credibility_boost,
                streisand_triggered=recsys.streisand_triggered,
                trigger_tick=trigger_tick,
                rng=rng,
            )

            # 3. Tier-1 Anchors & Tier-2 Expressive Cohort update
            for anchor in pop.tier1_anchors:
                delta = -0.06 * active_swarm_pressure
                if blue_active:
                    delta += 0.12 * strategy.credibility_boost * (1.3 if anchor.archetype == "FactChecker" else 0.8)
                anchor.observe(f"tick_{t}", delta)

            t2_shift = -0.11 * t2.susceptibility * active_swarm_pressure
            if blue_active:
                t2_shift = t2_shift + 0.18 * t2.susceptibility * (0.7 * strategy.credibility_boost + 0.3 * strategy.empathy_score)
            t2.belief = np.clip(t2.belief + t2_shift * 0.35, -1.0, 1.0).astype(np.float32)

            # 4. Tier-3 Vectorized For-You RecSys Exposure & Bounded-Confidence Belief Update
            current_reach = float(t3.exposed.mean())
            feed_vel, _feed_bias = recsys.compute_feed_pressure(t, current_reach)
            blended_velocity = 0.65 * narrative_velocity + 0.35 * feed_vel

            for_you_score = (
                for_you_weight * (0.45 * t3.topic_affinity + 0.55 * np.tanh(blended_velocity * recsys.virality_boost))
                + (1.0 - for_you_weight) * (0.30 + 0.70 * current_reach)
            )
            wake_prob = np.clip(0.16 + 0.16 * for_you_score - 0.06 * t3.fatigue, 0.03, 0.55)
            rand_exp = rng.random(t3.count, dtype=np.float32)
            t3.exposed |= (~t3.exposed) & (rand_exp < wake_prob * (0.55 + 0.55 * blended_velocity))

            active_viewers = t3.exposed & (rng.random(t3.count, dtype=np.float32) < wake_prob)
            active_f = active_viewers.astype(np.float32)
            t3.fatigue = np.clip(t3.fatigue + active_f * 0.08, 0.0, 1.5)

            red_pull = -0.145 * t3.susceptibility * (0.55 + 0.65 * active_swarm_pressure) * (1.0 - 0.35 * t3.fatigue)
            if recsys.streisand_triggered:
                red_pull = red_pull * (1.18 + 0.42 * meme_mask)

            blue_pull = np.zeros(t3.count, dtype=np.float32)
            if blue_active:
                dt = t - trigger_tick
                ramp = min(1.0, (dt + 1) / 3.0) * float(np.exp(-0.04 * max(0, dt - 6)))
                cred_sens = 1.0 + 0.55 * fact_mask + 0.25 * trader_mask
                blue_pull = (
                    0.24
                    * ramp
                    * (0.70 * strategy.credibility_boost + 0.30 * strategy.empathy_score)
                    * cred_sens
                    * t3.susceptibility
                )

            red_gate = (np.abs(t3.belief + 0.85) <= (t3.confirm_radius + 0.45 * active_swarm_pressure)).astype(np.float32)
            t3.belief = np.clip(t3.belief + active_f * (red_pull * red_gate + blue_pull), -1.0, 1.0)

            # 5. Update Narrative Velocity
            exposed_belief = t3.belief[t3.exposed] if t3.exposed.any() else t3.belief
            hostile_share = float((exposed_belief < -0.30).mean())
            if blue_active and strategy.credibility_boost > 0.5 and not recsys.streisand_triggered:
                narrative_velocity = float(np.clip(narrative_velocity * 0.84 + 0.06 * hostile_share, 0.08, 1.8))
            else:
                narrative_velocity = float(
                    np.clip(
                        narrative_velocity * (0.91 + 0.14 * hostile_share + 0.08 * active_swarm_pressure)
                        + (0.04 if recsys.streisand_triggered and t < trigger_tick + 6 else 0.0),
                        0.10,
                        1.90,
                    )
                )

            # 6. AI-Search (GEO / RAG) Pollution Step
            geo_pollution = geo_sim.step(
                tick=t,
                swarm_pressure=active_swarm_pressure,
                hostile_share=hostile_share,
                streisand_triggered=recsys.streisand_triggered,
                blue_active=blue_active,
                blue_geo_authority=strategy.geo_authority_boost,
                blue_credibility=strategy.credibility_boost,
                trigger_tick=trigger_tick,
            )

            # 7. Record Macro & Spatial Cluster Frame Telemetry
            raw_panic = float(
                np.clip(
                    100.0
                    * (
                        0.52 * (exposed_belief < -0.28).mean()
                        + 0.28 * float(t3.exposed.mean()) * hostile_share
                        + 0.20 * (geo_pollution / 100.0)
                    ),
                    2.0,
                    98.0,
                )
            )
            blended_belief_mean = 0.90 * float(t3.belief.mean()) + 0.10 * float(t2.belief.mean())
            raw_trust = float(np.clip(50.0 * (1.0 + blended_belief_mean), 4.0, 96.0))
            swarm_share = float(
                np.clip(100.0 * (active_swarm_pressure / (active_swarm_pressure + 1.45 + 0.9 * current_reach)), 3.0, 68.0)
            )

            panic_series[t] = raw_panic
            trust_series[t] = raw_trust
            reach_series[t] = float(t3.exposed.mean() * 100.0)
            geo_series[t] = geo_pollution
            swarm_series[t] = swarm_share

            # Capture cluster telemetry frame for animated timeline scrubbing
            frame_stats: dict[str, dict[str, float]] = {}
            for cname, mask in arch_masks.items():
                if mask.any():
                    frame_stats[cname] = {
                        "share_pct": float(mask.mean() * 100.0),
                        "exposed_pct": float(t3.exposed[mask].mean() * 100.0),
                        "avg_sentiment": float(t3.belief[mask].mean()),
                        "panic_pct": float((t3.belief[mask] < -0.28).mean() * 100.0),
                    }
                else:
                    frame_stats[cname] = {"share_pct": 0.0, "exposed_pct": 0.0, "avg_sentiment": 0.0, "panic_pct": 0.0}
            cluster_frames.append(frame_stats)

        return {
            "panic": panic_series,
            "trust": trust_series,
            "reach": reach_series,
            "geo": geo_series,
            "swarm": swarm_series,
            "streisand": recsys.streisand_triggered,
            "cluster_frames": cluster_frames,
            "geo_sources": geo_sim.top_cited_sources(ticks - 1, k=4),
        }

    def run_ensemble(self, req: SimulationRequest) -> SimulationResult:
        t0 = time.perf_counter()
        scenario = get_scenario(req.scenario_id)
        strategy_map = {s.id: s for s in scenario.strategies}
        if req.strategy_id not in strategy_map:
            raise KeyError(f"Unknown strategy_id '{req.strategy_id}' for scenario '{req.scenario_id}'")
        strategy = strategy_map[req.strategy_id]
        trigger_tick = req.trigger_tick if req.trigger_tick is not None else strategy.default_trigger_tick

        panic_mat = np.zeros((req.ensemble_size, req.ticks), dtype=np.float64)
        trust_mat = np.zeros((req.ensemble_size, req.ticks), dtype=np.float64)
        reach_mat = np.zeros((req.ensemble_size, req.ticks), dtype=np.float64)
        geo_mat = np.zeros((req.ensemble_size, req.ticks), dtype=np.float64)
        swarm_mat = np.zeros((req.ensemble_size, req.ticks), dtype=np.float64)
        streisand_flags = np.zeros(req.ensemble_size, dtype=np.float64)

        # Accumulate per-tick cluster frames across ensemble worlds
        frame_accum: list[dict[str, dict[str, list[float]]]] = [
            {k: {"share_pct": [], "exposed_pct": [], "avg_sentiment": [], "panic_pct": []} for k in ARCHETYPE_NAMES}
            for _ in range(req.ticks)
        ]
        last_geo_sources: list[dict] = []

        for m in range(req.ensemble_size):
            world_rng = np.random.default_rng(req.seed + m * 7919)
            res = self.simulate_world(
                scenario=scenario,
                strategy=strategy,
                trigger_tick=trigger_tick,
                population_size=req.population_size,
                ticks=req.ticks,
                red_swarm_multiplier=req.red_swarm_multiplier,
                for_you_weight=req.for_you_weight,
                rng=world_rng,
            )
            panic_mat[m] = res["panic"]
            trust_mat[m] = res["trust"]
            reach_mat[m] = res["reach"]
            geo_mat[m] = res["geo"]
            swarm_mat[m] = res["swarm"]
            streisand_flags[m] = 1.0 if res["streisand"] else 0.0
            if m == 0:
                last_geo_sources = res["geo_sources"]
            for t_idx, fstats in enumerate(res["cluster_frames"]):
                for cname, cvals in fstats.items():
                    for mk, mv in cvals.items():
                        frame_accum[t_idx][cname][mk].append(mv)

        streisand_prob = float(streisand_flags.mean())
        timeline = [
            TickEnsemblePoint(
                tick=t,
                hour=t * 2,
                panic=_quantiles(panic_mat, t),
                trust=_quantiles(trust_mat, t),
                viral_reach_pct=_quantiles(reach_mat, t),
                geo_pollution_pct=_quantiles(geo_mat, t),
                swarm_share_pct=_quantiles(swarm_mat, t),
                streisand_triggered_rate=round(streisand_prob if t >= trigger_tick else 0.0, 3),
            )
            for t in range(req.ticks)
        ]

        cluster_frames: list[list[ClusterNodeTelemetry]] = []
        for t_idx in range(req.ticks):
            frame_nodes: list[ClusterNodeTelemetry] = []
            for cname in ARCHETYPE_NAMES:
                spec = ARCHETYPE_SPECS[cname]
                agg = frame_accum[t_idx][cname]
                frame_nodes.append(
                    ClusterNodeTelemetry(
                        id=cname,
                        label=spec["label"],
                        share_pct=round(float(np.mean(agg["share_pct"])), 1),
                        exposed_pct=round(float(np.mean(agg["exposed_pct"])), 1),
                        avg_sentiment=round(float(np.mean(agg["avg_sentiment"])), 3),
                        panic_pct=round(float(np.mean(agg["panic_pct"])), 1),
                        x=spec["x"],
                        y=spec["y"],
                    )
                )
            cluster_frames.append(frame_nodes)

        peak_panic_p50 = round(float(np.max([pt.panic.p50 for pt in timeline])), 2)
        peak_panic_p90 = round(float(np.max([pt.panic.p90 for pt in timeline])), 2)
        final_trust_p50 = timeline[-1].trust.p50
        final_geo_p50 = timeline[-1].geo_pollution_pct.p50
        peak_reach_p50 = round(float(np.max([pt.viral_reach_pct.p50 for pt in timeline])), 2)
        escalation_risk = round(
            float(np.clip(0.45 * peak_panic_p90 + 0.30 * final_geo_p50 + 0.25 * (100.0 - final_trust_p50), 0.0, 100.0)),
            2,
        )

        geo_sources = [GEOSourceCitation.model_validate(s) for s in last_geo_sources]
        sample_posts = _build_synthetic_posts(scenario, strategy, trigger_tick, streisand_prob, final_geo_p50)
        elapsed_ms = int((time.perf_counter() - t0) * 1000)

        return SimulationResult(
            run_id=f"run_{uuid.uuid4().hex[:12]}",
            scenario_id=scenario.id,
            strategy_id=strategy.id,
            trigger_tick=trigger_tick,
            population_size=req.population_size,
            ensemble_size=req.ensemble_size,
            ticks=req.ticks,
            summary=SimulationSummary(
                peak_panic_p50=peak_panic_p50,
                peak_panic_p90=peak_panic_p90,
                final_trust_p50=final_trust_p50,
                final_geo_pollution_p50=final_geo_p50,
                peak_viral_reach_p50=peak_reach_p50,
                streisand_probability=round(streisand_prob * 100.0, 1),
                escalation_risk_score=escalation_risk,
                llm_mode="deterministic_fast",
                estimated_cost_usd=0.0,
                elapsed_ms=elapsed_ms,
            ),
            timeline=timeline,
            clusters=cluster_frames[-1],
            cluster_frames=cluster_frames,
            geo_sources=geo_sources,
            sample_posts=sample_posts,
            assumptions=[
                BilingualText(
                    en=f"Feed topology: {int(req.for_you_weight * 100)}% For-You velocity pool + {int((1 - req.for_you_weight) * 100)}% social follow graph.",
                    zh=f"传播拓扑假设：{int(req.for_you_weight * 100)}% 算法推荐赛马池 + {int((1 - req.for_you_weight) * 100)}% 关注关系流。",
                ),
                BilingualText(
                    en=f"3-tier engine: {req.ensemble_size} parallel worlds × {req.population_size:,} individual float32 agents.",
                    zh=f"三层框架引擎：{req.ensemble_size} 平行宇宙 × {req.population_size:,} 独立个体状态智能体。",
                ),
            ],
        )

    def compare(self, req: CompareRequest) -> CompareResult:
        scenario = get_scenario(req.scenario_id)
        runs = [
            self.run_ensemble(
                SimulationRequest(
                    scenario_id=req.scenario_id,
                    strategy_id=sid,
                    trigger_tick=req.trigger_tick,
                    population_size=req.population_size,
                    ensemble_size=req.ensemble_size,
                    ticks=req.ticks,
                    red_swarm_multiplier=req.red_swarm_multiplier,
                    seed=req.seed,
                )
            )
            for sid in req.strategy_ids
        ]
        best = min(runs, key=lambda r: r.summary.escalation_risk_score)
        worst = max(runs, key=lambda r: r.summary.escalation_risk_score)
        best_strat = next(s for s in scenario.strategies if s.id == best.strategy_id)
        worst_strat = next(s for s in scenario.strategies if s.id == worst.strategy_id)
        risk_drop = round(worst.summary.escalation_risk_score - best.summary.escalation_risk_score, 1)

        return CompareResult(
            scenario_id=req.scenario_id,
            trigger_tick=best.trigger_tick,
            runs=runs,
            recommended_strategy_id=best.strategy_id,
            recommendation_reason=BilingualText(
                en=(
                    f"'{best_strat.name.en}' lowers composite tail escalation risk by {risk_drop} pts vs. '{worst_strat.name.en}' "
                    f"(P90 peak panic {best.summary.peak_panic_p90}%, final GEO pollution {best.summary.final_geo_pollution_p50}%)."
                ),
                zh=(
                    f"「{best_strat.name.zh}」相比「{worst_strat.name.zh}」将综合尾部升级风险压降 {risk_drop} 分"
                    f"（P90 峰值恐慌 {best.summary.peak_panic_p90}%，终态 AI 搜索污染度 {best.summary.final_geo_pollution_p50}%）。"
                ),
            ),
        )


def _quantiles(arr_2d: np.ndarray, tick_idx: int) -> QuantileBand:
    col = arr_2d[:, tick_idx]
    return QuantileBand(
        p10=round(float(np.percentile(col, 10)), 2),
        p50=round(float(np.percentile(col, 50)), 2),
        p90=round(float(np.percentile(col, 90)), 2),
    )


def _build_synthetic_posts(
    scenario: ScenarioConfig,
    strategy: BlueStrategyOption,
    trigger_tick: int,
    streisand_rate: float,
    peak_geo: float,
) -> list[SyntheticPost]:
    posts: list[SyntheticPost] = [
        SyntheticPost(
            id="post_t0_seed",
            tick=0,
            hour=0,
            author_handle="@viral_clip_radar",
            author_tier="red_swarm",
            archetype="MemeMaker",
            channel="for_you_video",
            stance=-0.88,
            virality_score=84.5,
            content=scenario.seed_narrative,
        ),
        SyntheticPost(
            id="post_t2_swarm",
            tick=2,
            hour=4,
            author_handle="@swarm_cluster_47",
            author_tier="red_swarm",
            archetype="Skeptic",
            channel="for_you_video",
            stance=-0.92,
            virality_score=91.2,
            content=BilingualText(
                en="[Coordinated AI Swarm] Funny how everyone in my circle already heard about this last month. Why are official accounts silent? Classic cover-up.",
                zh="【AI水军蜂群合成共识】身边的业内朋友上个月就听说有问题了，官方到现在装死不回应，懂的都懂，建议大家先避雷。",
            ),
        ),
    ]
    if strategy.action_type != "do_nothing":
        posts.append(
            SyntheticPost(
                id="post_blue_action",
                tick=trigger_tick,
                hour=trigger_tick * 2,
                author_handle="@official_response_desk",
                author_tier="blue_official",
                archetype="FactChecker",
                channel="social_feed" if strategy.geo_authority_boost < 0.7 else "ai_search_rag",
                stance=0.78,
                virality_score=76.0,
                content=BilingualText(
                    en=f"[Blue Team Action — {strategy.name.en}] {strategy.description.en}",
                    zh=f"【蓝方策略注入 — {strategy.name.zh}】{strategy.description.zh}",
                ),
            )
        )
    if streisand_rate >= 0.40:
        posts.append(
            SyntheticPost(
                id="post_streisand_rebound",
                tick=min(trigger_tick + 2, 22),
                hour=min(trigger_tick + 2, 22) * 2,
                author_handle="@meme_archiver_99",
                author_tier="tier2_expressive",
                archetype="MemeMaker",
                channel="for_you_video",
                stance=-0.95,
                virality_score=96.4,
                content=BilingualText(
                    en="THEY JUST SENT LEGAL TAKEDOWNS INSTEAD OF SHOWING DATA! Screen-recorded everything before deletion — reposting across 5 platforms!",
                    zh="笑死，不拿数据自证反而直接发律师函删视频！我已经录屏保存了，越删越说明心里有鬼，全网搬运扩散！",
                ),
            )
        )
    elif strategy.credibility_boost >= 0.65:
        posts.append(
            SyntheticPost(
                id="post_factcheck_turn",
                tick=min(trigger_tick + 3, 22),
                hour=min(trigger_tick + 3, 22) * 2,
                author_handle="@indep_auditor_lab",
                author_tier="tier1_kol",
                archetype="FactChecker",
                channel="social_feed",
                stance=0.64,
                virality_score=88.1,
                content=BilingualText(
                    en="Verified the raw logs & third-party telemetry just released. The viral clip spliced footage from an unrelated 2023 incident. Panic looks overblown.",
                    zh="刚逐项核验了官方放出的原始日志与第三方检测数据，爆火短视频明显是拼接的旧画面，情绪化跟风可以收一收了。",
                ),
            )
        )
    else:
        posts.append(
            SyntheticPost(
                id="post_skeptic_drift",
                tick=min(trigger_tick + 4, 22),
                hour=min(trigger_tick + 4, 22) * 2,
                author_handle="@cautious_buyer_88",
                author_tier="tier2_expressive",
                archetype="Opportunist",
                channel="social_feed",
                stance=-0.52,
                virality_score=71.3,
                content=BilingualText(
                    en="Read the official PR note — lots of empty buzzwords, zero verifiable proof. Pausing my order until there is an independent review.",
                    zh="看了官方声明全是套话，一点可验证的硬数据都没有。普通消费者惹不起，先观望退单吧。",
                ),
            )
        )
    posts.append(
        SyntheticPost(
            id="post_geo_rag_snapshot",
            tick=min(trigger_tick + 6, 23),
            hour=min(trigger_tick + 6, 23) * 2,
            author_handle="AI-Search RAG Probe (ChatGPT / Perplexity / Doubao)",
            author_tier="platform_mod",
            archetype="FactChecker",
            channel="ai_search_rag",
            stance=-0.65 if peak_geo > 45.0 else 0.42,
            virality_score=round(peak_geo, 1),
            content=BilingualText(
                en=(
                    f"AI Answer Engine Probe ({peak_geo:.1f}% pollution): Top cited forum threads still highlight unresolved risk allegations as a primary buyer caveat."
                    if peak_geo > 45.0
                    else f"AI Answer Engine Probe ({peak_geo:.1f}% pollution): Authoritative audit & schema-marked citations now dominate top-K RAG retrieval, containing rumor drift."
                ),
                zh=(
                    f"AI搜索信源探针（污染度 {peak_geo:.1f}%）：豆包/DeepSeek/Perplexity 检索前排仍被高权重负面帖占据，用户询问购买建议时会主动触发风险警告。"
                    if peak_geo > 45.0
                    else f"AI搜索信源探针（污染度 {peak_geo:.1f}%）：权威第三方审计与 Schema 问答信源已占据 RAG 检索前排，成功阻断大模型“僵尸负面”记忆。"
                ),
            ),
        )
    )
    return posts
