"""High-level simulation facades delegating to the modular WindTunnelEngine framework."""

from __future__ import annotations

from prismtwin.framework.orchestrator import WindTunnelEngine
from prismtwin.models import CompareRequest, CompareResult, SimulationRequest, SimulationResult

_default_engine = WindTunnelEngine()


def run_ensemble_simulation(req: SimulationRequest) -> SimulationResult:
    return _default_engine.run_ensemble(req)


def compare_strategies(req: CompareRequest) -> CompareResult:
    return _default_engine.compare(req)
