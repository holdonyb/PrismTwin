export type Lang = "en" | "zh";

export interface BilingualText {
  en: string;
  zh: string;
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
  sample_posts: SyntheticPost[];
  assumptions: BilingualText[];
}

export interface CompareResult {
  scenario_id: string;
  trigger_tick: number;
  runs: SimulationResult[];
  recommended_strategy_id: string;
  recommendation_reason: BilingualText;
}
