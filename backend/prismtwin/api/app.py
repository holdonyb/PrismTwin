"""FastAPI server for PrismTwin v0.6 with CSR Graph, Policy Distillation, and Individual #ID Spotlight API."""

from __future__ import annotations

from collections import OrderedDict
import os
from pathlib import Path
from fastapi import BackgroundTasks, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import StreamingResponse

from prismtwin import __version__
from prismtwin.engine.benchmark import run_benchmark_suite
from prismtwin.engine.simulator import compare_strategies, run_ensemble_simulation
from prismtwin.framework.snapshot_cache import (
    build_individual_profile,
    find_agent_index_by_action,
    get_world_snapshot,
)
from prismtwin.harness.coupled_runner import (
    run_agentic_counterfactual_test,
    stream_ndjson_custom_test,
)
from prismtwin.harness.grassroots_agents import hydrate_individual_spotlight
from prismtwin.harness.vertex_client import (
    DEFAULT_INTERPRETER_MODEL,
    DEFAULT_LITE_MODEL,
    DEFAULT_VERTEX_LOCATION,
    get_llm_client,
)
from prismtwin.llm.router import enrich_posts_with_byok, interrogate_agent_persona
from prismtwin.models import (
    AgentSpotlightRequest,
    AgentSpotlightResponse,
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

_SIM_CACHE: OrderedDict[tuple, SimulationResult] = OrderedDict()
_BENCH_CACHE: BenchmarkSuiteReport | None = None
_MAX_CACHE = 128

class _StreamSafeGZipMiddleware:
    """Bypass GZip buffering on real-time NDJSON streaming endpoints for 0ms chunk flush."""

    def __init__(self, app_inner) -> None:
        self.app_inner = app_inner
        self.gzip = GZipMiddleware(app_inner, minimum_size=1024)

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] == "http" and scope.get("path", "").endswith("_stream"):
            await self.app_inner(scope, receive, send)
        else:
            await self.gzip(scope, receive, send)


app = FastAPI(
    title="PrismTwin Counterfactual Narrative Wind Tunnel API",
    version="0.6.1",
    description="Billion-Architecture CSR Social Graph + Gemini 3.5 Policy Distillation + Real-Time NDJSON Stream API.",
)

app.add_middleware(_StreamSafeGZipMiddleware)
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
        "version": "0.6.1-gemini35-stream",
        "sandbox_mode": "defensive_closed_only",
        "max_population": 100_000,
        "micro_personas": 64,
        "discrete_actions": 6,
        "social_graph": "csr_scale_free_homophily",
        "agent_harness": {
            "provider": "gcp_vertex_ai",
            "location": DEFAULT_VERTEX_LOCATION,
            "model": DEFAULT_INTERPRETER_MODEL,
            "lite_model": DEFAULT_LITE_MODEL,
            "vertex_enabled": get_llm_client().vertex_enabled(),
        },
        "perf_features": [
            "csr_spmv_reduceat",
            "64_persona_policy_distillation",
            "grassroots_batch_hydration",
            "lazy_agent_id_spotlight",
            "multithread_ensemble",
            "gzip",
        ],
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
        if get_world_snapshot(cached.run_id) is not None:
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


@app.post("/api/simulations/agent_spotlight", response_model=AgentSpotlightResponse)
async def api_agent_spotlight(req: AgentSpotlightRequest) -> AgentSpotlightResponse:
    """
    Lazy Individual #ID Hydration Endpoint:
    Inspect ANY individual agent #0..#(N-1) with its correlated 64-micro-persona card,
    real CSR friend connections, 48h discrete action diary, and live Vertex AI 1-on-1 interview.
    """
    try:
        scenario = get_scenario(req.scenario_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    snap = get_world_snapshot(req.run_id)
    if snap is None:
        valid_ids = {s.id for s in scenario.strategies}
        strat_id = req.strategy_id if req.strategy_id in valid_ids else scenario.strategies[0].id
        rebuilt = run_ensemble_simulation(
            SimulationRequest(
                scenario_id=scenario.id,
                strategy_id=strat_id,
                trigger_tick=req.trigger_tick,
                population_size=req.population_size,
                ensemble_size=4,
                ticks=24,
                seed=req.seed,
            )
        )
        snap = get_world_snapshot(rebuilt.run_id)
        if snap is None:
            raise HTTPException(status_code=500, detail="Failed to materialize population snapshot")

    target_idx = find_agent_index_by_action(
        snap,
        req.filter_action,
        offset=req.sample_offset,
        fallback_index=req.agent_index,
    )
    profile = build_individual_profile(snap, target_idx, max_neighbors=8)
    resp_text = (
        req.custom_response_text.strip()
        if (req.custom_response_text and req.custom_response_text.strip())
        else next(
            (s.description.zh for s in scenario.strategies if s.id == req.strategy_id),
            scenario.strategies[0].description.zh,
        )
    )
    crisis_text = f"{scenario.seed_narrative.zh} ({scenario.seed_narrative.en})"

    return await hydrate_individual_spotlight(
        client=get_llm_client(),
        profile=profile,
        crisis_text=crisis_text,
        response_text=resp_text,
        question=req.question,
        hydrate_llm=req.hydrate_llm,
        byok=req.byok,
    )


@app.post("/api/simulations/custom_test", response_model=CustomTestResult)
async def api_custom_test(req: CustomTestRequest, bg: BackgroundTasks) -> CustomTestResult:
    try:
        res = await run_agentic_counterfactual_test(req)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    bg.add_task(store.save_run, res.custom_run)
    return res


@app.post("/api/simulations/custom_test_stream")
async def api_custom_test_stream(req: CustomTestRequest) -> StreamingResponse:
    """Real-time NDJSON progress & incremental telemetry stream for instant UI feedback."""
    try:
        get_scenario(req.scenario_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return StreamingResponse(
        stream_ndjson_custom_test(req),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/benchmarks", response_model=BenchmarkSuiteReport)
def api_benchmarks() -> BenchmarkSuiteReport:
    global _BENCH_CACHE
    if _BENCH_CACHE is None:
        _BENCH_CACHE = run_benchmark_suite(population_size=5_000, ensemble_size=8)
    return _BENCH_CACHE


@app.get("/api/runs")
def api_list_runs() -> list[dict]:
    return store.list_recent_runs(limit=25)


@app.get("/api/runs/{run_id}", response_model=SimulationResult)
def api_get_run(run_id: str) -> SimulationResult:
    found = store.get_run(run_id)
    if not found:
        raise HTTPException(status_code=404, detail=f"Run '{run_id}' not found")
    return found
