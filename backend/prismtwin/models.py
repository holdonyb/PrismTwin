"""Core Pydantic models for PrismTwin v0.6 simulations, CSR graph telemetry, policy distillation, and #ID spotlight."""

from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, Field


class BilingualText(BaseModel):
    en: str
    zh: str


class BlueStrategyOption(BaseModel):
    id: str
    name: BilingualText
    description: BilingualText
    action_type: Literal[
        "do_nothing",
        "legal_takedown",
        "engineering_teardown",
        "geo_schema_defense",
        "generic_denial",
        "audited_rebuttal_buyback",
        "delayed_earnings_qa",
        "pr_press_release",
        "structured_geo_counter",
        "influencer_counter_wave",
    ]
    default_trigger_tick: int = Field(default=3, ge=0, le=23)
    credibility_boost: float = Field(default=0.0, ge=-0.5, le=1.0)
    geo_authority_boost: float = Field(default=0.0, ge=0.0, le=1.0)
    streisand_risk: float = Field(default=0.0, ge=0.0, le=1.0)
    empathy_score: float = Field(default=0.0, ge=-0.5, le=1.0)
    cost_tier: Literal["low", "medium", "high"] = "medium"
    # Per-archetype direct impulse vector injected by Tier-1 LLM Agents ([-1.0, +1.0])
    archetype_impulses: dict[str, float] = Field(default_factory=dict)
    swarm_virality_boost: float = Field(default=0.0, ge=-0.5, le=0.8)
    # v0.6 Light Society / AgentTorch Online Distilled 64x6 Conditional Policy Matrix
    distilled_policy_matrix: list[list[float]] | None = None
    peer_cascade_gain: float = Field(default=0.36, ge=0.05, le=0.95)


class ScenarioConfig(BaseModel):
    id: str
    domain: Literal["brand_crisis", "financial_ir", "geo_ai_search"]
    title: BilingualText
    subtitle: BilingualText
    seed_narrative: BilingualText
    platform_mix: dict[str, float]
    topic_vector: list[float] = Field(min_length=8, max_length=8)
    initial_panic: float = Field(ge=0.0, le=100.0)
    initial_trust: float = Field(ge=0.0, le=100.0)
    initial_geo_pollution: float = Field(ge=0.0, le=100.0)
    red_swarm_intensity: float = Field(default=0.65, ge=0.0, le=1.0)
    population_marginals: dict[str, float]
    strategies: list[BlueStrategyOption]


class BYOKConfig(BaseModel):
    enabled: bool = False
    base_url: str = "https://api.deepseek.com/v1"
    api_key: str = ""
    model: str = "deepseek-chat"


class SimulationRequest(BaseModel):
    scenario_id: str
    strategy_id: str
    trigger_tick: int | None = Field(default=None, ge=0, le=23)
    population_size: int = Field(default=10_000, ge=500, le=100_000)
    ensemble_size: int = Field(default=16, ge=4, le=64)
    ticks: int = Field(default=24, ge=8, le=48)
    red_swarm_multiplier: float = Field(default=1.0, ge=0.0, le=2.0)
    for_you_weight: float = Field(default=0.70, ge=0.0, le=1.0)
    seed: int = 42
    byok: BYOKConfig | None = None


class CompareRequest(BaseModel):
    scenario_id: str
    strategy_ids: list[str] = Field(min_length=2, max_length=4)
    trigger_tick: int | None = Field(default=None, ge=0, le=23)
    population_size: int = Field(default=10_000, ge=500, le=100_000)
    ensemble_size: int = Field(default=12, ge=4, le=32)
    ticks: int = Field(default=24, ge=8, le=48)
    red_swarm_multiplier: float = Field(default=1.0, ge=0.0, le=2.0)
    seed: int = 42


class QuantileBand(BaseModel):
    p10: float
    p50: float
    p90: float


class TickEnsemblePoint(BaseModel):
    tick: int
    hour: int
    panic: QuantileBand
    trust: QuantileBand
    viral_reach_pct: QuantileBand
    geo_pollution_pct: QuantileBand
    swarm_share_pct: QuantileBand
    streisand_triggered_rate: float = 0.0


class SyntheticPost(BaseModel):
    id: str
    tick: int
    hour: int
    author_handle: str
    author_tier: Literal["tier1_kol", "tier2_expressive", "red_swarm", "blue_official", "platform_mod"]
    archetype: str
    channel: Literal["for_you_video", "social_feed", "ai_search_rag"]
    stance: float
    virality_score: float
    content: BilingualText
    synthetic_watermark: bool = True
    watermark_standard: str = "GB-45438-2025/C2PA-SIM"


class ClusterNodeTelemetry(BaseModel):
    id: str
    label: BilingualText
    share_pct: float
    exposed_pct: float
    avg_sentiment: float
    panic_pct: float
    x: float
    y: float


class GEOSourceCitation(BaseModel):
    doc_id: str
    domain_name: str
    source_type: str
    authority: float
    stance: float
    rag_rank_score: float
    title: BilingualText


class ActionDistribution(BaseModel):
    ignore_pct: float
    like_endorse_pct: float
    repost_outrage_pct: float
    quote_mock_pct: float
    query_ai_search_pct: float
    boycott_exit_pct: float
    counts: dict[str, int] = Field(default_factory=dict)


class MicroPersonaSummary(BaseModel):
    micro_id: int
    label: BilingualText
    share_pct: float
    panic_pct: float
    avg_belief: float
    dominant_action: str


class CSRGraphTelemetry(BaseModel):
    num_nodes: int
    num_edges: int
    avg_degree: float
    homophily_edge_pct: float
    hub_edge_pct: float
    bridge_edge_pct: float
    micro_persona_count: int = 64
    active_frontier_pct: float
    action_distribution: ActionDistribution
    top_panicking_micro_personas: list[MicroPersonaSummary] = Field(default_factory=list)


class EgoNeighborNode(BaseModel):
    neighbor_index: int
    handle: str
    tie_type: Literal["homophily_circle", "hub_follow", "weak_bridge"]
    tie_label: BilingualText
    micro_label: BilingualText
    stance: float
    last_action: str


class IndividualAgentProfile(BaseModel):
    agent_index: int
    handle: str
    micro_id: int
    micro_label: BilingualText
    macro_archetype: str
    age_bracket: str
    stake_label: BilingualText
    channel_label: BilingualText
    cognition_label: BilingualText
    out_degree: int
    in_degree: int
    panicking_friends: int
    peer_mean_stance: float
    belief_initial: float
    belief_final: float
    primary_action: str
    action_label: BilingualText
    wake_hour: int
    wake_source: BilingualText
    diary: list[BilingualText] = Field(default_factory=list)
    ego_neighbors: list[EgoNeighborNode] = Field(default_factory=list)


class GrassrootsVoiceRecord(BaseModel):
    agent_index: int
    handle: str
    micro_id: int
    micro_label: BilingualText
    macro_archetype: str
    age_bracket: str
    friends_panicking_ratio: str
    discrete_action: str
    action_label: BilingualText
    stance_final: float
    comment: BilingualText
    inner_reason: BilingualText
    synthetic_watermark: bool = True


class DistilledPolicySummary(BaseModel):
    micro_persona_count: int = 64
    action_space_size: int = 6
    peer_cascade_gain: float
    rulebook_summary: BilingualText
    most_hostile_segment: BilingualText
    most_receptive_segment: BilingualText


class SimulationSummary(BaseModel):
    peak_panic_p50: float
    peak_panic_p90: float
    final_trust_p50: float
    final_geo_pollution_p50: float
    peak_viral_reach_p50: float
    streisand_probability: float
    escalation_risk_score: float
    llm_mode: Literal["deterministic_fast", "byok_hybrid"]
    estimated_cost_usd: float
    elapsed_ms: int


class SimulationResult(BaseModel):
    run_id: str
    scenario_id: str
    strategy_id: str
    trigger_tick: int
    population_size: int
    ensemble_size: int
    ticks: int
    synthetic_watermark: bool = True
    watermark_notice: BilingualText = BilingualText(
        en="SYNTHETIC SIMULATION SANDBOX — Generated by PrismTwin Counterfactual Engine (Non-real discourse).",
        zh="合成推演沙盒内容 — 由 PrismTwin 反事实风洞生成，非真实公网言论（符合 GB 45438-2025 标识规范）。",
    )
    summary: SimulationSummary
    timeline: list[TickEnsemblePoint]
    clusters: list[ClusterNodeTelemetry]
    cluster_frames: list[list[ClusterNodeTelemetry]] = Field(default_factory=list)
    geo_sources: list[GEOSourceCitation] = Field(default_factory=list)
    sample_posts: list[SyntheticPost]
    assumptions: list[BilingualText]
    graph_telemetry: CSRGraphTelemetry | None = None
    spotlight_samples: list[IndividualAgentProfile] = Field(default_factory=list)


class CompareResult(BaseModel):
    scenario_id: str
    trigger_tick: int
    runs: list[SimulationResult]
    recommended_strategy_id: str
    recommendation_reason: BilingualText


class InterrogateRequest(BaseModel):
    run_id: str | None = None
    scenario_id: str
    strategy_id: str
    archetype: str
    question: str = Field(min_length=2, max_length=500)
    avg_sentiment: float = 0.0
    panic_pct: float = 0.0
    streisand_probability: float = 0.0
    byok: BYOKConfig | None = None


class InterrogateResponse(BaseModel):
    archetype: str
    persona_label: BilingualText
    answer: BilingualText
    llm_mode: Literal["deterministic_fast", "byok_hybrid"]
    synthetic_watermark: bool = True


class AgentSpotlightRequest(BaseModel):
    run_id: str | None = None
    scenario_id: str = "ev_battery_swarm"
    strategy_id: str = "engineering_teardown"
    agent_index: int = Field(default=0, ge=0, le=99_999)
    filter_action: str | None = Field(default=None, max_length=32)
    sample_offset: int = Field(default=0, ge=0, le=1000)
    population_size: int = Field(default=10_000, ge=500, le=100_000)
    trigger_tick: int = Field(default=3, ge=0, le=23)
    custom_response_text: str | None = Field(default=None, max_length=1200)
    question: str | None = Field(default=None, max_length=500)
    hydrate_llm: bool = True
    seed: int = 42
    byok: BYOKConfig | None = None


class AgentSpotlightResponse(BaseModel):
    profile: IndividualAgentProfile
    hydrated_reply: BilingualText
    flip_condition: BilingualText
    llm_mode: Literal["vertex_ai", "byok_hybrid", "deterministic_fast"]
    latency_ms: int = 0
    synthetic_watermark: bool = True


class BenchmarkCaseResult(BaseModel):
    case_id: str
    title: BilingualText
    scenario_id: str
    strategy_id: str
    emd_reach: float
    dtw_panic: float
    pearson_r_panic: float
    brier_escalation: float
    p10_p90_coverage_pct: float


class BenchmarkSuiteReport(BaseModel):
    version: str
    cases: list[BenchmarkCaseResult]
    avg_emd: float
    avg_dtw: float
    avg_pearson_r: float
    avg_brier: float


class DraftAnatomy(BaseModel):
    evidence_score: int
    empathy_score: int
    streisand_risk_score: int
    geo_authority_score: int
    detected_cues: list[BilingualText]
    quote_landmines: list["QuoteDiagnosis"] = Field(default_factory=list)
    quote_strengths: list["QuoteStrength"] = Field(default_factory=list)
    archetype_impulses: dict[str, float] = Field(default_factory=dict)
    geo_rag_verdict: BilingualText | None = None


class QuoteDiagnosis(BaseModel):
    quote: str
    why_dangerous: BilingualText
    rewrite: BilingualText


class QuoteStrength(BaseModel):
    quote: str
    why_effective: BilingualText


class AgentTurnRecord(BaseModel):
    round_num: int  # 1 = direct reaction, 2 = cross-agent debate
    hour: int
    agent_id: str
    handle: str
    archetype: str
    role_label: BilingualText
    action: str
    stance_after: float
    stance_delta: float
    virality_push: float
    trigger_quote: str = ""
    rebuts_handle: str = ""
    monologue: BilingualText
    public_post: BilingualText
    synthetic_watermark: bool = True


class AgentTraceEntry(BaseModel):
    step: str
    agent_id: str
    provider: Literal["vertex_ai", "byok", "heuristic_fallback"]
    model: str
    latency_ms: int
    prompt_tokens: int = 0
    output_tokens: int = 0
    estimated_cost_usd: float = 0.0
    cached: bool = False
    note: str = ""


class HarnessTelemetry(BaseModel):
    engine_mode: Literal["vertex_agentic_hybrid", "byok_agentic_hybrid", "heuristic_fallback"]
    primary_model: str
    total_llm_calls: int
    total_tokens: int
    total_cost_usd: float
    llm_latency_ms: int
    simd_latency_ms: int
    cache_hit: bool = False
    traces: list[AgentTraceEntry] = Field(default_factory=list)


class CausalStep(BaseModel):
    stage: str
    hour: int
    title: BilingualText
    detail: BilingualText
    impact: Literal["positive", "negative", "neutral"]


class CustomTestRequest(BaseModel):
    scenario_id: str = "ev_battery_swarm"
    custom_crisis_text: str | None = Field(default=None, max_length=600)
    custom_response_text: str = Field(min_length=4, max_length=1200)
    trigger_tick: int = Field(default=3, ge=0, le=23)
    population_size: int = Field(default=10_000, ge=500, le=100_000)
    ensemble_size: int = Field(default=12, ge=4, le=32)
    ticks: int = Field(default=24, ge=8, le=48)
    red_swarm_multiplier: float = Field(default=1.0, ge=0.0, le=2.0)
    for_you_weight: float = Field(default=0.70, ge=0.0, le=1.0)
    seed: int = 42
    use_agent_harness: bool = True
    byok: BYOKConfig | None = None


class CustomTestResult(BaseModel):
    anatomy: DraftAnatomy
    custom_run: SimulationResult
    baseline_run: SimulationResult
    panic_delta_p90: float
    trust_delta_p50: float
    geo_delta_p50: float
    causal_chain: list[CausalStep]
    agent_council: list[AgentTurnRecord] = Field(default_factory=list)
    grassroots_voices: list[GrassrootsVoiceRecord] = Field(default_factory=list)
    policy_distillation: DistilledPolicySummary | None = None
    harness: HarnessTelemetry | None = None
