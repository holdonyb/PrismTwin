# PrismTwin

**Open-Core Counterfactual Narrative Wind Tunnel & Multi-Agent Cognitive Wargaming Engine**  
**开源反事实叙事风洞与多智能体认知推演沙盘**

- **Live Web War-Room (Vercel)**: https://frontend-rho-rouge-54.vercel.app
- **Live 100k-Agent Engine API (GCP Cloud Run)**: https://prismtwin-api-77426305352.us-central1.run.app/api/health
- **GitHub Repository**: https://github.com/holdonyb/PrismTwin

> Stop predicting the future with a single brittle LLM chat. Stress-test crisis responses, coordinated AI swarms, algorithm-driven feeds, and AI-search (GEO) poisoning across **10,000–100,000 tiered agents** and **Monte Carlo parallel worlds** — running 100k agents in **334 ms locally** (849 ms on 2 vCPU Cloud Run) with zero Docker, zero Zep, and zero Neo4j.

---

## Why PrismTwin?

First-generation social simulators suffer from four well-documented failure modes:
1. **Static Follow-Graph Fallacy**: Modern virality on TikTok, Douyin, Xiaohongshu, and X is driven by **For-You recommendation pools** (semantic recall + engagement velocity), not static follower links.
2. **Single-Trajectory Butterfly Effect**: As NeurIPS 2026 audits proved, a tiny prompt or seed perturbation can swing a single LLM simulation by 76 percentage points.
3. **RLHF Mode Collapse & Sycophancy**: Out-of-the-box LLMs flatten diverse populations into polite, overly rational consensus and erase the 70%+ silent/scrolling majority.
4. **Fragile Heavy Dependencies**: Requiring cloud graph memories (e.g., Zep Cloud) or 5-container Docker stacks causes rate-limit crashes and kills developer iteration.

**PrismTwin solves all four in a single zero-dependency Billion-Architecture-Inspired engine (v0.6):**
- **64 Correlated Micro-Personas + CSR Social Graph (`50,000–100,000` agents, `600,000–1,200,000` real edges)**:
  - Draws on **`Light Society` (`arXiv:2506.12078`)**, **`MatrAIx` (`arXiv:2608.04205`)**, **MIT `AgentTorch`**, and **`OASIS`** to combine correlated multi-attribute individual profiles (`Stake × Channel × Cognition × Age`), a zero-copy **Compressed Sparse Row (CSR)** homophily + scale-free hub graph (`< 1.5 ms/tick` C-level `np.add.reduceat`), and **Vertex AI Online Surrogate Policy Distillation** (`64 × 6` conditional discrete action tensor: `IGNORE`, `LIKE_ENDORSE`, `REPOST_OUTRAGE`, `QUOTE_MOCK`, `QUERY_AI_SEARCH`, `BOYCOTT_EXIT`).
  - `Tier-1`: Embodied KOLs & Red Swarm agents running multi-round cross-debate on GCP Vertex AI (`gemini-2.5-flash`).
  - `Grassroots & Arbitrary #ID Lazy Hydration`: Sampled grassroots `#ID`s speak in authentic platform voices, and **any individual `#0 .. #(N-1)`** can be clicked/queried in the Microscope UI to inspect its exact CSR friend network, 48h action diary, and live 1-on-1 Vertex AI interview.
- **4-Party Coupled Wargame**:
  - **Green (Population)** + **White (For-You RecSys + Platform Moderation/Throttling + AI-Search RAG Indexer)** + **Red (Adaptive Malicious AI Swarm)** + **Blue (Your Counterfactual Strategy Injection)**.
- **Monte Carlo Ensemble Fan Charts**: Runs parallel perturbed worlds to output **P10 / P50 / P90** panic, trust, virality, and **AI-Search (GEO) pollution** trajectories.
- **Zero-Cost Instant Replay & BYOK Live LLM**: Explore all 3 built-in wargame scenarios immediately with zero API keys, or plug in DeepSeek / Gemini Flash / OpenAI / local Ollama (< $0.20 per 10k-agent ensemble run).

---

## Built-in Playable Wargame Scenarios (EN / 中文)

| Scenario | Domain | Red Team Threat | Blue Team Counterfactuals to Stress-Test |
| :--- | :--- | :--- | :--- |
| **1. EV Battery Fire & AI Swarm Siege** | Brand Crisis / Automotive | Staged thermal-runaway clips + For-You algorithmic boosting + synthetic consensus bots | Silent wait vs. Legal takedown (Streisand risk) vs. Live engineering teardown + third-party lab telemetry |
| **2. Short-Seller Dossier Flash Crash** | Financial / IR Defense | Coordinated short-seller report + retail panic amplification + cross-platform rumor cascade | Generic PR denial vs. Line-by-line audited rebuttal + buyback signal vs. Delayed earnings Q&A |
| **3. GEO Poisoning & AI-Search Hijack** | 2027 AI-Search Reputation | Competitor-seeded fake reviews polluting high-authority RAG sources (ChatGPT / Perplexity / Doubao / DeepSeek) | Traditional press release vs. Structured schema-marked FAQ & authoritative third-party citations |

---

## Quick Start (< 3 Minutes, Zero Docker)

### 1. Start the Backend Engine
```bash
cd backend
uv venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
uvicorn prismtwin.api.app:app --reload --port 8000
```

### 2. Start the Interactive Wargame UI
```bash
cd frontend
pnpm install
pnpm dev
```
Open `http://localhost:3000` — switch seamlessly between **English** and **中文**, inject Blue Team responses mid-crisis, compare strategies side-by-side, and inspect P10/P50/P90 fan charts.

---

## Open-Core Roadmap

- **PrismTwin OSS (Apache-2.0)**: Zero-dependency local simulation kernel, 3-tier population engine, For-You RecSys & GEO RAG simulator, Monte Carlo ensemble runner, Plague Inc.-style interactive UI, and 3 built-in scenarios.
- **PrismTwin Cloud / Enterprise**: Real-time compliant OSINT & multimodal short-video funnel, 2-hour Particle Filter live data assimilation, real-human micro-pulse calibration panels, custom industry behavioral LoRAs, and air-gapped on-prem deployment.

---

## Compliance & Safety

PrismTwin is strictly a **closed defensive simulation sandbox**. It contains **no outbound posting or social-media automation connectors**, and all generated simulation artifacts carry mandatory synthetic-content watermarks (`synthetic_watermark: true`, aligned with C2PA & GB 45438-2025).
