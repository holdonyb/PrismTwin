"""FastAPI server for PrismTwin v0.2 with GZip compression, LRU caching, and non-blocking SQLite writes."""

from __future__ import annotations

from collections import OrderedDict
import os
from pathlib import Path
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from prismtwin import __version__
from prismtwin.engine.benchmark import run_benchmark_suite
from prismtwin.engine.simulator import compare_strategies, run_ensemble_simulation
from prismtwin.harness.coupled_runner import run_agentic_counterfactual_test
from prismtwin.harness.vertex_client import DEFAULT_INTERPRETER_MODEL, DEFAULT_VERTEX_LOCATION, get_llm_client
from prismtwin.llm.router import enrich_posts_with_byok, interrogate_agent_persona
from prismtwin.models import (
    BenchmarkSuiteReport,
    CompareRequest,
    CompareResult,
    CustomTestRequest,
    CustomTestResult,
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

# Bounded LRU response cache for deterministic runs (< 1 ms repeat latency)
_SIM_CACHE: OrderedDict[tuple, SimulationResult] = OrderedDict()
_BENCH_CACHE: BenchmarkSuiteReport | None = None
_MAX_CACHE = 128

app = FastAPI(
    title="PrismTwin Counterfactual Narrative Wind Tunnel API",
    version=__version__,
    description="Zero-dependency 10k-100k Multi-Agent Monte Carlo Simulation & GEO Pollution Wargaming API.",
)

app.add_middleware(GZipMiddleware, minimum_size=1024)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _cache_key(req: SimulationRequest) -> tuple:
    return (
        req.scenario_id,
        req.strategy_id,
        req.trigger_tick,
        req.population_size,
        req.ensemble_size,
        req.ticks,
        round(req.red_swarm_multiplier, 3),
        round(req.for_you_weight, 3),
        req.seed,
    )


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "version": "0.5.0-agentic",
        "sandbox_mode": "defensive_closed_only",
        "max_population": 100_000,
        "agent_harness": {
            "provider": "gcp_vertex_ai",
            "location": DEFAULT_VERTEX_LOCATION,
            "model": DEFAULT_INTERPRETER_MODEL,
            "vertex_enabled": get_llm_client().vertex_enabled(),
        },
        "perf_features": ["vertex_parallel_council", "simd_float32", "multithread_ensemble", "gzip", "lru_cache"],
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
async def api_run_simulation(req: SimulationRequest, bg: BackgroundTasks) -> SimulationResult:
    use_byok = bool(req.byok and req.byok.enabled and req.byok.api_key.strip())
    key = _cache_key(req)
    if not use_byok and key in _SIM_CACHE:
        _SIM_CACHE.move_to_end(key)
        cached = _SIM_CACHE[key]
        return cached

    try:
        result = run_ensemble_simulation(req)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    if use_byok and req.byok:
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
    else:
        _SIM_CACHE[key] = result
        if len(_SIM_CACHE) > _MAX_CACHE:
            _SIM_CACHE.popitem(last=False)

    bg.add_task(store.save_run, result)
    return result


@app.post("/api/simulations/compare", response_model=CompareResult)
def api_compare_strategies(req: CompareRequest, bg: BackgroundTasks) -> CompareResult:
    try:
        result = compare_strategies(req)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    for run in result.runs:
        bg.add_task(store.save_run, run)
    return result


@app.post("/api/simulations/interrogate", response_model=InterrogateResponse)
async def api_interrogate(req: InterrogateRequest) -> InterrogateResponse:
    return await interrogate_agent_persona(req)


@app.post("/api/simulations/custom_test", response_model=CustomTestResult)
async def api_custom_test(req: CustomTestRequest, bg: BackgroundTasks) -> CustomTestResult:
    try:
        res = await run_agentic_counterfactual_test(req)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    bg.add_task(store.save_run, res.custom_run)
    return res


@app.get("/api/benchmarks", response_model=BenchmarkSuiteReport)
def api_benchmarks() -> BenchmarkSuiteReport:
    global _BENCH_CACHE
    if _BENCH_CACHE is None:
        _BENCH_CACHE = run_benchmark_suite(population_size=10_000, ensemble_size=12)
    return _BENCH_CACHE


@app.get("/api/runs")
def api_list_runs(limit: int = 20) -> list[dict]:
    return store.list_recent_runs(limit=min(max(limit, 1), 100))


@app.get("/api/runs/{run_id}", response_model=SimulationResult)
def api_get_run(run_id: str) -> SimulationResult:
    run = store.get_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run not found: {run_id}")
    return run
