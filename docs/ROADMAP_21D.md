# PrismTwin 21-Day Launch Sprint Roadmap (v0.1 OSS -> GitHub Trending)

> **Goal**: Ship a fast, zero-dependency, visually arresting Open-Core narrative wind tunnel in 3 weeks, then sustain momentum via weekly public 48-hour live blind backtests.

## Week 1 (Days 1–7): Core Engine, 3 Scenarios & Quantitative Rigor
- **Days 1–2 (Done in current bootstrap)**:
  - Initialize repo, `DESIGN_SPEC.md`, `AGENTS.md`, Apache-2.0 license.
  - Build `backend/prismtwin/engine/` with IPF-calibrated 3-tier population (10,000 agents), For-You RecSys + Streisand moderation, Red Team AI Swarm, GEO RAG Pollution Simulator, and Monte Carlo Ensemble runner (`P10/P50/P90`).
  - Implement all 3 bilingual scenarios (`ev_battery_swarm`, `short_seller_flash`, `geo_search_poisoning`) + A/B counterfactual comparison API + SQLite WAL run persistence.
  - Pass automated unit & end-to-end tests (`pytest`).
- **Days 3–5**:
  - Upgrade BYOK LLM Tier-1/Tier-2 batch narrative synthesizer (DeepSeek V4.1 Flash / Gemini Flash / OpenAI / Ollama) with automatic prefix-friendly prompt templates and cost telemetry (`usd_estimated`, `tokens_used`).
  - Add 1–2 reproducible historical backtest datasets (anonymized real-world crisis curves) + DARPA SocialSim `EMD / DTW / Brier Score` benchmark CLI (`prismtwin bench`).
- **Days 6–7**:
  - Benchmark performance: guarantee 10,000 agents × 16 ensemble branches × 24 ticks completes in `< 5s` in fast deterministic mode and `< 90s` (`< $0.20`) in hybrid BYOK LLM mode.

## Week 2 (Days 8–14): Plague Inc.-Style Interactive UI & Bilingual Polish
- **Days 8–10**:
  - Build Next.js App Router frontend with EN/ZH toggle, Plague Inc.-inspired animated virality & cascade topology view, P10/P50/P90 SVG/Recharts fan charts, GEO AI-Search pollution gauge, and side-by-side Blue Team strategy comparison cards.
  - Add interactive mid-crisis intervention timeline ("Inject Counter-Strategy at Hour T") and watermarked synthetic feed explorer + KOL interrogation panel.
- **Days 11–12**:
  - Pre-bake instant zero-key demo replays so anyone visiting the hosted Vercel Playground or running locally gets immediate wow-factor in 3 seconds.
  - Visual polish pass (mobile & desktop responsiveness, dark tactical war-room theme, clean copy audit).
- **Days 13–14**:
  - Deploy hosted Playground to **Vercel (Frontend)** + **GCP Cloud Run (Backend)** + **Supabase (Public Backtest Archive)**.

## Week 3 (Days 15–21): Viral Assets, Open-Source Launch & Blind Backtest Arena
- **Days 15–17**:
  - Record 45-second high-impact demo GIF / promo video (showing Red Swarm vs. Streisand Takedown rebound vs. Optimal Engineering Teardown bending the P90 panic & GEO curve down).
  - Finalize GitHub `README.md`, `CONTRIBUTING.md`, issue templates, and custom JSON scenario authoring guide.
- **Days 18–19**:
  - Launch simultaneously on **GitHub**, **Hacker News (Show HN)**, **X (Twitter)**, **Reddit (r/LocalLLaMA, r/MachineLearning)**, and **B站 / 公众号 / 即刻** (bilingual launch posts).
- **Days 20–21 (Wave 2 Engine)**:
  - Kick off the **Weekly Live 48h Blind Backtest Arena**: pick 2–3 newly emerging commercial/brand controversies (< 4h old), commit SHA-256 hashed PrismTwin ensemble forecasts publicly on GitHub/X, and publish transparent 48-hour accuracy scorecards (`EMD / DTW / P10-P90 coverage`) to convert Stars into enterprise Design Partners & VC conversations.
