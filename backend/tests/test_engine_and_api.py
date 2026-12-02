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

    custom_good = client.post(
        "/api/simulations/custom_test",
        json={
            "scenario_id": "ev_battery_swarm",
            "custom_crisis_text": "网传新款耳机充电仓在机场起火，TikTok播放量暴涨",
            "custom_response_text": "我们已在2小时内公开原始BMS电池日志并邀请第三方检测实验室直播拆解，同时发布官网Schema权威FAQ白皮书并向受影响用户提供无条件赔付。",
            "trigger_tick": 3,
            "population_size": 10000,
            "ensemble_size": 8,
            "use_agent_harness": False,
        },
    )
    assert custom_good.status_code == 200
    cg = custom_good.json()
    assert cg["anatomy"]["evidence_score"] >= 60
    assert cg["panic_delta_p90"] < 0
    assert len(cg["causal_chain"]) == 4

    custom_bad = client.post(
        "/api/simulations/custom_test",
        json={
            "scenario_id": "ev_battery_swarm",
            "custom_response_text": "已委托法务部向全部造谣者发律师函起诉，要求平台立即删帖封号并追究法律责任。",
            "trigger_tick": 3,
            "population_size": 10000,
            "ensemble_size": 8,
            "use_agent_harness": False,
        },
    )
    assert custom_bad.status_code == 200
    cb = custom_bad.json()
    assert cb["anatomy"]["streisand_risk_score"] >= 60
    assert cb["panic_delta_p90"] > cg["panic_delta_p90"] + 15.0
    assert cb["policy_distillation"]["micro_persona_count"] == 64
    assert len(cb["grassroots_voices"]) >= 6
    assert cb["custom_run"]["graph_telemetry"]["num_edges"] > 50_000


def test_csr_graph_invariants_and_individual_spotlight_api() -> None:
    """Verify CSR 600k-class graph topology, 6-action distribution, and arbitrary #ID lazy hydration."""
    client = TestClient(app)
    run_resp = client.post(
        "/api/simulations/run",
        json={
            "scenario_id": "ev_battery_swarm",
            "strategy_id": "engineering_teardown",
            "population_size": 10000,
            "ensemble_size": 6,
            "ticks": 24,
            "seed": 42,
        },
    )
    assert run_resp.status_code == 200
    payload = run_resp.json()
    run_id = payload["run_id"]
    gt = payload["graph_telemetry"]
    assert gt["micro_persona_count"] == 64
    assert gt["num_nodes"] == 10000
    assert gt["num_edges"] >= 90_000
    assert len(payload["spotlight_samples"]) == 8

    # Spotlight inspect arbitrary individual #3842 and #0
    for target_idx in (3842, 0, 8999):
        sp = client.post(
            "/api/simulations/agent_spotlight",
            json={
                "run_id": run_id,
                "scenario_id": "ev_battery_swarm",
                "strategy_id": "engineering_teardown",
                "agent_index": target_idx,
                "population_size": 10000,
                "question": "Why did you make this choice after seeing your friends react?",
                "hydrate_llm": False,
            },
        )
        assert sp.status_code == 200
        sp_json = sp.json()
        assert sp_json["synthetic_watermark"] is True
        prof = sp_json["profile"]
        assert prof["out_degree"] >= 8
        assert len(prof["ego_neighbors"]) >= 4
        assert len(prof["diary"]) == 4
        assert "zh" in sp_json["hydrated_reply"]
        assert "zh" in sp_json["flip_condition"]

    # Test action-filtered #ID lookup (e.g. clicking '转发预警 / REPOST_OUTRAGE')
    sp_act = client.post(
        "/api/simulations/agent_spotlight",
        json={
            "run_id": run_id,
            "scenario_id": "ev_battery_swarm",
            "strategy_id": "engineering_teardown",
            "filter_action": "QUERY_AI_SEARCH",
            "sample_offset": 0,
            "population_size": 10000,
            "hydrate_llm": False,
        },
    )
    assert sp_act.status_code == 200
    assert sp_act.json()["profile"]["primary_action"] == "QUERY_AI_SEARCH"

    # Test real-time NDJSON streaming endpoint
    stream_resp = client.post(
        "/api/simulations/custom_test_stream",
        json={
            "scenario_id": "ev_battery_swarm",
            "custom_response_text": "经过初步了解车主存在分心驾驶，说明书第382页早写清楚了，个别自媒体好自为之。",
            "trigger_tick": 3,
            "population_size": 5000,
            "ensemble_size": 4,
            "use_agent_harness": False,
        },
    )
    assert stream_resp.status_code == 200
    lines = [ln for ln in stream_resp.text.splitlines() if ln.strip()]
    assert len(lines) >= 3
    assert '"event": "complete"' in lines[-1] or '"event":"complete"' in lines[-1]

