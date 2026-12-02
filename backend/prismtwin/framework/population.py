"""3-Tier + 64-Micro-Persona + CSR Social Graph Population Registry supporting 10k-100k+ agents."""

from __future__ import annotations

from dataclasses import dataclass, field
import numpy as np

from prismtwin.framework.csr_graph import CSRSocialGraph, build_csr_social_graph
from prismtwin.framework.micro_personas import CorrelatedPersonaColumns, synthesize_correlated_personas
from prismtwin.models import BilingualText, ScenarioConfig

ARCHETYPE_SPECS: dict[str, dict] = {
    "Skeptic": {
        "label": BilingualText(en="Skeptics & Critics", zh="质疑派 / 维权敏感群"),
        "interest": np.array([0.80, 0.50, 0.65, 0.85, 0.45, 0.25, 0.85, 0.70], dtype=np.float32),
        "base_sentiment": -0.22,
        "susceptibility": 0.72,
        "confirm_radius": 0.55,
        "x": 22.0,
        "y": 28.0,
    },
    "MemeMaker": {
        "label": BilingualText(en="Meme & Viral Creators", zh="玩梗乐子人 / 二创放大器"),
        "interest": np.array([0.45, 0.30, 0.55, 0.90, 0.98, 0.20, 0.65, 0.60], dtype=np.float32),
        "base_sentiment": -0.05,
        "susceptibility": 0.84,
        "confirm_radius": 0.70,
        "x": 52.0,
        "y": 20.0,
    },
    "Loyalist": {
        "label": BilingualText(en="Brand Loyalists", zh="核心死忠粉 / 护盘群"),
        "interest": np.array([0.65, 0.40, 0.80, 0.50, 0.40, 0.82, 0.20, 0.90], dtype=np.float32),
        "base_sentiment": 0.52,
        "susceptibility": 0.35,
        "confirm_radius": 0.42,
        "x": 80.0,
        "y": 32.0,
    },
    "PanicTrader": {
        "label": BilingualText(en="Retail Traders & Risk Desks", zh="情绪散户 / 敏感资金"),
        "interest": np.array([0.40, 0.98, 0.55, 0.82, 0.40, 0.65, 0.70, 0.55], dtype=np.float32),
        "base_sentiment": -0.10,
        "susceptibility": 0.88,
        "confirm_radius": 0.65,
        "x": 26.0,
        "y": 72.0,
    },
    "FactChecker": {
        "label": BilingualText(en="Tech Analysts & Fact-Checkers", zh="硬核考据派 / 行业分析师"),
        "interest": np.array([0.85, 0.75, 0.95, 0.25, 0.20, 0.90, 0.15, 0.75], dtype=np.float32),
        "base_sentiment": 0.08,
        "susceptibility": 0.45,
        "confirm_radius": 0.80,
        "x": 76.0,
        "y": 74.0,
    },
    "Opportunist": {
        "label": BilingualText(en="Silent Mainstream & Undecided", zh="沉默吃瓜大多数 / 潜在买家"),
        "interest": np.array([0.60, 0.45, 0.50, 0.55, 0.60, 0.55, 0.45, 0.85], dtype=np.float32),
        "base_sentiment": 0.02,
        "susceptibility": 0.52,
        "confirm_radius": 0.60,
        "x": 50.0,
        "y": 54.0,
    },
}

ARCHETYPE_NAMES: list[str] = list(ARCHETYPE_SPECS.keys())


@dataclass
class Tier1AnchorAgent:
    """High-leverage media outlet, industry KOL, short-seller, or official account."""

    agent_id: str
    handle: str
    archetype: str
    credibility: float
    reach_multiplier: float
    stance: float
    memory: list[str] = field(default_factory=list)

    def observe(self, event_summary: str, stance_delta: float) -> None:
        self.stance = float(np.clip(self.stance + stance_delta, -1.0, 1.0))
        self.memory.append(event_summary)
        if len(self.memory) > 6:
            self.memory.pop(0)


@dataclass
class Tier2ExpressiveCohort:
    """Mid-tier active commenters & meme makers (9.5% of population)."""

    count: int
    arch_ids: np.ndarray
    belief: np.ndarray
    susceptibility: np.ndarray
    fatigue: np.ndarray


@dataclass
class SharedPopulationSubstrate:
    """
    Read-only population census, 64-micro-persona manifold, and CSR Social Graph
    built ONCE per ensemble run and shared zero-copy across Monte Carlo threads.
    """

    total_size: int
    tier2_count: int
    tier3_count: int
    personas: CorrelatedPersonaColumns
    csr_graph: CSRSocialGraph
    base_belief: np.ndarray  # (N3,) float32
    base_susceptibility: np.ndarray  # (N3,) float32
    base_confirm_radius: np.ndarray  # (N3,) float32
    topic_affinity: np.ndarray  # (N3,) float32
    t2_arch: np.ndarray  # (N2,) int8
    t2_base_belief: np.ndarray  # (N2,) float32
    t2_susc: np.ndarray  # (N2,) float32


@dataclass
class Tier3VectorPopulation:
    """
    Vectorized float32 + CSR-linked state for up to 100,000+ individual agents.
    Each agent i has correlated 64-micro-persona attributes, explicit CSR friend edges,
    and discrete 6-action state tracking.
    """

    count: int
    arch_ids: np.ndarray  # (N,) int8
    personas: CorrelatedPersonaColumns
    csr_graph: CSRSocialGraph
    belief: np.ndarray  # (N,) float32 in [-1, 1]
    belief_initial: np.ndarray  # (N,) float32
    susceptibility: np.ndarray  # (N,) float32
    confirm_radius: np.ndarray  # (N,) float32
    exposed: np.ndarray  # (N,) bool
    fatigue: np.ndarray  # (N,) float32
    topic_affinity: np.ndarray  # (N,) float32
    last_action: np.ndarray  # (N,) uint8 in [0..5]
    wake_tick: np.ndarray  # (N,) int8
    wake_source: np.ndarray  # (N,) uint8: 0=seed, 1=for_you, 2=csr_friend


def build_shared_substrate(
    scenario: ScenarioConfig,
    total_size: int,
    seed: int,
) -> SharedPopulationSubstrate:
    """Build correlated 64-micro-persona columns and CSR Scale-Free Social Graph once per run."""
    rng = np.random.default_rng(seed + 104729)
    raw_w = np.array([scenario.population_marginals.get(k, 0.1) for k in ARCHETYPE_NAMES], dtype=np.float64)
    probs = np.clip(raw_w, 0.02, 1.0)
    probs /= probs.sum()

    tier2_n = max(50, int(total_size * 0.095))
    tier3_n = max(400, total_size - tier2_n - 6)

    t2_arch = rng.choice(len(ARCHETYPE_NAMES), size=tier2_n, p=probs).astype(np.int8)
    t2_belief = np.empty(tier2_n, dtype=np.float32)
    t2_susc = np.empty(tier2_n, dtype=np.float32)

    t3_arch = rng.choice(len(ARCHETYPE_NAMES), size=tier3_n, p=probs).astype(np.int8)
    t3_interest = np.empty((tier3_n, 8), dtype=np.float32)
    t3_belief = np.empty(tier3_n, dtype=np.float32)
    t3_susc = np.empty(tier3_n, dtype=np.float32)
    t3_radius = np.empty(tier3_n, dtype=np.float32)

    trust_offset = float((scenario.initial_trust - 65.0) / 150.0)
    for idx, name in enumerate(ARCHETYPE_NAMES):
        spec = ARCHETYPE_SPECS[name]
        m2 = t2_arch == idx
        c2 = int(m2.sum())
        if c2 > 0:
            t2_belief[m2] = np.clip(
                spec["base_sentiment"] + trust_offset + rng.normal(0.0, 0.18, size=c2),
                -1.0,
                1.0,
            ).astype(np.float32)
            t2_susc[m2] = np.clip(spec["susceptibility"] + rng.normal(0.0, 0.08, size=c2), 0.1, 1.0).astype(np.float32)

        m3 = t3_arch == idx
        c3 = int(m3.sum())
        if c3 > 0:
            t3_interest[m3] = np.clip(spec["interest"] + rng.normal(0.0, 0.08, size=(c3, 8)), 0.05, 1.0).astype(
                np.float32
            )
            t3_belief[m3] = np.clip(
                spec["base_sentiment"] + trust_offset + rng.normal(0.0, 0.16, size=c3),
                -1.0,
                1.0,
            ).astype(np.float32)
            t3_susc[m3] = np.clip(spec["susceptibility"] + rng.normal(0.0, 0.07, size=c3), 0.1, 1.0).astype(np.float32)
            t3_radius[m3] = np.clip(spec["confirm_radius"] + rng.normal(0.0, 0.06, size=c3), 0.2, 0.95).astype(
                np.float32
            )

    personas = synthesize_correlated_personas(t3_arch, ARCHETYPE_NAMES, scenario.platform_mix, rng)
    csr_graph = build_csr_social_graph(personas, rng)

    topic_vec = np.asarray(scenario.topic_vector, dtype=np.float32)
    norms = np.linalg.norm(t3_interest, axis=1) * (float(np.linalg.norm(topic_vec)) + 1e-8)
    affinity = np.clip((t3_interest @ topic_vec) / np.maximum(norms, 1e-6), 0.0, 1.0).astype(np.float32)

    return SharedPopulationSubstrate(
        total_size=total_size,
        tier2_count=tier2_n,
        tier3_count=tier3_n,
        personas=personas,
        csr_graph=csr_graph,
        base_belief=t3_belief,
        base_susceptibility=t3_susc,
        base_confirm_radius=t3_radius,
        topic_affinity=affinity,
        t2_arch=t2_arch,
        t2_base_belief=t2_belief,
        t2_susc=t2_susc,
    )


@dataclass
class PopulationRegistry:
    total_size: int
    tier1_anchors: list[Tier1AnchorAgent]
    tier2_cohort: Tier2ExpressiveCohort
    tier3_vector: Tier3VectorPopulation

    @classmethod
    def from_substrate(
        cls,
        substrate: SharedPopulationSubstrate,
        scenario: ScenarioConfig,
        rng: np.random.Generator,
    ) -> "PopulationRegistry":
        tier1_templates = [
            ("kol_auditor", "@indep_auditor_lab", "FactChecker", 0.90, 2.4, 0.12),
            ("kol_meme", "@meme_archiver_99", "MemeMaker", 0.55, 2.8, -0.18),
            ("kol_skeptic", "@consumer_watchdog", "Skeptic", 0.72, 2.1, -0.35),
            ("kol_trader", "@alpha_desk_live", "PanicTrader", 0.78, 2.5, -0.15),
            ("kol_loyalist", "@tech_insider_pro", "Loyalist", 0.68, 1.9, 0.48),
            ("kol_mainstream", "@daily_brief_news", "Opportunist", 0.85, 3.0, 0.02),
        ]
        anchors = [
            Tier1AnchorAgent(
                agent_id=aid,
                handle=handle,
                archetype=arch,
                credibility=cred,
                reach_multiplier=reach,
                stance=float(np.clip(stance + rng.normal(0.0, 0.08), -1.0, 1.0)),
            )
            for aid, handle, arch, cred, reach, stance in tier1_templates
        ]

        n3 = substrate.tier3_count
        n2 = substrate.tier2_count

        # Per-world independent noise on initial belief & exposure
        world_jitter = rng.normal(0.0, 0.06, size=n3).astype(np.float32)
        belief_init = np.clip(substrate.base_belief + world_jitter, -1.0, 1.0).astype(np.float32)
        belief = belief_init.copy()

        exposed = rng.random(n3, dtype=np.float32) < np.float32(scenario.initial_panic / 140.0)
        wake_tick = np.where(exposed, np.int8(0), np.int8(-1)).astype(np.int8)
        wake_source = np.zeros(n3, dtype=np.uint8)

        t2_belief = np.clip(
            substrate.t2_base_belief + rng.normal(0.0, 0.06, size=n2).astype(np.float32),
            -1.0,
            1.0,
        )

        return cls(
            total_size=substrate.total_size,
            tier1_anchors=anchors,
            tier2_cohort=Tier2ExpressiveCohort(
                count=n2,
                arch_ids=substrate.t2_arch,
                belief=t2_belief,
                susceptibility=substrate.t2_susc,
                fatigue=np.zeros(n2, dtype=np.float32),
            ),
            tier3_vector=Tier3VectorPopulation(
                count=n3,
                arch_ids=substrate.personas.arch_ids,
                personas=substrate.personas,
                csr_graph=substrate.csr_graph,
                belief=belief,
                belief_initial=belief_init,
                susceptibility=substrate.base_susceptibility,
                confirm_radius=substrate.base_confirm_radius,
                exposed=exposed,
                fatigue=np.zeros(n3, dtype=np.float32),
                topic_affinity=substrate.topic_affinity,
                last_action=np.zeros(n3, dtype=np.uint8),
                wake_tick=wake_tick,
                wake_source=wake_source,
            ),
        )

    @classmethod
    def build_from_scenario(
        cls,
        scenario: ScenarioConfig,
        total_size: int,
        rng: np.random.Generator,
    ) -> "PopulationRegistry":
        seed = int(rng.integers(1, 1_000_000))
        sub = build_shared_substrate(scenario, total_size, seed)
        return cls.from_substrate(sub, scenario, rng)
