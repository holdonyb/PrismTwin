"""PrismTwin CLI: headless simulation runner, JSONL replay exporter, and DARPA benchmark."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from prismtwin.engine.benchmark import run_benchmark_suite
from prismtwin.engine.simulator import run_ensemble_simulation
from prismtwin.models import SimulationRequest


def main() -> None:
    parser = argparse.ArgumentParser(prog="prismtwin", description="PrismTwin Counterfactual Narrative Wind Tunnel CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    bench_p = sub.add_parser("bench", help="Run DARPA SocialSim-aligned historical backtest benchmarks")
    bench_p.add_argument("--population", type=int, default=10_000)
    bench_p.add_argument("--ensemble", type=int, default=16)

    run_p = sub.add_parser("run", help="Run a headless multi-agent ensemble simulation")
    run_p.add_argument("--scenario", required=True)
    run_p.add_argument("--strategy", required=True)
    run_p.add_argument("--population", type=int, default=10_000)
    run_p.add_argument("--ensemble", type=int, default=16)
    run_p.add_argument("--ticks", type=int, default=24)
    run_p.add_argument("--out", type=str, default="")

    args = parser.parse_args()

    if args.command == "bench":
        report = run_benchmark_suite(population_size=args.population, ensemble_size=args.ensemble)
        print(f"PrismTwin v{report.version} — DARPA SocialSim Backtest Benchmark")
        print("-" * 72)
        for c in report.cases:
            print(
                f"[{c.case_id}] EMD={c.emd_reach:.4f} | DTW={c.dtw_panic:.2f} | "
                f"Pearson r={c.pearson_r_panic:.3f} | Brier={c.brier_escalation:.4f} | "
                f"BandCov={c.p10_p90_coverage_pct:.1f}%"
            )
        print("-" * 72)
        print(
            f"AVG: EMD={report.avg_emd:.4f} | DTW={report.avg_dtw:.2f} | "
            f"Pearson r={report.avg_pearson_r:.3f} | Brier={report.avg_brier:.4f}"
        )
    elif args.command == "run":
        res = run_ensemble_simulation(
            SimulationRequest(
                scenario_id=args.scenario,
                strategy_id=args.strategy,
                population_size=args.population,
                ensemble_size=args.ensemble,
                ticks=args.ticks,
            )
        )
        print(
            f"Run {res.run_id} | {res.population_size:,} agents x {res.ensemble_size} worlds "
            f"in {res.summary.elapsed_ms}ms | P90 Panic={res.summary.peak_panic_p90}% | "
            f"Final Trust={res.summary.final_trust_p50} | GEO Pollution={res.summary.final_geo_pollution_p50}%"
        )
        if args.out:
            out_path = Path(args.out)
            out_path.parent.mkdir(parents=True, exist_ok=True)
            with out_path.open("w", encoding="utf-8") as f:
                for pt in res.timeline:
                    f.write(json.dumps(pt.model_dump(), ensure_ascii=False) + "\n")
            print(f"Exported JSONL timeline replay to {out_path}")


if __name__ == "__main__":
    main()
