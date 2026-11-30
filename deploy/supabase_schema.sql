-- PrismTwin Hosted Blind Backtest Arena & Saved Runs Schema (Supabase / PostgreSQL)

CREATE TABLE IF NOT EXISTS public.blind_backtests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    event_slug TEXT UNIQUE NOT NULL,
    title_en TEXT NOT NULL,
    title_zh TEXT NOT NULL,
    forecast_commit_sha256 TEXT NOT NULL,
    forecast_created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    resolved_at TIMESTAMPTZ,
    scenario_id TEXT NOT NULL,
    population_size INT NOT NULL DEFAULT 10000,
    ensemble_size INT NOT NULL DEFAULT 32,
    forecast_payload JSONB NOT NULL,
    observed_payload JSONB,
    emd_score DOUBLE PRECISION,
    dtw_score DOUBLE PRECISION,
    pearson_r DOUBLE PRECISION,
    brier_score DOUBLE PRECISION,
    synthetic_watermark BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS public.shared_runs (
    run_id TEXT PRIMARY KEY,
    scenario_id TEXT NOT NULL,
    strategy_id TEXT NOT NULL,
    population_size INT NOT NULL,
    ensemble_size INT NOT NULL,
    summary JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    synthetic_watermark BOOLEAN NOT NULL DEFAULT TRUE
);

ALTER TABLE public.blind_backtests ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.shared_runs ENABLE ROW LEVEL SECURITY;

CREATE POLICY "Public read blind backtests"
    ON public.blind_backtests FOR SELECT USING (true);

CREATE POLICY "Public read shared runs"
    ON public.shared_runs FOR SELECT USING (true);
