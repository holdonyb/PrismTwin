"""Light Society & MIT AgentTorch Online Surrogate Policy Distiller on GCP Vertex AI."""

from __future__ import annotations

import numpy as np
from pydantic import BaseModel, Field

from prismtwin.framework.micro_personas import (
    compile_deterministic_policy_matrix,
    micro_persona_coords,
)
from prismtwin.harness.vertex_client import DEFAULT_INTERPRETER_MODEL, StructuredLLMClient
from prismtwin.models import (
    AgentTraceEntry,
    BYOKConfig,
    BilingualText,
    BlueStrategyOption,
    DistilledPolicySummary,
    DraftAnatomy,
    ScenarioConfig,
)


class _DistilledPolicyPayload(BaseModel):
    """Factorized conditional logit shifts across 4 Stake × 4 Channel × 4 Cognition axes = 64 Micro-Personas."""

    # Length-4 arrays corresponding to [CoreStakeholder, ActiveEvaluator, RivalSpectator, CasualBystander]
    stake_endorse: list[float] = Field(min_length=4, max_length=4)
    stake_outrage: list[float] = Field(min_length=4, max_length=4)
    stake_mock: list[float] = Field(min_length=4, max_length=4)
    stake_ai_query: list[float] = Field(min_length=4, max_length=4)
    stake_boycott: list[float] = Field(min_length=4, max_length=4)

    # Length-4 channel expressiveness multipliers: [ShortVideo, DeepCommunity, AISearchRAG, MarketFeed]
    channel_expressiveness: list[float] = Field(min_length=4, max_length=4)
    # Length-4 cognitive skepticism shifts: [Analytical, Reactive, IronyMeme, SocialProof]
    cognition_hostility_shift: list[float] = Field(min_length=4, max_length=4)

    peer_cascade_gain: float = Field(ge=0.15, le=0.85)
    rulebook_en: str
    rulebook_zh: str
    most_hostile_en: str
    most_hostile_zh: str
    most_receptive_en: str
    most_receptive_zh: str


_DISTILLER_SYSTEM_PROMPT = """You are the Online Behavioral Policy Distiller inside PrismTwin (modeled on Light Society & MIT AgentTorch).
Instead of simulating 1 person, you act as the Teacher Model that compiles a Conditional Behavioral Policy Tensor for 50,000+ heterogeneous agents across 64 Micro-Personas:
- 4 Stake Groups: [0=Current Owners/Holders, 1=In-Market Buyers/Evaluators, 2=Rival Fans/Drama Seekers, 3=Casual Scrollers]
- 4 Habitat Channels: [0=Short-Video TikTok/Douyin, 1=Peer Community RedNote/Reddit, 2=AI Search Doubao/Perplexity, 3=Market/Tech Feed]
- 4 Cognitive Styles: [0=Forensic Analytical, 1=Risk-Averse Reactive, 2=Ironic Meme, 3=Peer-Consensus SocialProof]

Given the active crisis and the user's exact response draft:
1. Output logit shift vectors in [-1.4, +1.4] for each of the 4 Stake groups on:
   - stake_endorse (LIKE_ENDORSE)
   - stake_outrage (REPOST_OUTRAGE)
   - stake_mock (QUOTE_MOCK)
   - stake_ai_query (QUERY_AI_SEARCH — spikes when claims are ambiguous or safety-critical!)
   - stake_boycott (BOYCOTT_EXIT — spikes when buyers/holders feel stonewalled or deceived!)
2. Output channel_expressiveness in [0.6, 1.5] for the 4 channels, and cognition_hostility_shift in [-1.0, +1.0] (+ means more hostile/mocking, - means calmed by proof).
3. Output peer_cascade_gain in [0.15, 0.85] (higher when ambiguity or outrage makes people rely heavily on CSR friend-circle panic).
Be ruthlessly realistic: corporate evasion, manual-blaming, or legal takedown threats MUST spike stake_mock, stake_outrage, and stake_boycott."""


def _fallback_distillation(
    strategy: BlueStrategyOption,
    scenario: ScenarioConfig,
    anatomy: DraftAnatomy,
) -> tuple[list[list[float]], float, DistilledPolicySummary]:
    mat = compile_deterministic_policy_matrix(strategy, scenario)
    peer_gain = round(float(np.clip(0.32 + 0.003 * anatomy.streisand_risk_score, 0.20, 0.72)), 3)

    if anatomy.streisand_risk_score >= 55:
        rule = BilingualText(
            en="Defensive/censorship framing triggers high QUOTE_MOCK on Short-Video & BOYCOTT_EXIT among In-Market Buyers.",
            zh="强硬删帖/甩锅措辞在短视频与玩梗圈触发高强度二创群嘲（QUOTE_MOCK），并推高准买家退单避雷（BOYCOTT_EXIT）概率。",
        )
        hostile = BilingualText(
            en="Rival Spectators & Ironic Short-Video Creators",
            zh="竞品乐子党 · 短视频流 · 反讽玩梗型",
        )
        receptive = BilingualText(
            en="Core Loyalists in Closed Peer Circles",
            zh="现车主利益方 · 深度社区 · 圈层从众型",
        )
    elif anatomy.evidence_score >= 58:
        rule = BilingualText(
            en="Verifiable telemetry & audit proof activate LIKE_ENDORSE among Analytical cohorts and suppress BOYCOTT_EXIT.",
            zh="可核验原始数据与第三方审计激活硬核考据群体的点赞背书（LIKE_ENDORSE），显著压降准买家 AI 搜索恐慌与退单率。",
        )
        hostile = BilingualText(
            en="Hardcore Rival Drama Seekers (Short-Video)",
            zh="竞品拥趸 · 短视频流 · 反讽玩梗型",
        )
        receptive = BilingualText(
            en="In-Market Evaluators & Forensic Analysts",
            zh="现车主/准买家 · AI搜索与深度社区 · 硬核考据型",
        )
    else:
        rule = BilingualText(
            en="Low-evidence PR language drives heavy QUERY_AI_SEARCH verification and CSR peer-circle hesitation.",
            zh="缺乏硬数据的公关套话促使准买家大量转向豆包/Perplexity 检索核实（QUERY_AI_SEARCH），受熟人圈恐慌传染显著。",
        )
        hostile = BilingualText(
            en="Risk-Averse In-Market Buyers & Skeptics",
            zh="在途准买家 · 深度社区 · 情绪防御型",
        )
        receptive = BilingualText(
            en="Casual Feed Scrollers (Low Stake)",
            zh="泛众刷流路人 · 圈层从众型",
        )

    summary = DistilledPolicySummary(
        micro_persona_count=64,
        action_space_size=6,
        peer_cascade_gain=peer_gain,
        rulebook_summary=rule,
        most_hostile_segment=hostile,
        most_receptive_segment=receptive,
    )
    return mat.tolist(), peer_gain, summary


async def run_policy_distiller_agent(
    *,
    client: StructuredLLMClient,
    crisis_text: str,
    response_text: str,
    scenario: ScenarioConfig,
    base_strategy: BlueStrategyOption,
    anatomy: DraftAnatomy,
    byok: BYOKConfig | None = None,
) -> tuple[list[list[float]], float, DistilledPolicySummary, AgentTraceEntry]:
    """Compile an event-specific 64x6 Micro-Persona Behavioral Policy Tensor via Vertex AI."""
    user_prompt = (
        f"SCENARIO: {scenario.title.en} / {scenario.title.zh}\n"
        f"CRISIS NARRATIVE:\n{crisis_text}\n\n"
        f"BLUE TEAM EXACT RESPONSE DRAFT:\n\"{response_text}\"\n\n"
        "Distill the factorized conditional behavioral policy shifts for the 64 micro-personas."
    )
    parsed, trace = await client.generate_structured(
        step="policy_distiller_64",
        agent_id="surrogate_distiller",
        system_prompt=_DISTILLER_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_model=_DistilledPolicyPayload,
        model=DEFAULT_INTERPRETER_MODEL,
        temperature=0.25,
        max_output_tokens=1050,
        byok=byok,
    )
    if parsed is None:
        mat_list, gain, summ = _fallback_distillation(base_strategy, scenario, anatomy)
        return mat_list, gain, summ, trace

    base_mat = compile_deterministic_policy_matrix(base_strategy, scenario)
    distilled = base_mat.copy()

    for mid in range(64):
        s, ch, cg = micro_persona_coords(mid)
        ch_mult = float(np.clip(parsed.channel_expressiveness[ch], 0.55, 1.55))
        cg_host = float(np.clip(parsed.cognition_hostility_shift[cg], -1.1, 1.1))

        # Apply Teacher LLM factorized policy logits onto [IGNORE, ENDORSE, OUTRAGE, MOCK, AI_QUERY, BOYCOTT]
        distilled[mid, 1] += 0.68 * float(np.clip(parsed.stake_endorse[s], -1.5, 1.5)) * ch_mult - 0.25 * cg_host
        distilled[mid, 2] += 0.68 * (float(np.clip(parsed.stake_outrage[s], -1.5, 1.5)) + 0.35 * cg_host) * ch_mult
        distilled[mid, 3] += 0.68 * (float(np.clip(parsed.stake_mock[s], -1.5, 1.5)) + 0.40 * cg_host) * ch_mult
        distilled[mid, 4] += 0.72 * float(np.clip(parsed.stake_ai_query[s], -1.5, 1.5))
        distilled[mid, 5] += 0.68 * (float(np.clip(parsed.stake_boycott[s], -1.5, 1.5)) + 0.30 * cg_host)

    distilled = np.clip(distilled, -3.5, 3.5)
    peer_gain = round(float(np.clip(parsed.peer_cascade_gain, 0.15, 0.85)), 3)
    summary = DistilledPolicySummary(
        micro_persona_count=64,
        action_space_size=6,
        peer_cascade_gain=peer_gain,
        rulebook_summary=BilingualText(en=parsed.rulebook_en, zh=parsed.rulebook_zh),
        most_hostile_segment=BilingualText(en=parsed.most_hostile_en, zh=parsed.most_hostile_zh),
        most_receptive_segment=BilingualText(en=parsed.most_receptive_en, zh=parsed.most_receptive_zh),
    )
    return distilled.round(4).tolist(), peer_gain, summary, trace
