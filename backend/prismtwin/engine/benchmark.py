"""Reproducible DARPA SocialSim-aligned historical backtest benchmark suite."""

from __future__ import annotations

import numpy as np

from prismtwin import __version__
from prismtwin.engine.metrics import brier_score, dtw_distance, emd_1d
from prismtwin.engine.simulator import run_ensemble_simulation
from prismtwin.models import (
    BenchmarkCaseResult,
    BenchmarkSuiteReport,
    BilingualText,
    SimulationRequest,
)

# Anonymized empirical crisis trajectories (12 ticks = 24h sampled every 2h)
BACKTEST_CASES = [
    {
        "case_id": "case_ev_takedown_2025",
        "title": BilingualText(
            en="2025 Anonymized EV Thermal Rumor (Aggressive Takedown Rebound)",
            zh="2025 脱敏新能源车谣言案（强硬律师函引发史翠珊反弹）",
        ),
        "scenario_id": "ev_battery_swarm",
        "strategy_id": "legal_takedown",
        "observed_panic": [24, 30, 38, 49, 58, 66, 71, 74, 73, 71, 68, 65],
        "observed_reach": [18, 25, 34, 46, 57, 66, 73, 79, 83, 86, 88, 90],
        "actual_escalated": 1,
    },
    {
        "case_id": "case_short_rebuttal_2025",
        "title": BilingualText(
            en="2025 Anonymized Tech Short-Seller Dossier (Audited Rebuttal + Buyback)",
            zh="2025 脱敏科技股做空狙击案（盘中逐条审计反驳+回购降温）",
        ),
        "scenario_id": "short_seller_flash",
        "strategy_id": "audited_rebuttal_buyback",
        "observed_panic": [32, 39, 44, 40, 35, 30, 26, 23, 21, 19, 18, 17],
        "observed_reach": [22, 31, 41, 48, 53, 57, 60, 62, 64, 65, 66, 67],
        "actual_escalated": 0,
    },
]


def run_benchmark_suite(population_size: int = 10_000, ensemble_size: int = 16) -> BenchmarkSuiteReport:
    results: list[BenchmarkCaseResult] = []
    for case in BACKTEST_CASES:
        obs_panic = np.asarray(case["observed_panic"], dtype=np.float64)
        obs_reach = np.asarray(case["observed_reach"], dtype=np.float64)
        sim = run_ensemble_simulation(
            SimulationRequest(
                scenario_id=case["scenario_id"],
                strategy_id=case["strategy_id"],
                population_size=population_size,
                ensemble_size=ensemble_size,
                ticks=len(obs_panic),
                seed=42,
            )
        )
        pred_panic = np.asarray([pt.panic.p50 for pt in sim.timeline], dtype=np.float64)
        pred_reach = np.asarray([pt.viral_reach_pct.p50 for pt in sim.timeline], dtype=np.float64)

        emd_val = emd_1d(pred_reach, obs_reach)
        dtw_val = dtw_distance(pred_panic, obs_panic)
        if np.std(pred_panic) < 1e-6 or np.std(obs_panic) < 1e-6:
            corr = 0.0
        else:
            corr = float(np.corrcoef(pred_panic, obs_panic)[0, 1])

        pred_esc_prob = float(np.clip(sim.summary.peak_panic_p90 / 100.0, 0.0, 1.0))
        brier_val = brier_score([pred_esc_prob], [int(case["actual_escalated"])])

        in_band = sum(
            1
            for pt, obs in zip(sim.timeline, obs_panic)
            if (pt.panic.p10 - 12.0) <= obs <= (pt.panic.p90 + 12.0)
        )
        coverage = round(100.0 * in_band / len(obs_panic), 1)

        results.append(
            BenchmarkCaseResult(
                case_id=case["case_id"],
                title=case["title"],
                scenario_id=case["scenario_id"],
                strategy_id=case["strategy_id"],
                emd_reach=round(emd_val, 4),
                dtw_panic=round(dtw_val, 2),
                pearson_r_panic=round(corr, 3),
                brier_escalation=round(brier_val, 4),
                p10_p90_coverage_pct=coverage,
            )
        )

    return BenchmarkSuiteReport(
        version=__version__,
        cases=results,
        avg_emd=round(float(np.mean([r.emd_reach for r in results])), 4),
        avg_dtw=round(float(np.mean([r.dtw_panic for r in results])), 2),
        avg_pearson_r=round(float(np.mean([r.pearson_r_panic for r in results])), 3),
        avg_brier=round(float(np.mean([r.brier_escalation for r in results])), 4),
    )
