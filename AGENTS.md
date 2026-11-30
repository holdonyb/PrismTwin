# AGENTS.md — PrismTwin Local Agent Policy

## Project Overview

**PrismTwin** is an Open-Core **Counterfactual Narrative Wind Tunnel & Cognitive Digital Twin Engine**.
It simulates how narratives, rumors, coordinated AI swarms, and AI-search (GEO) poisoning propagate through algorithm-driven social platforms (For-You feeds + social graphs), outputting **Monte Carlo Ensemble probability fan charts (P10 / P50 / P90)** rather than brittle single-trajectory forecasts.

## Core Architecture & Stack

- **Backend (`backend/`)**: Python 3.11+, FastAPI, Pydantic v2, NumPy, SQLite (zero external DB / Docker / Zep hard dependencies for OSS v0.1).
- **Frontend (`frontend/`)**: Next.js (App Router), React, TypeScript, TailwindCSS, bilingual EN/ZH UI with Plague Inc.-style interactive wargaming telemetry.
- **LLM Gateway (`backend/prismtwin/llm/`)**: OpenAI-compatible BYOK client (supports DeepSeek, OpenAI, Gemini, local Ollama) with deterministic offline heuristic fallback so every scenario & test runs cleanly at $0 cost without API keys.

## Non-Negotiable Safety & Open-Core Invariants

1. **Pure Defensive Sandbox**: NEVER implement outbound write/posting connectors to real social platforms (X, Weibo, TikTok, Reddit, etc.). PrismTwin is strictly a closed simulation wind tunnel.
2. **Mandatory Synthetic Watermarking**: All simulated posts, comments, and exported reports must carry explicit synthetic-simulation markers (`synthetic_watermark: true`, `GB 45438-2025` / C2PA compatible metadata).
3. **Zero Unlicensed Domestic Scrapers**: Never add anti-bot bypass or reverse-engineered app scrapers. Commercial live feeds belong strictly to compliant APIs / licensed connectors in the enterprise layer.
4. **Ensemble Over Oracle**: Never present a single simulation run as a deterministic prophecy. UI and API outputs must always expose multi-branch ensemble quantiles (`p10`, `p50`, `p90`) and explicit scenario assumptions.
5. **Frontend Copy Hygiene**: All visible UI strings must be clean product copy in both English and Chinese. No debug notes, TODOs, or planning commentary in rendered UI.

## Local Development & Verification Commands

### Backend (from `E:\work\PrismTwin\backend`)
```powershell
uv venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
.\.venv\Scripts\pytest.exe -q
.\.venv\Scripts\uvicorn.exe prismtwin.api.app:app --reload --port 8000
```

### Frontend (from `E:\work\PrismTwin\frontend`)
```powershell
pnpm install
pnpm dev
pnpm build
```
