-- PrismTwin Hosted Blind Backtest Arena & Saved Runs Schema (Shared Supabase Project Safe)
-- Uses explicit `prismtwin_` table prefixes to coexist cleanly inside an existing Supabase project.

CREATE TABLE IF NOT EXISTS public.prismtwin_blind_backtests (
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

CREATE TABLE IF NOT EXISTS public.prismtwin_shared_runs (
    run_id TEXT PRIMARY KEY,
    scenario_id TEXT NOT NULL,
    strategy_id TEXT NOT NULL,
    population_size INT NOT NULL,
    ensemble_size INT NOT NULL,
    summary JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    synthetic_watermark BOOLEAN NOT NULL DEFAULT TRUE
);

ALTER TABLE public.prismtwin_blind_backtests ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.prismtwin_shared_runs ENABLE ROW LEVEL SECURITY;

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_policies
        WHERE schemaname = 'public' AND tablename = 'prismtwin_blind_backtests' AND policyname = 'Public read prismtwin blind backtests'
    ) THEN
        CREATE POLICY "Public read prismtwin blind backtests"
            ON public.prismtwin_blind_backtests FOR SELECT USING (true);
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_policies
        WHERE schemaname = 'public' AND tablename = 'prismtwin_shared_runs' AND policyname = 'Public read prismtwin shared runs'
    ) THEN
        CREATE POLICY "Public read prismtwin shared runs"
            ON public.prismtwin_shared_runs FOR SELECT USING (true);
    END IF;
END $$;
