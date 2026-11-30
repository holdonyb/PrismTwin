# PrismTwin v0.1 — Complete System & Mathematical Design Specification

> **Version**: 0.1.0 | **Date**: 2026-11-30  
> **Architecture Goal**: Deliver an Open-Core, zero-external-dependency, < 2-minute 10,000-agent Monte Carlo narrative wargaming engine that directly fixes MiroFish / OASIS / static-ABM failure modes and maps cleanly to a high-margin SaaS / Enterprise Cloud upgrade path.

---

## 1. System Architecture Overview

```mermaid
flowchart TB
    subgraph UI["Frontend: Next.js + React + TypeScript (EN / 中文)"]
        Map["Plague Inc.-Style Virality & Node Cascade Canvas"]
        Fan["Monte Carlo P10 / P50 / P90 Fan Charts (Panic / Trust / GEO Pollution)"]
        Ctrl["Blue Team Strategy Injector & A/B Comparison Matrix"]
        Feed["Watermarked Synthetic Timeline & KOL Interrogation Drawer"]
    end

    subgraph API["Backend: FastAPI + Pydantic v2 + SQLite"]
        REST["REST Endpoints: /scenarios, /simulations/run, /simulations/compare, /runs/{id}"]
        SSE["Streaming Progress & Checkpoint Persistence (SQLite WAL)"]
    end

    subgraph Engine["Core Simulation Kernel (prismtwin/engine/)"]
        Pop["IPF-Calibrated 3-Tier Population Generator (10,000+ Agents)"]
        Rec["For-You Algorithmic RecSys (30% Follow + 70% Semantic Velocity Pool)"]
        Geo["AI-Search (GEO) RAG Citation & Pollution Simulator"]
        Red["Red Team Adaptive AI Swarm Controller (Synthetic Consensus)"]
        Blue["Blue Team Counterfactual Intervention Bus (Timed Strategy Hooks)"]
        Ens["Monte Carlo Ensemble Runner (8–64 Perturbed Parallel Worlds)"]
    end

    subgraph LLM["Hybrid Cognitive Router (prismtwin/llm/)"]
        Det["Deterministic Behavioral Policy (Zero-Cost Fast Mode / CI / Free Replay)"]
        BYOK["OpenAI-Compatible BYOK Adapter (DeepSeek / Gemini Flash / OpenAI / Ollama)"]
    end

    UI <--> API
    API --> Engine
    Engine <--> LLM
```

---

## 2. Mathematical & Behavioral Engine Specification

### 2.1 3-Tier Heterogeneous Population Model (IPF-Calibrated)

Rather than uniform prompts (which cause Pew-documented 14pp mode collapse) or brute-force LLM calls on every citizen, PrismTwin partitions a population of size $N$ (default $N = 10{,}000$) into three coupled tiers using **Iterative Proportional Fitting (IPF)** over scenario demographic/psychographic marginals:

| Tier | Share | Default Count ($N=10\text{k}$) | Cognitive Engine | Behavioral Role |
| :--- | :--- | :--- | :--- | :--- |
| **Tier-1 (Anchors)** | 0.5% | 50 | LLM-backed (or rich policy fallback) | Media outlets, industry KOLs, short-sellers, official brand accounts, Red Swarm coordinators |
| **Tier-2 (Expressive)** | 9.5% | 950 | Lightweight persona policy / fast LLM batch | Active commenters across 6 de-sycophancy archetypes (`Skeptic`, `MemeMaker`, `Loyalist`, `PanicTrader`, `FactChecker`, `Opportunist`) |
| **Tier-3 (Silent Majority)** | 90.0% | 9,000 | Vectorized NumPy bounded-confidence state machine | Realistic scrolling audience: 65%–80% base skip/lurk probability; shifts belief & triggers panic/boycott only when exposure velocity & perceived consensus cross individual threshold $\theta_i$ |

Each agent $i$ holds a compact state vector ($< 512$ bytes in memory):
- **Interest Vector** $\mathbf{u}_i \in \mathbb{R}^d$ ($d=8$ normalized latent topic axes: safety, finance, tech, outrage, meme, authority, conspiracy, consumer-value).
- **Belief / Sentiment Scalar** $b_i(t) \in [-1, +1]$ ($-1$: extreme hostility/panic, $0$: neutral/uncertain, $+1$: strong trust).
- **Susceptibility & Skepticism** $\sigma_i \in [0.1, 1.0]$, **Confirmation Bias Radius** $\epsilon_i \in [0.2, 0.9]$, **Fatigue Counter** $f_i(t)$ (prevents infinite echo-chamber looping).
- **Activity Rhythm** $a_i(t)$: circadian + burst wake-up probability.

### 2.2 For-You Recommendation Engine (RecSys) & Platform Governance

At each discrete time step $t \in \{0, 1, \dots, T\}$ (each tick = 2 simulated hours, default $T = 24$ ticks = 48 hours):
1. Every active post $p_j$ has a topic vector $\mathbf{v}_j \in \mathbb{R}^d$, stance $s_j \in [-1, +1]$, emotional arousal $e_j \in [0, 1]$, source credibility $c_j \in [0, 1]$, and engagement velocity $V_j(t)$.
2. **Algorithmic Feed Scoring** (70% For-You pool + 30% social graph pool):
   $$S(u_i, p_j, t) = \alpha \cdot \cos(\mathbf{u}_i, \mathbf{v}_j) + \beta \cdot \frac{\log(1 + w_1 \text{Likes}_j + w_2 \text{Replies}_j + w_3 \text{Reposts}_j)}{(t - t_{p_j} + 1)^\gamma} + \delta \cdot e_j - \lambda_{\text{mod}}(p_j, t)$$
3. **Platform Governance Agent (White Team)**:
   - Models platform throttling ($\lambda_{\text{mod}}$) when content crosses toxicity thresholds.
   - **Streisand Effect Modeling**: If Blue Team triggers aggressive `LEGAL_TAKEDOWN` / forced suppression when organic curiosity is already above threshold $\tau_{\text{streisand}}$, the platform suppression flag itself spawns a high-arousal secondary narrative ("They are deleting evidence!"), boosting Red Team meme mutation rate by $1.45\times$.

### 2.3 Red Team Adaptive AI Swarm (Synthetic Consensus)

Inspired by the Jan 2026 *Science* study on malicious AI swarms, the Red Team is not a static spam script:
- Maintains a **Swarm Budget** and **Multi-Armed Bandit** narrative selector across 3 attack vectors: `outrage_amplification`, `fake_consensus_replies`, and `geo_source_seeding`.
- Targets the **perceived consensus** term in Tier-3 belief updates: when comment-section synthetic consensus exceeds 60% negative on a viral post, Tier-3 undecided users experience accelerated spiral-of-silence shift toward panic.

### 2.4 AI-Search (GEO / RAG) Pollution Simulator

Tracks a simulated index of **40 authoritative & semi-authoritative web sources** (tier-1 news, vertical tech blogs, Reddit/Zhihu threads, official docs, low-quality SEO farms):
- Each tick, high-velocity social narratives spill over into web articles / forum threads with lag $\Delta t$.
- A simulated **RAG Top-$K$ Retriever** scores candidate documents by `authority_weight * recency_decay * semantic_relevance` to compute the **AI-Search Brand Pollution Index** $G(t) \in [0, 100\%]$ (the probability that an LLM answer engine like ChatGPT Search / Perplexity / Doubao / DeepSeek surfaces the negative narrative as a primary caveat during user/buyer queries).
- Blue Team's `STRUCTURED_GEO_FAQ` and `THIRD_PARTY_AUDIT` interventions inject high-authority, schema-structured citations directly into the RAG index, visibly bending the GEO pollution curve downward.

### 2.5 Monte Carlo Ensemble & Quantitative Evaluation Metrics

Instead of returning a single run, `EnsembleRunner` executes $M$ parallel worlds (default $M = 16$ for instant interactive UI, configurable up to $64$) with independent perturbation draws over:
- Random KOL viral breakout luck;
- Platform cold-start traffic pool variance;
- Red Team swarm adaptation timing;
- Initial undecided population variance.

For every tick $t$, the engine computes exact cross-world quantiles **`p10`, `p50`, `p90`** for:
1. `panic_index` (0–100)
2. `brand_trust` (0–100)
3. `viral_reach_pct` (0–100% of population exposed)
4. `geo_pollution_pct` (0–100% AI-Search answer contamination)
5. `swarm_share_pct` (share of visible discourse driven by synthetic bots)

**Backtesting Metrics (DARPA SocialSim-aligned)** built into the evaluator:
- `EMD` (Earth Mover's Distance) on hourly exposure volume;
- `DTW` (Dynamic Time Warping) & Pearson $r$ on sentiment trajectory;
- `Brier Score` on binary crisis escalation events (e.g., whether panic crosses 60 within 48h).

---

## 3. Built-in Playable Scenarios (v0.1)

1. **`ev_battery_swarm`** — *EV Thermal-Runaway Rumor & AI Swarm Siege / 新能源车自燃谣言与AI水军围剿*
   - Blue Team selectable playbooks: `do_nothing` (沉默观望), `legal_takedown` (发律师函强硬删帖 — demonstrates Streisand rebound), `engineering_teardown` (6小时内公开拆解+第三方检测直播 — optimal), `geo_schema_defense` (结构化安全白皮书+权威媒体同步).
2. **`short_seller_flash`** — *Short-Seller Dossier Flash Crash / 港美股科技公司突遭做空小作文狙击*
   - Blue Team playbooks: `do_nothing`, `generic_denial` (模板化否认声明), `audited_rebuttal_buyback` (逐条审计反驳+回购信号 — optimal), `delayed_earnings_qa` (推迟至财报会统一回应).
3. **`geo_search_poisoning`** — *TikTok & AI-Search GEO Poisoning / 短视频与AI搜索信源投毒危机*
   - Blue Team playbooks: `do_nothing`, `pr_press_release` (传统通稿刷屏 — weak against RAG), `structured_geo_counter` (权威评测+Schema FAQ精准对冲RAG信源 — optimal), `influencer_counter_wave` (达人矩阵反击).

---

## 4. Open-Core Commercial Boundary

| Capability | PrismTwin OSS (Apache-2.0) | PrismTwin Cloud / Enterprise |
| :--- | :--- | :--- |
| 3-Tier Vectorized Engine (10k+ agents) | Included | Included (Ray distributed up to 1M+) |
| For-You RecSys + Platform Moderation + GEO RAG Sim | Included | Calibrated Surrogate RecSys per platform |
| Monte Carlo Ensemble (P10/P50/P90) + A/B Strategy Compare | Included | Included + 2h Particle Filter Live Data Assimilation |
| 3 Built-in Bilingual Scenarios + Custom JSON Scenario Loader | Included | Live OSINT + 4-stage Short-Video Multimodal Funnel |
| BYOK LLM Router (DeepSeek/OpenAI/Gemini/Ollama) + Offline Mode | Included | Custom De-sycophancy Multi-LoRA (`LRAgent`) + 10% Human Micro-Pulse Panel |
| Deployment | Local 1-command (`SQLite`, Zero Docker) | Hosted Multi-tenant (Vercel/GCP/Supabase) & Air-Gapped On-Prem Appliance |

---

## 5. Deployment Topology (Leveraging Existing GitHub / Vercel / GCP / Supabase)

- **GitHub**: Public OSS monorepo (`PrismTwin`) with CI running `pytest` + frontend `next build`.
- **Vercel**: Hosted interactive Playground frontend (`prismtwin.app` or subdomain) in instant demo/replay mode + BYOK header forwarding.
- **GCP (Cloud Run / Compute Engine)**: Stateless FastAPI simulation worker API.
- **Supabase**: Optional PostgreSQL + Auth + Saved Public Backtest Leaderboard for the hosted weekly 48h blind backtesting arena.
