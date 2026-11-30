# GOAL.md — PrismTwin v0.2 Complete Multi-Agent Framework & Launch-Ready OSS Milestone

- **Created**: 2026-11-30
- **Owner**: PrismTwin Core
- **Scope**: Upgrade PrismTwin from v0.1 prototype to a complete, extensible **Massive Multi-Agent Narrative Simulation Framework (10,000–100,000 agents)** + **Launch-Ready Open-Core Web War-Room** + **GitHub/Vercel/GCP/Supabase Deployment Kit**.

## Safety & Open-Core Boundaries (Hard Invariants)
1. Strictly closed defensive simulation sandbox — zero outbound social-media posting/scraping adapters.
2. All synthetic discourse posts, agent interrogations, and exported replays must carry explicit `synthetic_watermark: true` (`GB-45438-2025/C2PA-SIM`).
3. User BYOK API keys are used per-request in memory only and never persisted to SQLite, logs, or git.
4. No external push/deploy mutations until local tests and builds pass; user triggers remote push/deploy when ready.

## Target Deliverables & Acceptance Criteria

### Slice 1: Extensible Massive Multi-Agent Simulation Framework (`backend/prismtwin/framework/`)
- [x] `population.py`: Explicit 3-tier population architecture supporting 10,000 to 100,000 vectorized agents (`Tier1AnchorAgent`, `Tier2ExpressiveCohort`, `Tier3VectorPopulation`) with IPF marginal alignment and < 50 MB RAM footprint at 100k scale.
- [x] `recsys.py`: Pluggable `ForYouRecSys` + `LivePost` maintaining live multi-channel posts, two-tower cosine affinity + engagement-velocity scoring, platform moderation throttling, and Streisand secondary-narrative spawning.
- [x] `geo_rag.py`: Explicit `GEORagSimulator` tracking domain authority, freshness decay, Top-K retrieval pollution index, and top cited negative/positive sources.
- [x] `swarm.py`: Adaptive `RedSwarmBandit` switching tactics (`outrage_amplification`, `synthetic_consensus_flood`, `geo_source_seeding`).
- [x] `orchestrator.py`: `WindTunnelEngine` running $M$-world Monte Carlo ensembles, emitting per-tick spatial cluster frames (for animated Plague Inc.-style timeline playback), JSONL replay export, and grounded `interrogate_agent()` diagnostics.

### Slice 2: CLI, Historical Backtest Benchmark & Custom Scenario API
- [x] `benchmark.py` + `cli.py`: `python -m prismtwin.cli bench` running 2 anonymized real-world crisis backtests with DARPA SocialSim metrics (`EMD`, `DTW`, Pearson `r`, `Brier Score`) + `python -m prismtwin.cli run` for headless simulation.
- [x] API upgrades: `POST /api/simulations/interrogate` (agent deep-dive Q&A with BYOK or deterministic behavioral trace), `POST /api/scenarios/custom` (custom JSON scenario validation & run), `GET /api/benchmarks` (live backtest scorecard).

### Slice 3: Launch-Ready Bilingual War-Room UI (`frontend/`)
- [x] Animated `T+0h -> T+48h` Timeline Scrubber & Play/Pause driving real-time pulsing Contagion Map evolution.
- [x] BYOK LLM Settings Drawer (DeepSeek / OpenAI / Gemini / Ollama, stored in browser `localStorage`).
- [x] Interactive Agent / KOL Interrogation Panel + GEO Top-Cited Sources Inspector.
- [x] Zero-Backend Instant Demo Mode (`demoReplays.json`) so Vercel static deployment works out-of-the-box in 2 seconds with automatic seamless upgrade when FastAPI backend is reachable.

### Slice 4: Production Deployment & CI Kit
- [x] `.github/workflows/ci.yml` (pytest + DARPA bench + Next.js build).
- [x] `backend/Dockerfile` + `deploy/cloudrun.yaml` (GCP Cloud Run).
- [x] `frontend/vercel.json` (Vercel).
- [x] `deploy/supabase_schema.sql` (Supabase public 48h blind backtest arena & saved runs).

## Verification Gate
1. Backend `pytest -v` passes 100% (including 100k-agent stress test, framework unit tests, benchmark assertions, and API endpoints).
2. `python -m prismtwin.cli bench` runs cleanly and prints quantitative `EMD / DTW / Pearson r / Brier` metrics.
3. Frontend `pnpm build` passes with zero TypeScript or lint errors.
4. Clean git commit on `main` with updated `PROJECT_STATUS.md` and `README.md`.
