# PrismTwin v0.5 — Hybrid Agentic-SIMD Engine & Vertex AI Agent Harness Specification

> **Date**: 2026-12-02  
> **Core Principle**: **State Machine + Embodied LLM Agents (状态机 + 智能体耦合)**. Never rely on brittle regex alone, and never burn $500 running full LLM loops on 100,000 passive scrollers. Instead, run a fault-tolerant **Vertex AI Multi-Agent Harness** for semantic framing analysis and 2-round Tier-1 KOL/Swarm cross-debate, then inject their structured cognitive impulses directly into the 10k–100k vectorized SIMD Monte Carlo state machine.

---

## 1. Coupled Architecture

```mermaid
flowchart TB
    User["User Free-Form Input<br/>(Crisis Event + Response Draft + Timing)"] --> A0

    subgraph Harness["Vertex AI Agent Harness (backend/prismtwin/harness/)"]
        A0["Agent 0: Semantic Framing Interpreter<br/>(Vertex AI gemini-2.5-flash, JSON Schema)<br/>• Quote-level landmine & strength diagnosis<br/>• 4-lever mechanics + per-archetype impulse priors<br/>• GEO RAG citation impact evaluation"]
        
        R1["Round 1 (T+trigger, Parallel asyncio.gather x6)<br/>6 Embodied Tier-1 Agents:<br/>@consumer_watchdog · @meme_archiver_99 · @indep_auditor_lab<br/>@alpha_desk_live · @tech_insider_pro · @swarm_commander<br/>Read exact draft -> output stance_delta, trigger_quote, monologue, post"]

        R2["Round 2 (T+trigger+4h, Parallel Cross-Debate)<br/>Each agent reads the other 5 agents' Round-1 posts<br/>-> rebuttal, consensus flip, virality push, updated stance"]

        A0 --> R1 --> R2
    end

    R2 --> Compiler["Coupled Impulse Compiler<br/>Maps live Agent debate outcomes -> per-archetype belief pulls,<br/>Streisand trigger probability, For-You virality & GEO authority"]

    Compiler --> SIMD["10,000–100,000 Float32 SIMD Monte Carlo State Machine<br/>(12–16 Perturbed Worlds × Baseline Do-Nothing Counterfactual)"]

    SIMD --> Out["Output:<br/>• Quote-level Landmine & Rewrite Diagnosis<br/>• 2-Round Live Agent Debate Transcript & Private Monologues<br/>• P10/P50/P90 Fan Charts + Baseline Ghost Delta<br/>• Full Harness Telemetry Trace (model, latency_ms, tokens, USD)"]
```

## 2. Vertex AI Model Routing & Zero-Secret Auth (Verified Live 2026-12-02)

- **Auth**: `google.auth.default()` (ADC). On GCP Cloud Run, the service account (`roles/aiplatform.user`) obtains internal tokens automatically with **zero API keys or secrets**. Locally, `gcloud auth application-default login` works out of the box.
- **Model Routing**:
  - `Agent 0 (Interpreter)`: `gemini-2.5-flash` (`us-central1`, co-located with Cloud Run, `thinkingBudget: 0` for <1.2s JSON schema output).
  - `Round 1 & Round 2 (6-Agent Council)`: `gemini-2.5-flash` (`us-central1`) with automatic fallback to `gemini-3.5-flash-lite` (`global`) or user BYOK OpenAI-compatible endpoint.
- **Harness Reliability & Cost Controls**:
  - Strict Pydantic JSON schema validation with automatic repair + zero-crash heuristic fallback;
  - Parallel `asyncio.gather` execution keeps total 13-call multi-agent pipeline (1 Interpreter + 6 Round-1 + 6 Round-2) around **3–6 seconds** and **~$0.002–$0.005 per full run**;
  - Semantic LRU cache keyed on normalized `(scenario_id, crisis_text, response_text)` eliminates redundant Vertex AI calls on repeated runs;
  - Full `HarnessTrace` returned to the UI so every LLM decision, latency, token count, and fallback state is 100% transparent.
