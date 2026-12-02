# PrismTwin v0.6 — Billion-Class Architecture Spec (CSR Graph + 64-Persona Policy Distillation + Lazy Hydration)

## 1. Architectural Motivation
PrismTwin v0.5 coupled 1 Interpreter Agent + 6 Tier-1 KOL Agents on GCP Vertex AI into a 50k–100k `float32` vector array, but relied on a mean-field exposure approximation (`exposed.mean()`) and 6 coarse archetype scalars.

Drawing directly from 2025–2026 planetary/city-scale social simulation architectures:
- **`Light Society` (`arXiv:2506.12078`, 1B agents)**: Mixture-of-Models (MoM), online LLM-to-Surrogate behavioral distillation, Compressed Sparse Row (`CSR`) graph storage, and active event-frontier execution.
- **`MatrAIx` (`arXiv:2608.04205`, 8.3B personas)**: Correlated dependency-graph synthesis of multi-attribute individual persona records.
- **MIT `AgentTorch` (Large Population Models, 8.4M agents)**: Prompt-to-Policy compilation over fine-grained micro-archetypes × local context regimes.
- **CAMEL `OASIS` (1M) & Fudan `SocioVerse` (10M)**: Scale-free core-periphery social networks, endogenous RecSys feedback from discrete user actions, and on-demand LLM instantiation of sampled individuals.

## 2. Four-Layer v0.6 Engine Stack

### Layer 1: Correlated 64-Micro-Persona Population (`framework/micro_personas.py`)
Every individual `#0 .. #(N-1)` receives a correlated multi-attribute card sampled via conditional joint distributions:
- `stake_id` (4): `CoreStakeholder` (现车主/持仓者), `ActiveEvaluator` (准买家/观望资金), `RivalSpectator` (竞品粉/乐子党), `CasualBystander` (泛众路人)
- `channel_id` (4): `ShortVideo` (抖音/TikTok), `DeepCommunity` (小红书/Reddit/知乎), `AISearchRAG` (豆包/Perplexity), `MarketFeed` (雪球/X财经)
- `cognition_id` (4): `Analytical` (硬核考据), `Reactive` (情绪防御), `IronyMeme` (反讽玩梗), `SocialProof` (圈层从众)
- `micro_id = stake_id * 16 + channel_id * 4 + cognition_id` $\in [0, 63]$
- Additional per-agent attributes: `age_bracket`, `macro_arch_id` (`0..5`), `susceptibility`, `confirm_radius`, and CSR `in_degree / out_degree`.

### Layer 2: Vectorized CSR Scale-Free + Homophilic Social Graph (`framework/csr_graph.py`)
- Average degree $\bar{k} = 12$ ($600,000$ directed edges at $N = 50,000$; $1,200,000$ edges at $N = 100,000$).
- Edge mixture:
  - **55% Homophily Small-World Ring Edges**: Connects individuals sorted by `(stake_id, channel_id, cognition_id)` with local clustering.
  - **25% Scale-Free Hub Edges**: Preferential attachment to Pareto-distributed high-centrality influencers.
  - **20% Weak-Tie Bridges**: Cross-circle bridges enabling inter-community contagion cascades.
- Stored in contiguous `int32`/`float32` CSR arrays (`indptr`, `indices`, `weights`, `edge_types`).
- Per-tick neighbor stance & panic aggregation runs in `< 1.5 ms` via single-pass C-level `np.add.reduceat` (`W_csr @ signal`), shared read-only across Monte Carlo threads.

### Layer 3: Vertex AI Online Surrogate Policy Distiller & 6-Action Discrete Frontier (`harness/policy_distiller.py`)
- Vertex AI `gemini-2.5-flash` compiles an event-specific `DistilledPolicyRulebook` in parallel with `Agent 0` and `Council Round 1` (zero extra sequential wait).
- Factorized conditional weights expand into a `(64, 6)` Micro-Persona Discrete Action Policy Tensor over:
  - `0: IGNORE` (划走沉默)
  - `1: LIKE_ENDORSE` (点赞认同澄清)
  - `2: REPOST_OUTRAGE` (愤怒转发扩散)
  - `3: QUOTE_MOCK` (玩梗二创群嘲)
  - `4: QUERY_AI_SEARCH` (检索豆包/Perplexity核实)
  - `5: BOYCOTT_EXIT` (退单/抛售/抵制)
- Active agents in the Event Frontier (woken by `ForYouRecSys` or `CSR` neighbor expressive actions) sample discrete actions at each tick; `REPOST_OUTRAGE` + `QUOTE_MOCK` endogenously drive feed velocity, while `QUERY_AI_SEARCH` endogenously drives `GEORagSimulator` query load.

### Layer 4: Grassroots Representative Voices & Arbitrary `#ID` Lazy LLM Hydration (`harness/grassroots_agents.py`)
- **Grassroots Cohort Voices**: After CSR simulation completes, 8 stratified grassroots individuals (`#ID`s from `0 .. N-1`) with real CSR friend panic counts and discrete actions are hydrated via 2 batched concurrent `gemini-2.5-flash` calls (~1.1s).
- **Arbitrary `#ID` Spotlight (`POST /api/simulations/agent_spotlight`)**: Any agent `0 <= agent_index < N` can be inspected for its full correlated persona card, CSR ego-network neighbors, and 48h action diary, and hydrated on-demand into a live first-person Vertex AI interview.

## 3. Safety & Performance Invariants
- Closed defensive simulation sandbox only; zero external scraping or posting.
- Mandatory `GB-45438-2025/C2PA-SIM` synthetic watermark on all generated grassroots posts and hydrated `#ID` interviews.
- `100,000` agents × `4` worlds × `16` ticks completes in `< 3.5s` on CPU with `< 45 MB` RAM.
