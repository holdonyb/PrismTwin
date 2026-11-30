"""FastAPI server for PrismTwin v0.2 Open-Core Wind Tunnel & Multi-Agent Framework."""

from __future__ import annotations

import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from prismtwin import __version__
from prismtwin.engine.benchmark import run_benchmark_suite
from prismtwin.engine.simulator import compare_strategies, run_ensemble_simulation
from prismtwin.llm.router import enrich_posts_with_byok, interrogate_agent_persona
from prismtwin.models import (
    BenchmarkSuiteReport,
    CompareRequest,
    CompareResult,
    InterrogateRequest,
    InterrogateResponse,
    ScenarioConfig,
    SimulationRequest,
    SimulationResult,
)
from prismtwin.scenarios.catalog import get_scenario, list_scenarios, register_custom_scenario
from prismtwin.storage.sqlite_store import SQLiteRunStore

DB_PATH = Path(os.environ.get("PRISMTWIN_DB_PATH", "data/prismtwin.db"))
store = SQLiteRunStore(DB_PATH)

app = FastAPI(
    title="PrismTwin Counterfactual Narrative Wind Tunnel API",
    version=__version__,
    description="Zero-dependency 10k-100k Multi-Agent Monte Carlo Simulation & GEO Pollution Wargaming API.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "version": __version__,
        "sandbox_mode": "defensive_closed_only",
        "max_population": 100_000,
    }


@app.get("/api/scenarios", response_model=list[ScenarioConfig])
def api_list_scenarios() -> list[ScenarioConfig]:
    return list_scenarios()


@app.get("/api/scenarios/{scenario_id}", response_model=ScenarioConfig)
def api_get_scenario(scenario_id: str) -> ScenarioConfig:
    try:
        return get_scenario(scenario_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.post("/api/scenarios/custom", response_model=ScenarioConfig)
def api_register_custom_scenario(scenario: ScenarioConfig) -> ScenarioConfig:
    return register_custom_scenario(scenario)


@app.post("/api/simulations/run", response_model=SimulationResult)
async def api_run_simulation(req: SimulationRequest) -> SimulationResult:
    try:
        result = run_ensemble_simulation(req)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    if req.byok and req.byok.enabled and req.byok.api_key.strip():
        scenario = get_scenario(req.scenario_id)
        strat = next(s for s in scenario.strategies if s.id == req.strategy_id)
        enriched, used_llm, cost = await enrich_posts_with_byok(
            result.sample_posts,
            scenario_title=scenario.title.en,
            strategy_name=strat.name.en,
            byok=req.byok,
        )
        result.sample_posts = enriched
        if used_llm:
            result.summary.llm_mode = "byok_hybrid"
            result.summary.estimated_cost_usd = cost

    store.save_run(result)
    return result


@app.post("/api/simulations/compare", response_model=CompareResult)
def api_compare_strategies(req: CompareRequest) -> CompareResult:
    try:
        result = compare_strategies(req)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    for run in result.runs:
        store.save_run(run)
    return result


@app.post("/api/simulations/interrogate", response_model=InterrogateResponse)
async def api_interrogate(req: InterrogateRequest) -> InterrogateResponse:
    return await interrogate_agent_persona(req)


@app.get("/api/benchmarks", response_model=BenchmarkSuiteReport)
def api_benchmarks() -> BenchmarkSuiteReport:
    return run_benchmark_suite(population_size=10_000, ensemble_size=12)


@app.get("/api/runs")
def api_list_runs(limit: int = 20) -> list[dict]:
    return store.list_recent_runs(limit=min(max(limit, 1), 100))


@app.get("/api/runs/{run_id}", response_model=SimulationResult)
def api_get_run(run_id: str) -> SimulationResult:
    run = store.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run not found: {run_id}")
    return run
