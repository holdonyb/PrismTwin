"""End-to-end tests for PrismTwin v0.2 framework, 100k stress test, DARPA benchmarks, and FastAPI."""

from __future__ import annotations

from fastapi.testclient import TestClient

from prismtwin.api.app import app
from prismtwin.engine.benchmark import run_benchmark_suite
from prismtwin.engine.metrics import brier_score, dtw_distance, emd_1d
from prismtwin.engine.simulator import compare_strategies, run_ensemble_simulation
from prismtwin.models import CompareRequest, SimulationRequest
from prismtwin.scenarios.catalog import list_scenarios


def test_builtin_scenarios_complete() -> None:
    scenarios = list_scenarios()
    assert len(scenarios) >= 3
    ids = {s.id for s in scenarios}
    assert {"ev_battery_swarm", "short_seller_flash", "geo_search_poisoning"}.issubset(ids)
    for sc in scenarios:
        assert abs(sum(sc.population_marginals.values()) - 1.0) < 1e-6
        assert len(sc.strategies) == 4


def test_ensemble_quantiles_streisand_and_frames() -> None:
    takedown = run_ensemble_simulation(
        SimulationRequest(
            scenario_id="ev_battery_swarm",
            strategy_id="legal_takedown",
            population_size=10_000,
            ensemble_size=16,
            ticks=24,
            seed=42,
        )
    )
    teardown = run_ensemble_simulation(
        SimulationRequest(
            scenario_id="ev_battery_swarm",
            strategy_id="engineering_teardown",
            population_size=10_000,
            ensemble_size=16,
            ticks=24,
            seed=42,
        )
    )

    assert takedown.synthetic_watermark is True
    assert all(p.synthetic_watermark for p in takedown.sample_posts)
    assert len(takedown.cluster_frames) == 24
    assert len(takedown.geo_sources) >= 2
    for pt in takedown.timeline:
        assert pt.panic.p10 <= pt.panic.p50 <= pt.panic.p90
        assert pt.trust.p10 <= pt.trust.p50 <= pt.trust.p90
        assert pt.geo_pollution_pct.p10 <= pt.geo_pollution_pct.p50 <= pt.geo_pollution_pct.p90

    assert takedown.summary.streisand_probability > 40.0
    assert teardown.summary.streisand_probability < 15.0
    assert takedown.summary.peak_panic_p90 > teardown.summary.peak_panic_p90 + 10.0
    assert teardown.summary.final_trust_p50 > takedown.summary.final_trust_p50 + 10.0


def test_100k_massive_agent_scale() -> None:
    """Verify 100,000 individual float32 agents run smoothly in under 5 seconds."""
    res = run_ensemble_simulation(
        SimulationRequest(
            scenario_id="short_seller_flash",
            strategy_id="audited_rebuttal_buyback",
            population_size=100_000,
            ensemble_size=4,
            ticks=16,
            seed=101,
        )
    )
    assert res.population_size == 100_000
    assert res.summary.elapsed_ms < 5000
    assert len(res.cluster_frames) == 16


def test_geo_structured_defense_beats_pr_blast() -> None:
    cmp = compare_strategies(
        CompareRequest(
            scenario_id="geo_search_poisoning",
            strategy_ids=["do_nothing", "pr_press_release", "structured_geo_counter"],
            population_size=5_000,
            ensemble_size=12,
            ticks=24,
            seed=7,
        )
    )
    assert cmp.recommended_strategy_id == "structured_geo_counter"
    by_id = {r.strategy_id: r for r in cmp.runs}
    assert (
        by_id["structured_geo_counter"].summary.final_geo_pollution_p50
        < by_id["pr_press_release"].summary.final_geo_pollution_p50 - 15.0
    )


def test_darpa_metrics_and_benchmark_suite() -> None:
    assert emd_1d([0.5, 0.5], [0.5, 0.5]) == 0.0
    assert emd_1d([1.0, 0.0], [0.0, 1.0]) > 0.4
    assert dtw_distance([1.0, 2.0, 3.0], [1.0, 2.0, 3.0]) == 0.0
    assert brier_score([0.9, 0.1], [1, 0]) < 0.02

    report = run_benchmark_suite(population_size=5_000, ensemble_size=8)
    assert len(report.cases) == 2
    assert report.avg_emd < 0.25


def test_fastapi_endpoints_interrogation_and_persistence() -> None:
    client = TestClient(app)
    h = client.get("/api/health")
    assert h.status_code == 200
    assert h.json()["max_population"] == 100_000

    run_resp = client.post(
        "/api/simulations/run",
        json={
            "scenario_id": "short_seller_flash",
            "strategy_id": "audited_rebuttal_buyback",
            "population_size": 10000,
            "ensemble_size": 8,
            "ticks": 24,
        },
    )
    assert run_resp.status_code == 200
    run_id = run_resp.json()["run_id"]
    assert len(run_resp.json()["cluster_frames"]) == 24

    fetched = client.get(f"/api/runs/{run_id}")
    assert fetched.status_code == 200
    assert fetched.json()["run_id"] == run_id

    inter = client.post(
        "/api/simulations/interrogate",
        json={
            "scenario_id": "ev_battery_swarm",
            "strategy_id": "legal_takedown",
            "archetype": "MemeMaker",
            "question": "Why did you start reposting after the legal notice?",
            "avg_sentiment": -0.65,
            "panic_pct": 72.0,
            "streisand_probability": 81.0,
        },
    )
    assert inter.status_code == 200
    assert inter.json()["synthetic_watermark"] is True
    assert "zh" in inter.json()["answer"]

    bench = client.get("/api/benchmarks")
    assert bench.status_code == 200
    assert len(bench.json()["cases"]) == 2
