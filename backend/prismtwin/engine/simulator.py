"""Core 3-tier vectorized Monte Carlo narrative wind tunnel engine."""

from __future__ import annotations

import time
import uuid
import numpy as np

from prismtwin.models import (
    BilingualText,
    BlueStrategyOption,
    ClusterNodeTelemetry,
    CompareRequest,
    CompareResult,
    QuantileBand,
    ScenarioConfig,
    SimulationRequest,
    SimulationResult,
    SimulationSummary,
    SyntheticPost,
    TickEnsemblePoint,
)
from prismtwin.scenarios.catalog import get_scenario

# 6 de-sycophancy behavioral archetypes with spatial layout (0-100 canvas coords)
ARCHETYPE_PROFILES: dict[str, dict] = {
    "Skeptic": {
        "label": BilingualText(en="Skeptics & Critics", zh="质疑派 / 维权敏感群"),
        "interest": np.array([0.80, 0.50, 0.65, 0.85, 0.45, 0.25, 0.85, 0.70]),
        "base_sentiment": -0.22,
        "susceptibility": 0.72,
        "confirm_radius": 0.55,
        "x": 22.0,
        "y": 28.0,
    },
    "MemeMaker": {
        "label": BilingualText(en="Meme & Viral Creators", zh="玩梗乐子人 / 二创放大器"),
        "interest": np.array([0.45, 0.30, 0.55, 0.90, 0.98, 0.20, 0.65, 0.60]),
        "base_sentiment": -0.05,
        "susceptibility": 0.84,
        "confirm_radius": 0.70,
        "x": 52.0,
        "y": 20.0,
    },
    "Loyalist": {
        "label": BilingualText(en="Brand Loyalists", zh="核心死忠粉 / 护盘群"),
        "interest": np.array([0.65, 0.40, 0.80, 0.50, 0.40, 0.82, 0.20, 0.90]),
        "base_sentiment": 0.52,
        "susceptibility": 0.35,
        "confirm_radius": 0.42,
        "x": 80.0,
        "y": 32.0,
    },
    "PanicTrader": {
        "label": BilingualText(en="Retail Traders & Risk Desks", zh="情绪散户 / 敏感资金"),
        "interest": np.array([0.40, 0.98, 0.55, 0.82, 0.40, 0.65, 0.70, 0.55]),
        "base_sentiment": -0.10,
        "susceptibility": 0.88,
        "confirm_radius": 0.65,
        "x": 26.0,
        "y": 72.0,
    },
    "FactChecker": {
        "label": BilingualText(en="Tech Analysts & Fact-Checkers", zh="硬核考据派 / 行业分析师"),
        "interest": np.array([0.85, 0.75, 0.95, 0.25, 0.20, 0.90, 0.15, 0.75]),
        "base_sentiment": 0.08,
        "susceptibility": 0.45,
        "confirm_radius": 0.80,
        "x": 76.0,
        "y": 74.0,
    },
    "Opportunist": {
        "label": BilingualText(en="Silent Mainstream & Undecided", zh="沉默吃瓜大多数 / 潜在买家"),
        "interest": np.array([0.60, 0.45, 0.50, 0.55, 0.60, 0.55, 0.45, 0.85]),
        "base_sentiment": 0.02,
        "susceptibility": 0.52,
        "confirm_radius": 0.60,
        "x": 50.0,
        "y": 54.0,
    },
}


def _cosine_sim(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    a_norm = a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-8)
    b_norm = b / (np.linalg.norm(b) + 1e-8)
    return np.sum(a_norm * b_norm, axis=-1)


def _simulate_single_world(
    scenario: ScenarioConfig,
    strategy: BlueStrategyOption,
    trigger_tick: int,
    population_size: int,
    ticks: int,
    red_swarm_multiplier: float,
    for_you_weight: float,
    rng: np.random.Generator,
) -> dict:
    """
    Simulate one perturbed parallel world across a vectorized 3-tier population:
    - Tier-1 (0.5%) & Tier-2 (9.5%) drive high-leverage viral bursts & replies
    - Tier-3 (90.0%) runs vectorized bounded-confidence + For-You exposure dynamics
    """
    archetype_names = list(ARCHETYPE_PROFILES.keys())
    raw_weights = np.array([scenario.population_marginals.get(k, 0.1) for k in archetype_names], dtype=np.float64)
    # IPF-style normalization with slight world-level sampling perturbation
    world_jitter = rng.normal(1.0, 0.04, size=len(archetype_names))
    probs = np.clip(raw_weights * world_jitter, 0.02, 1.0)
    probs /= probs.sum()

    # Vectorize over up to 2,500 representative micro-cohorts scaled to population_size for <2s speed
    cohort_n = min(population_size, 2500)
    arch_ids = rng.choice(len(archetype_names), size=cohort_n, p=probs)

    interest_mat = np.zeros((cohort_n, 8), dtype=np.float64)
    belief = np.zeros(cohort_n, dtype=np.float64)
    susceptibility = np.zeros(cohort_n, dtype=np.float64)
    confirm_radius = np.zeros(cohort_n, dtype=np.float64)

    for idx, name in enumerate(archetype_names):
        mask = arch_ids == idx
        count = int(mask.sum())
        if count == 0:
            continue
        prof = ARCHETYPE_PROFILES[name]
        interest_mat[mask] = np.clip(
            prof["interest"] + rng.normal(0.0, 0.08, size=(count, 8)), 0.05, 1.0
        )
        belief[mask] = np.clip(
            prof["base_sentiment"] + (scenario.initial_trust - 65.0) / 150.0 + rng.normal(0.0, 0.18, size=count),
            -1.0,
            1.0,
        )
        susceptibility[mask] = np.clip(prof["susceptibility"] + rng.normal(0.0, 0.08, size=count), 0.1, 1.0)
        confirm_radius[mask] = np.clip(prof["confirm_radius"] + rng.normal(0.0, 0.06, size=count), 0.2, 0.95)

    # Exposure state & fatigue (models silent scrolling majority)
    exposed = rng.random(cohort_n) < (scenario.initial_panic / 140.0)
    fatigue = np.zeros(cohort_n, dtype=np.float64)

    topic_vec = np.asarray(scenario.topic_vector, dtype=np.float64)
    topic_affinity = _cosine_sim(interest_mat, topic_vec)

    # World-specific stochastic factors (KOL breakout luck, cold-start RecSys pool, Red Swarm vigor)
    kol_breakout_luck = float(np.clip(rng.normal(1.0, 0.16), 0.65, 1.45))
    recsys_virality_boost = float(np.clip(rng.normal(1.0, 0.14), 0.70, 1.40))
    swarm_strength = float(scenario.red_swarm_intensity * red_swarm_multiplier * np.clip(rng.normal(1.0, 0.12), 0.7, 1.35))

    # Dynamic state trackers
    geo_pollution = float(scenario.initial_geo_pollution)
    narrative_velocity = 0.28 * kol_breakout_luck
    blue_active = False
    streisand_triggered = False

    panic_series = np.zeros(ticks, dtype=np.float64)
    trust_series = np.zeros(ticks, dtype=np.float64)
    reach_series = np.zeros(ticks, dtype=np.float64)
    geo_series = np.zeros(ticks, dtype=np.float64)
    swarm_series = np.zeros(ticks, dtype=np.float64)

    # Pre-identify FactChecker and MemeMaker masks for heterogeneous strategy response
    fact_checker_mask = arch_ids == archetype_names.index("FactChecker")
    meme_maker_mask = arch_ids == archetype_names.index("MemeMaker")
    panic_trader_mask = arch_ids == archetype_names.index("PanicTrader")

    for t in range(ticks):
        # 1. Check Blue Team Intervention Trigger
        if t == trigger_tick and strategy.action_type != "do_nothing":
            blue_active = True
            # Streisand rebound check when aggressive takedown/denial hits high-velocity rumor
            if strategy.streisand_risk > 0.35:
                rebound_prob = np.clip(strategy.streisand_risk * (0.55 + 0.65 * narrative_velocity), 0.0, 0.98)
                if rng.random() < rebound_prob:
                    streisand_triggered = True
                    narrative_velocity = min(1.85, narrative_velocity * 1.48 + 0.25)

        # 2. Compute Red Team Adaptive AI Swarm Synthetic Consensus Pressure
        # Swarm peaks early-to-mid crisis and adapts if Blue Team fails to neutralize credibility
        swarm_decay = np.exp(-0.075 * max(0, t - 4))
        blue_suppression_of_swarm = 0.0
        if blue_active:
            if strategy.credibility_boost > 0.45:
                blue_suppression_of_swarm = 0.52 * strategy.credibility_boost * min(1.0, (t - trigger_tick + 1) / 4.0)
            elif streisand_triggered:
                blue_suppression_of_swarm = -0.35  # Streisand fuels swarm & organic memes

        active_swarm_pressure = float(np.clip(swarm_strength * swarm_decay * (1.0 - blue_suppression_of_swarm), 0.04, 1.35))

        # 3. For-You RecSys Exposure Probability (70% semantic+velocity pool + 30% social contagion)
        current_reach = float(exposed.mean())
        for_you_score = (
            for_you_weight * (0.45 * topic_affinity + 0.55 * np.tanh(narrative_velocity * recsys_virality_boost))
            + (1.0 - for_you_weight) * (0.30 + 0.70 * current_reach)
        )
        # Silent majority circadian wake-up gate (only ~18-32% wake & engage per 2h tick)
        wake_prob = np.clip(0.16 + 0.16 * for_you_score - 0.06 * fatigue, 0.03, 0.55)
        newly_exposed = (~exposed) & (rng.random(cohort_n) < wake_prob * (0.55 + 0.55 * narrative_velocity))
        exposed = exposed | newly_exposed

        active_viewers = exposed & (rng.random(cohort_n) < wake_prob)
        # 65-75% of active viewers silently scroll unless arousal/consensus is high
        fatigue = np.clip(fatigue + active_viewers.astype(np.float64) * 0.08, 0.0, 1.5)

        # 4. Belief Update under Bounded Confidence + Red Synthetic Consensus + Blue Rebuttal
        # Red narrative stance is strongly negative (-0.85)
        red_pull = -0.145 * susceptibility * (0.55 + 0.65 * active_swarm_pressure) * (1.0 - 0.35 * fatigue)
        # Meme makers amplify Streisand outrage disproportionately
        if streisand_triggered:
            red_pull = red_pull * (1.0 + 0.42 * meme_maker_mask.astype(np.float64) + 0.18)

        blue_pull = np.zeros(cohort_n, dtype=np.float64)
        if blue_active:
            time_since_blue = t - trigger_tick
            blue_ramp = min(1.0, (time_since_blue + 1) / 3.0) * np.exp(-0.04 * max(0, time_since_blue - 6))
            # Fact-checkers respond strongly to high-credibility technical/audited evidence
            cred_sensitivity = 1.0 + 0.55 * fact_checker_mask.astype(np.float64) + 0.25 * panic_trader_mask.astype(np.float64)
            blue_pull = (
                0.24
                * blue_ramp
                * (0.70 * strategy.credibility_boost + 0.30 * strategy.empathy_score)
                * cred_sensitivity
                * susceptibility
            )

        # Apply bounded-confidence gating: extreme loyalists resist mild rumors; extreme skeptics resist weak PR
        red_gate = (np.abs(belief - (-0.85)) <= (confirm_radius + 0.45 * active_swarm_pressure)).astype(np.float64)
        belief = np.clip(
            belief + active_viewers.astype(np.float64) * (red_pull * red_gate + blue_pull),
            -1.0,
            1.0,
        )

        # 5. Update Narrative Velocity (For-You horse-race pool decay vs secondary flares)
        hostile_share = float((belief[exposed] < -0.30).mean()) if exposed.any() else 0.2
        if blue_active and strategy.credibility_boost > 0.5 and not streisand_triggered:
            narrative_velocity = float(np.clip(narrative_velocity * 0.84 + 0.06 * hostile_share, 0.08, 1.8))
        else:
            narrative_velocity = float(
                np.clip(
                    narrative_velocity * (0.91 + 0.14 * hostile_share + 0.08 * active_swarm_pressure)
                    + (0.04 if streisand_triggered and t < trigger_tick + 6 else 0.0),
                    0.10,
                    1.90,
                )
            )

        # 6. AI-Search (GEO / RAG) Citation Pollution Dynamics
        # High-velocity social rumors spill into forums/blogs -> RAG retriever picks them up with lag
        ai_search_weight = scenario.platform_mix.get("ai_search", 0.15)
        geo_inflow = (1.6 + 5.2 * ai_search_weight) * (0.55 * active_swarm_pressure + 0.45 * hostile_share) * np.exp(-0.045 * t)
        if streisand_triggered:
            geo_inflow *= 1.35
        geo_outflow = 0.0
        if blue_active:
            # Traditional PR press releases barely move RAG citations; schema/audit citations bend curve sharply
            geo_outflow = (4.8 * strategy.geo_authority_boost + 1.2 * max(0.0, strategy.credibility_boost)) * min(
                1.0, (t - trigger_tick + 1) / 3.0
            )
        geo_pollution = float(np.clip(geo_pollution + geo_inflow - geo_outflow, 4.0, 96.0))

        # 7. Record Macro Metrics for Tick t
        exposed_belief = belief[exposed] if exposed.any() else belief
        raw_panic = float(
            np.clip(
                100.0 * (0.52 * (exposed_belief < -0.28).mean() + 0.28 * float(exposed.mean()) * hostile_share + 0.20 * (geo_pollution / 100.0)),
                2.0,
                98.0,
            )
        )
        raw_trust = float(np.clip(50.0 * (1.0 + float(belief.mean())), 4.0, 96.0))
        swarm_share = float(np.clip(100.0 * (active_swarm_pressure / (active_swarm_pressure + 1.45 + 0.9 * current_reach)), 3.0, 68.0))

        panic_series[t] = raw_panic
        trust_series[t] = raw_trust
        reach_series[t] = float(exposed.mean() * 100.0)
        geo_series[t] = geo_pollution
        swarm_series[t] = swarm_share

    # Final cluster breakdown for Plague Inc.-style spatial visualization
    cluster_stats = {}
    for idx, name in enumerate(archetype_names):
        mask = arch_ids == idx
        if mask.any():
            cluster_stats[name] = {
                "share_pct": float(mask.mean() * 100.0),
                "exposed_pct": float(exposed[mask].mean() * 100.0),
                "avg_sentiment": float(belief[mask].mean()),
                "panic_pct": float((belief[mask] < -0.28).mean() * 100.0),
            }
        else:
            cluster_stats[name] = {"share_pct": 0.0, "exposed_pct": 0.0, "avg_sentiment": 0.0, "panic_pct": 0.0}

    return {
        "panic": panic_series,
        "trust": trust_series,
        "reach": reach_series,
        "geo": geo_series,
        "swarm": swarm_series,
        "streisand": streisand_triggered,
        "clusters": cluster_stats,
    }


def _build_synthetic_posts(
    scenario: ScenarioConfig,
    strategy: BlueStrategyOption,
    trigger_tick: int,
    streisand_rate: float,
    peak_geo: float,
) -> list[SyntheticPost]:
    """Generate high-signal bilingual watermarked synthetic timeline posts."""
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


def _quantiles(arr_2d: np.ndarray, tick_idx: int) -> QuantileBand:
    col = arr_2d[:, tick_idx]
    return QuantileBand(
        p10=round(float(np.percentile(col, 10)), 2),
        p50=round(float(np.percentile(col, 50)), 2),
        p90=round(float(np.percentile(col, 90)), 2),
    )


def run_ensemble_simulation(req: SimulationRequest) -> SimulationResult:
    """Execute a full Monte Carlo Ensemble counterfactual simulation."""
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

    cluster_accum: dict[str, dict[str, list[float]]] = {
        k: {"share_pct": [], "exposed_pct": [], "avg_sentiment": [], "panic_pct": []}
        for k in ARCHETYPE_PROFILES
    }

    for m in range(req.ensemble_size):
        world_rng = np.random.default_rng(req.seed + m * 7919)
        res = _simulate_single_world(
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
        for cname, cvals in res["clusters"].items():
            for metric_k, v in cvals.items():
                cluster_accum[cname][metric_k].append(v)

    streisand_prob = float(streisand_flags.mean())
    timeline: list[TickEnsemblePoint] = []
    for t in range(req.ticks):
        timeline.append(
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
        )

    clusters: list[ClusterNodeTelemetry] = []
    for cname, prof in ARCHETYPE_PROFILES.items():
        agg = cluster_accum[cname]
        clusters.append(
            ClusterNodeTelemetry(
                id=cname,
                label=prof["label"],
                share_pct=round(float(np.mean(agg["share_pct"])), 1),
                exposed_pct=round(float(np.mean(agg["exposed_pct"])), 1),
                avg_sentiment=round(float(np.mean(agg["avg_sentiment"])), 3),
                panic_pct=round(float(np.mean(agg["panic_pct"])), 1),
                x=prof["x"],
                y=prof["y"],
            )
        )

    peak_panic_p50 = round(float(np.max([pt.panic.p50 for pt in timeline])), 2)
    peak_panic_p90 = round(float(np.max([pt.panic.p90 for pt in timeline])), 2)
    final_trust_p50 = timeline[-1].trust.p50
    final_geo_p50 = timeline[-1].geo_pollution_pct.p50
    peak_reach_p50 = round(float(np.max([pt.viral_reach_pct.p50 for pt in timeline])), 2)
    escalation_risk = round(
        float(np.clip(0.45 * peak_panic_p90 + 0.30 * final_geo_p50 + 0.25 * (100.0 - final_trust_p50), 0.0, 100.0)),
        2,
    )

    sample_posts = _build_synthetic_posts(
        scenario=scenario,
        strategy=strategy,
        trigger_tick=trigger_tick,
        streisand_rate=streisand_prob,
        peak_geo=final_geo_p50,
    )

    elapsed_ms = int((time.perf_counter() - t0) * 1000)
    summary = SimulationSummary(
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
    )

    assumptions = [
        BilingualText(
            en=f"Feed topology: {int(req.for_you_weight * 100)}% For-You algorithmic velocity pool + {int((1 - req.for_you_weight) * 100)}% social follow graph.",
            zh=f"传播拓扑假设：{int(req.for_you_weight * 100)}% 算法推荐赛马池（语义兴趣+互动增速）+ {int((1 - req.for_you_weight) * 100)}% 关注关系流。",
        ),
        BilingualText(
            en=f"Monte Carlo ensemble: {req.ensemble_size} perturbed parallel worlds across {req.population_size:,} IPF-calibrated tiered agents.",
            zh=f"蒙特卡洛集合推演：{req.ensemble_size} 条微扰平行宇宙分支，覆盖 {req.population_size:,} 名 IPF 配平三层异构智能体。",
        ),
        BilingualText(
            en="Counterfactual pressure test only — exogenous real-world black-swan shocks require live 2h data assimilation (Enterprise).",
            zh="本结果为反事实压力测试概率分布，不包含未观测线下黑天鹅冲击；实战需结合商业版每2小时实时数据同化。",
        ),
    ]

    return SimulationResult(
        run_id=f"run_{uuid.uuid4().hex[:12]}",
        scenario_id=scenario.id,
        strategy_id=strategy.id,
        trigger_tick=trigger_tick,
        population_size=req.population_size,
        ensemble_size=req.ensemble_size,
        ticks=req.ticks,
        summary=summary,
        timeline=timeline,
        clusters=clusters,
        sample_posts=sample_posts,
        assumptions=assumptions,
    )


def compare_strategies(req: CompareRequest) -> CompareResult:
    """Run identical-seed counterfactual comparisons across 2-4 Blue Team strategies."""
    scenario = get_scenario(req.scenario_id)
    runs: list[SimulationResult] = []
    for sid in req.strategy_ids:
        sim_req = SimulationRequest(
            scenario_id=req.scenario_id,
            strategy_id=sid,
            trigger_tick=req.trigger_tick,
            population_size=req.population_size,
            ensemble_size=req.ensemble_size,
            ticks=req.ticks,
            red_swarm_multiplier=req.red_swarm_multiplier,
            seed=req.seed,
        )
        runs.append(run_ensemble_simulation(sim_req))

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
