export type Lang = "en" | "zh";

export interface BilingualText {
  en: string;
  zh: string;
}

export interface BYOKConfig {
  enabled: boolean;
  base_url: string;
  api_key: string;
  model: string;
}

export interface BlueStrategyOption {
  id: string;
  name: BilingualText;
  description: BilingualText;
  action_type: string;
  default_trigger_tick: number;
  credibility_boost: number;
  geo_authority_boost: number;
  streisand_risk: number;
  empathy_score: number;
  cost_tier: "low" | "medium" | "high";
}

export interface ScenarioConfig {
  id: string;
  domain: string;
  title: BilingualText;
  subtitle: BilingualText;
  seed_narrative: BilingualText;
  platform_mix: Record<string, number>;
  initial_panic: number;
  initial_trust: number;
  initial_geo_pollution: number;
  red_swarm_intensity: number;
  strategies: BlueStrategyOption[];
}

export interface QuantileBand {
  p10: number;
  p50: number;
  p90: number;
}

export interface TickEnsemblePoint {
  tick: number;
  hour: number;
  panic: QuantileBand;
  trust: QuantileBand;
  viral_reach_pct: QuantileBand;
  geo_pollution_pct: QuantileBand;
  swarm_share_pct: QuantileBand;
  streisand_triggered_rate: number;
}

export interface SyntheticPost {
  id: string;
  tick: number;
  hour: number;
  author_handle: string;
  author_tier: "tier1_kol" | "tier2_expressive" | "red_swarm" | "blue_official" | "platform_mod";
  archetype: string;
  channel: "for_you_video" | "social_feed" | "ai_search_rag";
  stance: number;
  virality_score: number;
  content: BilingualText;
  synthetic_watermark: boolean;
  watermark_standard: string;
}

export interface ClusterNodeTelemetry {
  id: string;
  label: BilingualText;
  share_pct: number;
  exposed_pct: number;
  avg_sentiment: number;
  panic_pct: number;
  x: number;
  y: number;
}

export interface GEOSourceCitation {
  doc_id: string;
  domain_name: string;
  source_type: string;
  authority: number;
  stance: number;
  rag_rank_score: number;
  title: BilingualText;
}

export interface ActionDistribution {
  ignore_pct: number;
  like_endorse_pct: number;
  repost_outrage_pct: number;
  quote_mock_pct: number;
  query_ai_search_pct: number;
  boycott_exit_pct: number;
  counts: Record<string, number>;
}

export interface MicroPersonaSummary {
  micro_id: number;
  label: BilingualText;
  share_pct: number;
  panic_pct: number;
  avg_belief: number;
  dominant_action: string;
}

export interface CSRGraphTelemetry {
  num_nodes: number;
  num_edges: number;
  avg_degree: number;
  homophily_edge_pct: number;
  hub_edge_pct: number;
  bridge_edge_pct: number;
  micro_persona_count: number;
  active_frontier_pct: number;
  action_distribution: ActionDistribution;
  top_panicking_micro_personas: MicroPersonaSummary[];
}

export interface EgoNeighborNode {
  neighbor_index: number;
  handle: string;
  tie_type: "homophily_circle" | "hub_follow" | "weak_bridge";
  tie_label: BilingualText;
  micro_label: BilingualText;
  stance: number;
  last_action: string;
}

export interface IndividualAgentProfile {
  agent_index: number;
  handle: string;
  micro_id: number;
  micro_label: BilingualText;
  macro_archetype: string;
  age_bracket: string;
  stake_label: BilingualText;
  channel_label: BilingualText;
  cognition_label: BilingualText;
  out_degree: number;
  in_degree: number;
  panicking_friends: number;
  peer_mean_stance: number;
  belief_initial: number;
  belief_final: number;
  primary_action: string;
  action_label: BilingualText;
  wake_hour: number;
  wake_source: BilingualText;
  diary: BilingualText[];
  ego_neighbors: EgoNeighborNode[];
}

export interface GrassrootsVoiceRecord {
  agent_index: number;
  handle: string;
  micro_id: number;
  micro_label: BilingualText;
  macro_archetype: string;
  age_bracket: string;
  friends_panicking_ratio: string;
  discrete_action: string;
  action_label: BilingualText;
  stance_final: number;
  comment: BilingualText;
  inner_reason: BilingualText;
  synthetic_watermark: boolean;
}

export interface DistilledPolicySummary {
  micro_persona_count: number;
  action_space_size: number;
  peer_cascade_gain: number;
  rulebook_summary: BilingualText;
  most_hostile_segment: BilingualText;
  most_receptive_segment: BilingualText;
}

export interface AgentSpotlightResponse {
  profile: IndividualAgentProfile;
  hydrated_reply: BilingualText;
  flip_condition: BilingualText;
  llm_mode: "vertex_ai" | "byok_hybrid" | "deterministic_fast";
  latency_ms: number;
  synthetic_watermark: boolean;
}

export interface SimulationSummary {
  peak_panic_p50: number;
  peak_panic_p90: number;
  final_trust_p50: number;
  final_geo_pollution_p50: number;
  peak_viral_reach_p50: number;
  streisand_probability: number;
  escalation_risk_score: number;
  llm_mode: "deterministic_fast" | "byok_hybrid";
  estimated_cost_usd: number;
  elapsed_ms: number;
}

export interface SimulationResult {
  run_id: string;
  scenario_id: string;
  strategy_id: string;
  trigger_tick: number;
  population_size: number;
  ensemble_size: number;
  ticks: number;
  synthetic_watermark: boolean;
  watermark_notice: BilingualText;
  summary: SimulationSummary;
  timeline: TickEnsemblePoint[];
  clusters: ClusterNodeTelemetry[];
  cluster_frames?: ClusterNodeTelemetry[][];
  geo_sources?: GEOSourceCitation[];
  sample_posts: SyntheticPost[];
  assumptions: BilingualText[];
  graph_telemetry?: CSRGraphTelemetry | null;
  spotlight_samples?: IndividualAgentProfile[];
}

export interface CompareResult {
  scenario_id: string;
  trigger_tick: number;
  runs: SimulationResult[];
  recommended_strategy_id: string;
  recommendation_reason: BilingualText;
}

export interface InterrogateResponse {
  archetype: string;
  persona_label: BilingualText;
  answer: BilingualText;
  llm_mode: "deterministic_fast" | "byok_hybrid";
  synthetic_watermark: boolean;
}

export interface BenchmarkCaseResult {
  case_id: string;
  title: BilingualText;
  scenario_id: string;
  strategy_id: string;
  emd_reach: number;
  dtw_panic: number;
  pearson_r_panic: number;
  brier_escalation: number;
  p10_p90_coverage_pct: number;
}

export interface BenchmarkSuiteReport {
  version: string;
  cases: BenchmarkCaseResult[];
  avg_emd: number;
  avg_dtw: number;
  avg_pearson_r: number;
  avg_brier: number;
}

export interface QuoteDiagnosis {
  quote: string;
  why_dangerous: BilingualText;
  rewrite: BilingualText;
}

export interface QuoteStrength {
  quote: string;
  why_effective: BilingualText;
}

export interface DraftAnatomy {
  evidence_score: number;
  empathy_score: number;
  streisand_risk_score: number;
  geo_authority_score: number;
  detected_cues: BilingualText[];
  quote_landmines?: QuoteDiagnosis[];
  quote_strengths?: QuoteStrength[];
  archetype_impulses?: Record<string, number>;
  geo_rag_verdict?: BilingualText | null;
}

export interface AgentTurnRecord {
  round_num: number;
  hour: number;
  agent_id: string;
  handle: string;
  archetype: string;
  role_label: BilingualText;
  action: string;
  stance_after: number;
  stance_delta: number;
  virality_push: number;
  trigger_quote?: string;
  rebuts_handle?: string;
  monologue: BilingualText;
  public_post: BilingualText;
  synthetic_watermark: boolean;
}

export interface AgentTraceEntry {
  step: string;
  agent_id: string;
  provider: "vertex_ai" | "byok" | "heuristic_fallback";
  model: string;
  latency_ms: number;
  prompt_tokens: number;
  output_tokens: number;
  estimated_cost_usd: number;
  cached: boolean;
  note: string;
}

export interface HarnessTelemetry {
  engine_mode: "vertex_agentic_hybrid" | "byok_agentic_hybrid" | "heuristic_fallback";
  primary_model: string;
  total_llm_calls: number;
  total_tokens: number;
  total_cost_usd: number;
  llm_latency_ms: number;
  simd_latency_ms: number;
  cache_hit: boolean;
  traces: AgentTraceEntry[];
}

export interface CausalStep {
  stage: string;
  hour: number;
  title: BilingualText;
  detail: BilingualText;
  impact: "positive" | "negative" | "neutral";
}

export interface CustomTestResult {
  anatomy: DraftAnatomy;
  custom_run: SimulationResult;
  baseline_run: SimulationResult;
  panic_delta_p90: number;
  trust_delta_p50: number;
  geo_delta_p50: number;
  causal_chain: CausalStep[];
  agent_council?: AgentTurnRecord[];
  grassroots_voices?: GrassrootsVoiceRecord[];
  policy_distillation?: DistilledPolicySummary | null;
  harness?: HarnessTelemetry | null;
}
