"""Red Team Adaptive AI Swarm Controller (Science 2026 Synthetic Consensus Model)."""

from __future__ import annotations

import numpy as np


class RedSwarmBandit:
    """
    Adaptive adversarial multi-armed bandit coordinating synthetic AI personas across:
    - outrage_amplification
    - synthetic_consensus_flood
    - geo_source_seeding
    """

    TACTICS = ("outrage_amplification", "synthetic_consensus_flood", "geo_source_seeding")

    def __init__(self, base_intensity: float, multiplier: float = 1.0) -> None:
        self.strength = float(np.clip(base_intensity * multiplier, 0.0, 2.0))
        self.tactic_rewards = np.array([0.5, 0.55, 0.45], dtype=np.float64)

    def select_tactic(self, rng: np.random.Generator) -> str:
        if rng.random() < 0.20:
            return str(self.TACTICS[int(rng.integers(0, len(self.TACTICS)))])
        return str(self.TACTICS[int(np.argmax(self.tactic_rewards))])

    def compute_pressure(
        self,
        tick: int,
        blue_active: bool,
        blue_credibility: float,
        streisand_triggered: bool,
        trigger_tick: int,
        rng: np.random.Generator,
    ) -> tuple[float, str]:
        tactic = self.select_tactic(rng)
        decay = float(np.exp(-0.075 * max(0, tick - 4)))
        suppression = 0.0
        if blue_active:
            if blue_credibility > 0.45:
                suppression = 0.52 * blue_credibility * min(1.0, (tick - trigger_tick + 1) / 4.0)
            elif streisand_triggered:
                suppression = -0.35

        pressure = float(np.clip(self.strength * decay * (1.0 - suppression), 0.04, 1.35))
        tactic_idx = self.TACTICS.index(tactic)
        self.tactic_rewards[tactic_idx] = 0.8 * self.tactic_rewards[tactic_idx] + 0.2 * pressure
        return pressure, tactic
