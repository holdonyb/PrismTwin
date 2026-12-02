"""WindTunnelEngine: High-performance multi-threaded 10k-100k+ Monte Carlo Ensemble Orchestrator."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import os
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

_NUM_ARCH = len(ARCHETYPE_NAMES)
_MAX_WORKERS = min(8, max(2, os.cpu_count() or 4))


class WindTunnelEngine:
    """
    Ultra-fast modular multi-agent orchestrator:
    - Single-pass np.bincount cluster telemetry (eliminates 18x boolean mask scans per tick)
    - In-place float32 vectorized Tier-3 dynamics (GIL-releasing SIMD)
    - Multi-threaded ThreadPoolExecutor across Monte Carlo ensemble worlds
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
        n3 = t3.count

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

        # Precompute archetype counts once + lightweight float32 sensitivity vectors
        arch_ids = t3.arch_ids
        arch_counts = np.bincount(arch_ids, minlength=_NUM_ARCH).astype(np.float64)
        arch_shares = (arch_counts / max(n3, 1)) * 100.0
        safe_counts = np.maximum(arch_counts, 1.0)

        fact_idx = ARCHETYPE_NAMES.index("FactChecker")
        meme_idx = ARCHETYPE_NAMES.index("MemeMaker")
        trader_idx = ARCHETYPE_NAMES.index("PanicTrader")

        cred_sens = np.ones(n3, dtype=np.float32)
        cred_sens[arch_ids == fact_idx] = 1.55
        cred_sens[arch_ids == trader_idx] = 1.25
        meme_boost = np.full(n3, 1.18, dtype=np.float32)
        meme_boost[arch_ids == meme_idx] = 1.60

        # Agent-coupled per-archetype impulse vector injected from Tier-1 LLM Council
        agent_arch_impulse = np.zeros(n3, dtype=np.float32)
        if strategy.archetype_impulses:
            for a_idx, a_name in enumerate(ARCHETYPE_NAMES):
                imp_val = float(strategy.archetype_impulses.get(a_name, 0.0))
                if abs(imp_val) > 1e-4:
                    agent_arch_impulse[arch_ids == a_idx] = np.float32(imp_val)

        # Pre-allocate reusable float32 scratch buffers to minimize GC pressure at 100k scale
        wake_prob = np.empty(n3, dtype=np.float32)
        rand_buf = np.empty(n3, dtype=np.float32)
        delta_buf = np.empty(n3, dtype=np.float32)

        narrative_velocity = 0.28 * kol_luck
        blue_active = False
        fy_w = np.float32(for_you_weight)
        sg_w = np.float32(1.0 - for_you_weight)
        aff_term = np.float32(0.45) * t3.topic_affinity

        # Compact 3D numeric array for cluster telemetry: (ticks, _NUM_ARCH, 3) -> [exposed_pct, avg_sent, panic_pct]
        cluster_mat = np.zeros((ticks, _NUM_ARCH, 3), dtype=np.float64)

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
            np.clip(t2.belief + t2_shift * 0.35, -1.0, 1.0, out=t2.belief)

            # 4. Tier-3 Vectorized For-You RecSys Exposure & Bounded-Confidence Update (in-place SIMD)
            current_reach = float(t3.exposed.mean())
            feed_vel, _feed_bias = recsys.compute_feed_pressure(t, current_reach)
            blended_velocity = 0.65 * narrative_velocity + 0.35 * feed_vel

            vel_scalar = np.float32(0.55 * np.tanh(blended_velocity * recsys.virality_boost))
            sg_scalar = np.float32(sg_w * (0.30 + 0.70 * current_reach))
            # wake_prob = clip(0.16 + 0.16 * (fy_w * (aff_term + vel_scalar) + sg_scalar) - 0.06 * fatigue, 0.03, 0.55)
            np.add(aff_term, vel_scalar, out=wake_prob)
            wake_prob *= fy_w
            wake_prob += sg_scalar
            wake_prob *= np.float32(0.16)
            wake_prob += np.float32(0.16)
            wake_prob -= np.float32(0.06) * t3.fatigue
            np.clip(wake_prob, 0.03, 0.55, out=wake_prob)

            rng.random(n3, dtype=np.float32, out=rand_buf)
            exp_thresh = np.float32(0.55 + 0.55 * blended_velocity)
            t3.exposed |= (~t3.exposed) & (rand_buf < wake_prob * exp_thresh)

            rng.random(n3, dtype=np.float32, out=rand_buf)
            active_viewers = t3.exposed & (rand_buf < wake_prob)
            t3.fatigue[active_viewers] = np.minimum(t3.fatigue[active_viewers] + np.float32(0.08), np.float32(1.5))

            # Compute belief delta only in-place
            red_coeff = np.float32(-0.145 * (0.55 + 0.65 * active_swarm_pressure))
            np.multiply(t3.susceptibility, red_coeff, out=delta_buf)
            delta_buf *= np.float32(1.0) - np.float32(0.35) * t3.fatigue
            if recsys.streisand_triggered:
                delta_buf *= meme_boost

            # Bounded-confidence gate
            gate_thresh = np.float32(0.45 * active_swarm_pressure)
            red_gate = np.abs(t3.belief + np.float32(0.85)) <= (t3.confirm_radius + gate_thresh)
            delta_buf *= red_gate

            if blue_active:
                dt = t - trigger_tick
                ramp = min(1.0, (dt + 1) / 3.0) * float(np.exp(-0.04 * max(0, dt - 6)))
                blue_coeff = np.float32(0.24 * ramp * (0.70 * strategy.credibility_boost + 0.30 * strategy.empathy_score))
                delta_buf += blue_coeff * cred_sens * t3.susceptibility
                if strategy.archetype_impulses:
                    # Direct heterogeneous belief pull from each archetype's Tier-1 LLM Agent debate outcome
                    delta_buf += np.float32(0.20 * ramp) * agent_arch_impulse * t3.susceptibility

            t3.belief[active_viewers] = np.clip(t3.belief[active_viewers] + delta_buf[active_viewers], -1.0, 1.0)

            # 5. Update Narrative Velocity
            exposed_count = int(t3.exposed.sum())
            if exposed_count > 0:
                hostile_mask = t3.belief < np.float32(-0.30)
                hostile_share = float((hostile_mask & t3.exposed).sum() / exposed_count)
                panic_exposed = float(((t3.belief < np.float32(-0.28)) & t3.exposed).sum() / exposed_count)
            else:
                hostile_share = 0.2
                panic_exposed = 0.2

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

            # 7. Record Macro & Single-Pass bincount Cluster Telemetry (3 scans instead of 18!)
            reach_frac = exposed_count / max(n3, 1)
            raw_panic = float(
                np.clip(
                    100.0 * (0.52 * panic_exposed + 0.28 * reach_frac * hostile_share + 0.20 * (geo_pollution / 100.0)),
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
            reach_series[t] = reach_frac * 100.0
            geo_series[t] = geo_pollution
            swarm_series[t] = swarm_share

            exp_sums = np.bincount(arch_ids, weights=t3.exposed, minlength=_NUM_ARCH)
            sent_sums = np.bincount(arch_ids, weights=t3.belief, minlength=_NUM_ARCH)
            panic_sums = np.bincount(arch_ids, weights=(t3.belief < np.float32(-0.28)), minlength=_NUM_ARCH)
            cluster_mat[t, :, 0] = (exp_sums / safe_counts) * 100.0
            cluster_mat[t, :, 1] = sent_sums / safe_counts
            cluster_mat[t, :, 2] = (panic_sums / safe_counts) * 100.0

        return {
            "panic": panic_series,
            "trust": trust_series,
            "reach": reach_series,
            "geo": geo_series,
            "swarm": swarm_series,
            "streisand": recsys.streisand_triggered,
            "arch_shares": arch_shares,
            "cluster_mat": cluster_mat,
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

        def _run_one(m: int) -> dict:
            world_rng = np.random.default_rng(req.seed + m * 7919)
            return self.simulate_world(
                scenario=scenario,
                strategy=strategy,
                trigger_tick=trigger_tick,
                population_size=req.population_size,
                ticks=req.ticks,
                red_swarm_multiplier=req.red_swarm_multiplier,
                for_you_weight=req.for_you_weight,
                rng=world_rng,
            )

        # Parallelize across CPU cores (NumPy releases GIL during vectorized float32 ops)
        if req.ensemble_size >= 4 and req.population_size >= 5_000:
            with ThreadPoolExecutor(max_workers=min(_MAX_WORKERS, req.ensemble_size)) as pool:
                world_results = list(pool.map(_run_one, range(req.ensemble_size)))
        else:
            world_results = [_run_one(m) for m in range(req.ensemble_size)]

        panic_mat = np.stack([r["panic"] for r in world_results], axis=0)
        trust_mat = np.stack([r["trust"] for r in world_results], axis=0)
        reach_mat = np.stack([r["reach"] for r in world_results], axis=0)
        geo_mat = np.stack([r["geo"] for r in world_results], axis=0)
        swarm_mat = np.stack([r["swarm"] for r in world_results], axis=0)
        streisand_prob = float(np.mean([1.0 if r["streisand"] else 0.0 for r in world_results]))

        mean_shares = np.mean(np.stack([r["arch_shares"] for r in world_results], axis=0), axis=0)
        mean_clusters = np.mean(np.stack([r["cluster_mat"] for r in world_results], axis=0), axis=0)
        last_geo_sources = world_results[0]["geo_sources"]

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
            frame_nodes = [
                ClusterNodeTelemetry(
                    id=cname,
                    label=ARCHETYPE_SPECS[cname]["label"],
                    share_pct=round(float(mean_shares[c_idx]), 1),
                    exposed_pct=round(float(mean_clusters[t_idx, c_idx, 0]), 1),
                    avg_sentiment=round(float(mean_clusters[t_idx, c_idx, 1]), 3),
                    panic_pct=round(float(mean_clusters[t_idx, c_idx, 2]), 1),
                    x=ARCHETYPE_SPECS[cname]["x"],
                    y=ARCHETYPE_SPECS[cname]["y"],
                )
                for c_idx, cname in enumerate(ARCHETYPE_NAMES)
            ]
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
                    en=f"3-tier SIMD engine: {req.ensemble_size} parallel worlds × {req.population_size:,} individual float32 agents.",
                    zh=f"三层并行 SIMD 引擎：{req.ensemble_size} 平行宇宙 × {req.population_size:,} 独立个体状态智能体。",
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
    p10, p50, p90 = np.percentile(col, [10, 50, 90])
    return QuantileBand(
        p10=round(float(p10), 2),
        p50=round(float(p50), 2),
        p90=round(float(p90), 2),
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
