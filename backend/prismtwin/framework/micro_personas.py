"""MatrAIx & AgentTorch-inspired 64 Correlated Micro-Personas and 6-Action Policy Compiler."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from prismtwin.models import BilingualText, BlueStrategyOption, ScenarioConfig

# 4 x 4 x 4 = 64 Fine-Grained Micro-Personas
STAKE_SPECS: list[dict] = [
    {
        "id": "core_stakeholder",
        "label": BilingualText(en="Current Owners & Holders", zh="现车主 / 持仓利益方"),
        "proof_sens": 1.35,
        "panic_sens": 1.15,
    },
    {
        "id": "active_evaluator",
        "label": BilingualText(en="In-Market Buyers & Evaluators", zh="在途准买家 / 观望资金"),
        "proof_sens": 1.25,
        "panic_sens": 1.30,
    },
    {
        "id": "rival_spectator",
        "label": BilingualText(en="Rival Fans & Drama Seekers", zh="竞品拥趸 / 吃瓜乐子党"),
        "proof_sens": 0.65,
        "panic_sens": 1.25,
    },
    {
        "id": "casual_bystander",
        "label": BilingualText(en="Casual Feed Scrollers", zh="泛众刷流路人"),
        "proof_sens": 0.90,
        "panic_sens": 0.85,
    },
]

CHANNEL_SPECS: list[dict] = [
    {
        "id": "short_video",
        "tag": "dy",
        "label": BilingualText(en="Short-Video Feed (TikTok/Douyin)", zh="短视频流 (抖音/TikTok)"),
    },
    {
        "id": "deep_community",
        "tag": "xhs",
        "label": BilingualText(en="Peer Community (RedNote/Reddit)", zh="深度种草社区 (小红书/知乎)"),
    },
    {
        "id": "ai_search_rag",
        "tag": "ai",
        "label": BilingualText(en="AI Answer Engine (Doubao/Perplexity)", zh="AI搜索引擎 (豆包/Perplexity)"),
    },
    {
        "id": "market_feed",
        "tag": "fin",
        "label": BilingualText(en="Market & Tech Desk (X/Xueqiu)", zh="财经科技快讯 (雪球/X)"),
    },
]

COGNITION_SPECS: list[dict] = [
    {
        "id": "analytical",
        "label": BilingualText(en="Forensic & Evidence-Driven", zh="硬核考据型"),
    },
    {
        "id": "reactive",
        "label": BilingualText(en="Risk-Averse & Defensive", zh="情绪防御型"),
    },
    {
        "id": "irony_meme",
        "label": BilingualText(en="Ironic & Meme-Amplifying", zh="反讽玩梗型"),
    },
    {
        "id": "social_proof",
        "label": BilingualText(en="Peer-Consensus Follower", zh="圈层从众型"),
    },
]

AGE_BRACKETS: list[str] = ["18-24", "25-34", "35-44", "45+"]

# 6 Discrete Social Actions executed in the Event Frontier
ACTION_NAMES: list[str] = [
    "IGNORE",
    "LIKE_ENDORSE",
    "REPOST_OUTRAGE",
    "QUOTE_MOCK",
    "QUERY_AI_SEARCH",
    "BOYCOTT_EXIT",
]

ACTION_LABELS: dict[str, BilingualText] = {
    "IGNORE": BilingualText(en="Scrolled Past / Silent", zh="划走观望"),
    "LIKE_ENDORSE": BilingualText(en="Endorsed Official Proof", zh="点赞认同澄清"),
    "REPOST_OUTRAGE": BilingualText(en="Reposted Warning to Circle", zh="转发预警至好友圈"),
    "QUOTE_MOCK": BilingualText(en="Remixed Meme / Sarcastic Quote", zh="二创玩梗群嘲"),
    "QUERY_AI_SEARCH": BilingualText(en="Queried AI Search (RAG Check)", zh="去搜豆包/Perplexity核实"),
    "BOYCOTT_EXIT": BilingualText(en="Cancelled Order / Risk Exit", zh="退单避雷 / 恐慌撤出"),
}

# Correlated conditional priors P(stake | macro_arch), P(channel | macro_arch), P(cognition | macro_arch)
_ARCH_STAKE_PRIORS: dict[str, list[float]] = {
    "Skeptic": [0.32, 0.36, 0.20, 0.12],
    "MemeMaker": [0.08, 0.14, 0.52, 0.26],
    "Loyalist": [0.64, 0.18, 0.04, 0.14],
    "PanicTrader": [0.42, 0.40, 0.08, 0.10],
    "FactChecker": [0.28, 0.34, 0.10, 0.28],
    "Opportunist": [0.14, 0.38, 0.10, 0.38],
}

_ARCH_CHANNEL_PRIORS: dict[str, list[float]] = {
    "Skeptic": [0.34, 0.38, 0.18, 0.10],
    "MemeMaker": [0.62, 0.24, 0.06, 0.08],
    "Loyalist": [0.26, 0.42, 0.14, 0.18],
    "PanicTrader": [0.14, 0.14, 0.18, 0.54],
    "FactChecker": [0.10, 0.30, 0.32, 0.28],
    "Opportunist": [0.38, 0.26, 0.26, 0.10],
}

_ARCH_COGNITION_PRIORS: dict[str, list[float]] = {
    "Skeptic": [0.22, 0.44, 0.16, 0.18],
    "MemeMaker": [0.06, 0.14, 0.64, 0.16],
    "Loyalist": [0.30, 0.18, 0.08, 0.44],
    "PanicTrader": [0.22, 0.48, 0.08, 0.22],
    "FactChecker": [0.74, 0.10, 0.06, 0.10],
    "Opportunist": [0.16, 0.24, 0.12, 0.48],
}


def micro_persona_coords(micro_id: int) -> tuple[int, int, int]:
    s = (micro_id // 16) % 4
    ch = (micro_id // 4) % 4
    cg = micro_id % 4
    return s, ch, cg


def micro_persona_label(micro_id: int) -> BilingualText:
    s, ch, cg = micro_persona_coords(micro_id)
    return BilingualText(
        en=f"{STAKE_SPECS[s]['label'].en} · {CHANNEL_SPECS[ch]['label'].en.split(' (')[0]} · {COGNITION_SPECS[cg]['label'].en}",
        zh=f"{STAKE_SPECS[s]['label'].zh} · {CHANNEL_SPECS[ch]['label'].zh.split(' (')[0]} · {COGNITION_SPECS[cg]['label'].zh}",
    )


@dataclass
class CorrelatedPersonaColumns:
    """Compact columnar representation of N individual correlated personas (< 1.2 MB at N=100k)."""

    count: int
    arch_ids: np.ndarray  # (N,) int8 in [0..5]
    stake_ids: np.ndarray  # (N,) uint8 in [0..3]
    channel_ids: np.ndarray  # (N,) uint8 in [0..3]
    cognition_ids: np.ndarray  # (N,) uint8 in [0..3]
    micro_ids: np.ndarray  # (N,) uint8 in [0..63]
    age_ids: np.ndarray  # (N,) uint8 in [0..3]


def synthesize_correlated_personas(
    arch_ids: np.ndarray,
    arch_names: list[str],
    platform_mix: dict[str, float],
    rng: np.random.Generator,
) -> CorrelatedPersonaColumns:
    """Vectorized conditional dependency-graph synthesis of 64 micro-personas across N individuals."""
    n = int(arch_ids.shape[0])
    stake_ids = np.empty(n, dtype=np.uint8)
    channel_ids = np.empty(n, dtype=np.uint8)
    cognition_ids = np.empty(n, dtype=np.uint8)
    age_ids = np.empty(n, dtype=np.uint8)

    ai_boost = float(platform_mix.get("ai_search", 0.18))
    sv_boost = float(platform_mix.get("short_video", 0.45))

    for idx, name in enumerate(arch_names):
        mask = arch_ids == idx
        cnt = int(mask.sum())
        if cnt == 0:
            continue

        sp = np.asarray(_ARCH_STAKE_PRIORS[name], dtype=np.float64)
        sp /= sp.sum()
        cp = np.asarray(_ARCH_CHANNEL_PRIORS[name], dtype=np.float64)
        cp[0] *= 0.75 + 0.55 * sv_boost
        cp[2] *= 0.70 + 1.40 * ai_boost
        cp /= cp.sum()
        cgp = np.asarray(_ARCH_COGNITION_PRIORS[name], dtype=np.float64)
        cgp /= cgp.sum()

        s_draw = rng.choice(4, size=cnt, p=sp).astype(np.uint8)
        ch_draw = rng.choice(4, size=cnt, p=cp).astype(np.uint8)
        cg_draw = rng.choice(4, size=cnt, p=cgp).astype(np.uint8)

        # Conditional age bracket correlated with stake & channel
        age_p = np.array([0.24, 0.38, 0.26, 0.12], dtype=np.float64)
        if name == "MemeMaker":
            age_p = np.array([0.48, 0.36, 0.12, 0.04], dtype=np.float64)
        elif name in ("PanicTrader", "FactChecker", "Loyalist"):
            age_p = np.array([0.12, 0.42, 0.32, 0.14], dtype=np.float64)
        a_draw = rng.choice(4, size=cnt, p=age_p).astype(np.uint8)

        stake_ids[mask] = s_draw
        channel_ids[mask] = ch_draw
        cognition_ids[mask] = cg_draw
        age_ids[mask] = a_draw

    micro_ids = (stake_ids * np.uint8(16) + channel_ids * np.uint8(4) + cognition_ids).astype(np.uint8)
    return CorrelatedPersonaColumns(
        count=n,
        arch_ids=arch_ids,
        stake_ids=stake_ids,
        channel_ids=channel_ids,
        cognition_ids=cognition_ids,
        micro_ids=micro_ids,
        age_ids=age_ids,
    )


def compile_deterministic_policy_matrix(
    strategy: BlueStrategyOption,
    scenario: ScenarioConfig,
) -> np.ndarray:
    """
    Compile a (64, 6) conditional action logit matrix over the 64 micro-personas and 6 discrete actions:
    [IGNORE, LIKE_ENDORSE, REPOST_OUTRAGE, QUOTE_MOCK, QUERY_AI_SEARCH, BOYCOTT_EXIT].
    If strategy.distilled_policy_matrix was synthesized live by Vertex AI, validate & return it directly.
    """
    if strategy.distilled_policy_matrix and len(strategy.distilled_policy_matrix) == 64:
        arr = np.asarray(strategy.distilled_policy_matrix, dtype=np.float32)
        if arr.shape == (64, 6):
            return arr

    mat = np.zeros((64, 6), dtype=np.float32)
    cred = float(strategy.credibility_boost)
    empathy = float(strategy.empathy_score)
    streisand = float(strategy.streisand_risk)
    geo_auth = float(strategy.geo_authority_boost)
    is_silent = strategy.action_type == "do_nothing"

    for mid in range(64):
        s, ch, cg = micro_persona_coords(mid)
        # Realistic 90-9-1 participation prior: [IGNORE, LIKE_ENDORSE, REPOST_OUTRAGE, QUOTE_MOCK, QUERY_AI_SEARCH, BOYCOTT_EXIT]
        logits = np.array([2.05, -0.65, -0.45, -0.75, -0.25, -0.85], dtype=np.float32)

        # Channel habits
        if ch == 0:  # ShortVideo
            logits[2] += 0.35
            logits[3] += 0.45
        elif ch == 1:  # DeepCommunity
            logits[4] += 0.30
            logits[2] += 0.20
        elif ch == 2:  # AISearchRAG
            logits[4] += 0.95
        elif ch == 3:  # MarketFeed
            logits[5] += 0.45
            logits[1] += 0.20

        # Stake alignment
        if s == 0:  # CoreStakeholder
            logits[1] += 0.45
            logits[5] += 0.35 if cred < 0.25 else -0.35
        elif s == 1:  # ActiveEvaluator
            logits[4] += 0.65
            logits[5] += 0.55 if (cred < 0.35 or is_silent) else -0.45
        elif s == 2:  # RivalSpectator
            logits[3] += 0.75
            logits[2] += 0.40
            logits[1] -= 0.55
        elif s == 3:  # CasualBystander
            logits[0] += 0.65

        # Cognitive style
        if cg == 0:  # Analytical
            logits[1] += 1.25 * max(0.0, cred)
            logits[4] += 0.55 * (1.0 - geo_auth)
            logits[2] += 0.50 if streisand > 0.45 else -0.30
        elif cg == 1:  # Reactive
            logits[2] += 0.55 * (1.0 - max(0.0, empathy))
            logits[5] += 0.60 * (0.6 - cred)
        elif cg == 2:  # IronyMeme
            logits[3] += 1.45 * streisand + (0.35 if cred < 0.3 else -0.45)
        elif cg == 3:  # SocialProof
            logits[0] += 0.25

        if not is_silent:
            logits[1] += 0.85 * cred + 0.35 * empathy
            logits[2] -= 0.65 * cred
            logits[3] += 1.10 * streisand - 0.50 * cred
            logits[4] -= 0.55 * geo_auth
            logits[5] -= 0.75 * cred + 0.25 * empathy

        mat[mid] = logits

    return mat
