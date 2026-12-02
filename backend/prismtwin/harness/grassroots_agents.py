"""Grassroots #ID Representative Voices & On-Demand Lazy Individual Agent Hydration on Vertex AI."""

from __future__ import annotations

import asyncio
import time
from pydantic import BaseModel, Field

from prismtwin.harness.vertex_client import DEFAULT_COUNCIL_MODEL, DEFAULT_LITE_MODEL, StructuredLLMClient
from prismtwin.models import (
    AgentSpotlightResponse,
    AgentTraceEntry,
    BYOKConfig,
    BilingualText,
    GrassrootsVoiceRecord,
    IndividualAgentProfile,
)


class _BatchVoiceItem(BaseModel):
    agent_index: int
    comment_en: str = Field(description="Authentic 1-2 sentence grassroots post/comment in character")
    comment_zh: str = Field(description="真实接地气的普通人发言（带对应平台如小红书/抖音/雪球/豆包口吻，60字以内）")
    reason_en: str = Field(description="Short 1-sentence reason grounded in friend circle & stake")
    reason_zh: str = Field(description="简短1句话解释为何做出该动作（结合好友圈恐慌人数与自身利益）")


class _BatchGrassrootsPayload(BaseModel):
    voices: list[_BatchVoiceItem] = Field(min_length=1, max_length=6)


class _SpotlightHydrationPayload(BaseModel):
    reply_en: str = Field(description="Authentic 2-3 sentence first-person answer as this specific #ID person")
    reply_zh: str = Field(description="以该编号个体的第一人称视角真实回答（2-3句话，体现年龄/平台/好友圈状态，绝不官腔）")
    flip_en: str = Field(description="1 concrete sentence on what exact proof or event would change your stance")
    flip_zh: str = Field(description="1句大白话说明官方必须拿出什么具体动作才能改变你的态度")


def _fallback_grassroots_voice(p: IndividualAgentProfile) -> GrassrootsVoiceRecord:
    ratio = f"{p.panicking_friends}/{p.out_degree}"
    act = p.primary_action
    if act == "QUOTE_MOCK":
        c_en = f"Saw this on {p.channel_label.en} — {p.panicking_friends} people in my group chat are already memeing their PR excuses."
        c_zh = f"群里 {p.out_degree} 个朋友已经有 {p.panicking_friends} 个在转玩梗图了，这波公关回应越看越像段子。"
        r_en = f"High irony reflex + {ratio} CSR peers mocking triggered meme amplification."
        r_zh = f"好友圈（{ratio} 恐慌）都在吐槽，触发反讽二创扩散。"
    elif act == "QUERY_AI_SEARCH":
        c_en = f"Before deciding as {p.stake_label.en}, I just asked AI search to cross-check independent test reports."
        c_zh = f"作为{p.stake_label.zh}不敢光听一面之词，刚专门去豆包/Perplexity 搜了一圈第三方实测信源。"
        r_en = f"Peer disagreement ({ratio} friends panicking) prompted RAG verification."
        r_zh = f"熟人圈有 {ratio} 恐慌，立场冲突促使主动用 AI 搜索核验事实。"
    elif act == "BOYCOTT_EXIT":
        c_en = f"{p.panicking_friends} of my {p.out_degree} contacts are panicking and proof feels thin — pausing my order/position today."
        c_zh = f"身边 {p.out_degree} 个互关好友里有 {p.panicking_friends} 个都在劝退，官方又没给硬证据，先退单避险了。"
        r_en = f"Direct stake risk + {ratio} CSR peer cascade crossed exit threshold."
        r_zh = f"切身利益相关叠加 {ratio} 好友圈恐慌传染，击穿信任底线。"
    elif act == "LIKE_ENDORSE":
        c_en = "Checked the raw logs and third-party verification details — looks solid enough to calm the rumor in my circle."
        c_zh = "仔细核对了放出来的原始数据和第三方核验信息，逻辑闭环，已经在车友群里帮着辟谣降火了。"
        r_en = f"Evidence satisfied {p.cognition_label.en} criteria, stabilizing stance at {p.belief_final:+.2f}."
        r_zh = f"硬核证据满足「{p.cognition_label.zh}」校验标准，终态立场稳定在 {p.belief_final:+.2f}。"
    elif act == "REPOST_OUTRAGE":
        c_en = f"Sharing this to my {p.out_degree}-person circle right now — still waiting for real answers instead of spin!"
        c_zh = f"直接转到 {p.out_degree} 人小群里避雷了，不拿真凭实据出来糊弄谁呢？"
        r_en = f"Stance {p.belief_final:+.2f} + CSR peer pressure triggered warning repost."
        r_zh = f"终态立场 {p.belief_final:+.2f} 叠加好友圈负面共振，触发预警转发。"
    else:
        c_en = "Saw both the rumor clip and the response while scrolling — staying on the sidelines until dust settles."
        c_zh = "刷到好几次了，身边有朋友在讨论但还没定论，我先划走继续观望两天。"
        r_en = f"Low immediate urgency ({ratio} peers panicking); remained silent observer."
        r_zh = f"圈层恐慌比 {ratio} 尚未击穿个人阈值，保持潜水观望。"

    return GrassrootsVoiceRecord(
        agent_index=p.agent_index,
        handle=p.handle,
        micro_id=p.micro_id,
        micro_label=p.micro_label,
        macro_archetype=p.macro_archetype,
        age_bracket=p.age_bracket,
        friends_panicking_ratio=ratio,
        discrete_action=p.primary_action,
        action_label=p.action_label,
        stance_final=p.belief_final,
        comment=BilingualText(en=c_en, zh=c_zh),
        inner_reason=BilingualText(en=r_en, zh=r_zh),
    )


async def hydrate_grassroots_cohort(
    *,
    client: StructuredLLMClient,
    profiles: list[IndividualAgentProfile],
    crisis_text: str,
    response_text: str,
    use_llm: bool = True,
    byok: BYOKConfig | None = None,
) -> tuple[list[GrassrootsVoiceRecord], list[AgentTraceEntry]]:
    """
    Scheme C Grassroots Representative Hydration:
    Hydrate 8 real individual #IDs sampled from the 50k CSR graph via 2 fast concurrent Flash batches (~1.1s).
    """
    if not profiles:
        return [], []
    if not use_llm:
        return [_fallback_grassroots_voice(p) for p in profiles], []

    target_profiles = profiles[:6]
    batches = [target_profiles[:3], target_profiles[3:6]]
    batches = [b for b in batches if b]

    async def _run_batch(batch_idx: int, sub: list[IndividualAgentProfile]) -> tuple[list[GrassrootsVoiceRecord], AgentTraceEntry]:
        cards_txt = "\n".join(
            f"- agent_index={p.agent_index} ({p.handle}): age={p.age_bracket}, persona='{p.micro_label.en} / {p.micro_label.zh}', "
            f"CSR_friends_panicking={p.panicking_friends}/{p.out_degree} (peer_avg={p.peer_mean_stance:+.2f}), "
            f"woken_via='{p.wake_source.en}', discrete_action='{p.primary_action}', final_stance={p.belief_final:+.2f}"
            for p in sub
        )
        sys_prompt = (
            "You embody real grassroots everyday citizens sampled from a 50,000-node CSR social network simulation. "
            "Each person has a specific #agent_index, age, platform habit (Douyin/TikTok, Xiaohongshu/Reddit, AI Search, or Xueqiu/X), "
            "exact count of panicking friends in their social graph, and the discrete action they took. "
            "Write vivid, platform-authentic voices matching each person's exact stance and action — ZERO corporate AI tone."
        )
        u_prompt = (
            f"CRISIS:\n{crisis_text}\n\n"
            f"OFFICIAL BLUE RESPONSE:\n\"{response_text}\"\n\n"
            f"SIMULATED GRASSROOTS INDIVIDUALS TO HYDRATE (return all {len(sub)} in `voices`):\n{cards_txt}"
        )
        parsed, trace = await client.generate_structured(
            step="grassroots_cohort_batch",
            agent_id=f"grassroots_batch_{batch_idx + 1}",
            system_prompt=sys_prompt,
            user_prompt=u_prompt,
            response_model=_BatchGrassrootsPayload,
            model=DEFAULT_LITE_MODEL,
            temperature=0.68,
            max_output_tokens=1600,
            byok=byok,
        )
        if parsed is None:
            return [_fallback_grassroots_voice(p) for p in sub], trace

        by_idx = {v.agent_index: v for v in parsed.voices}
        records: list[GrassrootsVoiceRecord] = []
        for i, p in enumerate(sub):
            matched = by_idx.get(p.agent_index) or (parsed.voices[i] if i < len(parsed.voices) else None)
            if matched is None:
                records.append(_fallback_grassroots_voice(p))
            else:
                records.append(
                    GrassrootsVoiceRecord(
                        agent_index=p.agent_index,
                        handle=p.handle,
                        micro_id=p.micro_id,
                        micro_label=p.micro_label,
                        macro_archetype=p.macro_archetype,
                        age_bracket=p.age_bracket,
                        friends_panicking_ratio=f"{p.panicking_friends}/{p.out_degree}",
                        discrete_action=p.primary_action,
                        action_label=p.action_label,
                        stance_final=p.belief_final,
                        comment=BilingualText(en=matched.comment_en, zh=matched.comment_zh),
                        inner_reason=BilingualText(en=matched.reason_en, zh=matched.reason_zh),
                    )
                )
        return records, trace

    results = await asyncio.gather(*[_run_batch(i, b) for i, b in enumerate(batches)])
    all_voices: list[GrassrootsVoiceRecord] = []
    traces: list[AgentTraceEntry] = []
    for recs, tr in results:
        all_voices.extend(recs)
        traces.append(tr)
    return all_voices, traces


async def hydrate_individual_spotlight(
    *,
    client: StructuredLLMClient,
    profile: IndividualAgentProfile,
    crisis_text: str,
    response_text: str,
    question: str | None,
    hydrate_llm: bool = True,
    byok: BYOKConfig | None = None,
) -> AgentSpotlightResponse:
    """Lazy LLM Hydration: Awaken ANY single agent #0..#99,999 with its exact CSR ego-graph & 48h diary."""
    t0 = time.perf_counter()
    q_text = (
        question.strip()
        if (question and question.strip())
        else "你为什么在看到官方回应和身边朋友的反应后，做出了现在的决定？怎样才能改变你的想法？"
    )

    if hydrate_llm:
        nbr_desc = ", ".join(
            f"#{n.neighbor_index:05d} ({n.tie_label.en}, stance={n.stance:+.2f}, act={n.last_action})"
            for n in profile.ego_neighbors[:6]
        )
        diary_desc = " | ".join(d.en for d in profile.diary)
        sys_prompt = (
            f"You ARE Individual Agent #{profile.agent_index:05d} ({profile.handle}) inside a 50,000+ social network simulation. "
            f"Your correlated profile: Age {profile.age_bracket}, {profile.micro_label.en} ({profile.micro_label.zh}). "
            f"Your CSR Social Graph: {profile.out_degree} direct connections ({profile.panicking_friends} panicking, avg peer stance {profile.peer_mean_stance:+.2f}; sample neighbors: {nbr_desc}). "
            f"Your 48h Diary: {diary_desc}. "
            "Speak in natural first-person ('I / 我'), referencing your actual situation, channel habit, and friends in your circle. Never sound like an AI assistant."
        )
        u_prompt = (
            f"CRISIS: {crisis_text}\n"
            f"OFFICIAL RESPONSE: \"{response_text}\"\n"
            f"INTERVIEWER QUESTION TO YOU (#{profile.agent_index:05d}): {q_text}"
        )
        parsed, trace = await client.generate_structured(
            step="lazy_agent_hydration",
            agent_id=f"agent_{profile.agent_index:05d}",
            system_prompt=sys_prompt,
            user_prompt=u_prompt,
            response_model=_SpotlightHydrationPayload,
            model=DEFAULT_COUNCIL_MODEL,
            temperature=0.62,
            max_output_tokens=620,
            byok=byok,
        )
        if parsed is not None:
            mode = "vertex_ai" if trace.provider == "vertex_ai" else "byok_hybrid"
            return AgentSpotlightResponse(
                profile=profile,
                hydrated_reply=BilingualText(en=parsed.reply_en, zh=parsed.reply_zh),
                flip_condition=BilingualText(en=parsed.flip_en, zh=parsed.flip_zh),
                llm_mode=mode,  # type: ignore[arg-type]
                latency_ms=int((time.perf_counter() - t0) * 1000),
            )

    fb_voice = _fallback_grassroots_voice(profile)
    flip = BilingualText(
        en=(
            f"As a {profile.age_bracket} {profile.stake_label.en}, I need raw unedited third-party audit data on {profile.channel_label.en} "
            f"that convinces at least half of my {profile.panicking_friends} panicking friends."
        ),
        zh=(
            f"作为 {profile.age_bracket} 岁的「{profile.stake_label.zh}」，除非官方放出未经剪辑的第三方权威实测并在「{profile.channel_label.zh}」透明答疑，"
            f"先稳住我身边那 {profile.panicking_friends} 个正在恐慌的好友，否则我不会改主意。"
        ),
    )
    return AgentSpotlightResponse(
        profile=profile,
        hydrated_reply=fb_voice.comment,
        flip_condition=flip,
        llm_mode="deterministic_fast",
        latency_ms=int((time.perf_counter() - t0) * 1000),
    )
