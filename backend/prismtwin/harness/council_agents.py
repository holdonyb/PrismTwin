"""Agents 1-6: Parallel Multi-Round Embodied Tier-1 KOL & Red Swarm Council."""

from __future__ import annotations

import asyncio
from pydantic import BaseModel, Field

from prismtwin.harness.vertex_client import DEFAULT_COUNCIL_MODEL, StructuredLLMClient
from prismtwin.models import (
    AgentTraceEntry,
    AgentTurnRecord,
    BYOKConfig,
    BilingualText,
    DraftAnatomy,
)


class _Round1AgentOutput(BaseModel):
    action: str = Field(
        description="One of: meme_mock, repost_attack, factcheck_defend, demand_proof, panic_sell, calm_down, stay_silent"
    )
    stance_after: float = Field(ge=-1.0, le=1.0)
    stance_delta: float = Field(ge=-1.0, le=1.0)
    virality_push: float = Field(ge=0.0, le=1.0)
    trigger_quote: str = Field(description="Exact short phrase from user's draft that triggered your reaction")
    monologue_en: str = Field(description="Concise 1-2 sentence private inner reasoning")
    monologue_zh: str = Field(description="简短1-2句内心真实想法（不要客套）")
    post_en: str = Field(description="Realistic, punchy social media post (under 240 chars)")
    post_zh: str = Field(description="真实接地气的社交媒体公开发言（100字以内，带圈层黑话）")


class _Round2DebateOutput(BaseModel):
    rebuts_handle: str = Field(description="Handle of the Round-1 agent you are reacting to or amplifying")
    action: str = Field(
        description="One of: meme_mock, repost_attack, factcheck_defend, demand_proof, panic_sell, calm_down, stay_silent"
    )
    stance_delta: float = Field(ge=-0.6, le=0.6)
    virality_push: float = Field(ge=0.0, le=1.0)
    monologue_en: str
    monologue_zh: str
    post_en: str
    post_zh: str


COUNCIL_PERSONAS = [
    {
        "agent_id": "kol_skeptic",
        "handle": "@consumer_watchdog",
        "archetype": "Skeptic",
        "role_label": BilingualText(en="Consumer Rights Watchdog", zh="维权质疑大V"),
        "base_stance": -0.45,
        "persona_prompt": (
            "You are @consumer_watchdog, a cynical consumer-rights blogger with 400k followers. "
            "You distrust corporate PR boilerplate and immediately call out evasiveness, victim-blaming, or legal bullying. "
            "You ONLY soften if the company releases verifiable third-party data + real user compensation."
        ),
    },
    {
        "agent_id": "kol_meme",
        "handle": "@meme_archiver_99",
        "archetype": "MemeMaker",
        "role_label": BilingualText(en="Viral Short-Video Remixer", zh="玩梗二创爆款博主"),
        "base_stance": -0.25,
        "persona_prompt": (
            "You are @meme_archiver_99, a viral TikTok/Douyin remixer chasing engagement velocity. "
            "You hunt for arrogant phrasing, 'legal takedowns', or tone-deaf quotes to turn into sarcastic 15s memes. "
            "If the company gives boring transparent raw engineering facts with humility, there is no comedy fuel and your virality_push drops."
        ),
    },
    {
        "agent_id": "kol_auditor",
        "handle": "@indep_auditor_lab",
        "archetype": "FactChecker",
        "role_label": BilingualText(en="Independent Technical Auditor", zh="硬核考据工程师"),
        "base_stance": 0.05,
        "persona_prompt": (
            "You are @indep_auditor_lab, a rigorous independent engineering & forensic analyst respected by journalists and AI search engines. "
            "You ignore emotional hype and PR adjectives. If the user provides verifiable logs, audits, raw numbers, or open teardowns, you defend them credibly; "
            "if they only issue empty denials or legal threats, you publicly warn buyers that data is missing."
        ),
    },
    {
        "agent_id": "kol_trader",
        "handle": "@alpha_desk_live",
        "archetype": "PanicTrader",
        "role_label": BilingualText(en="Event-Driven Market Desk", zh="情绪资金/盘面大V"),
        "base_stance": -0.20,
        "persona_prompt": (
            "You are @alpha_desk_live, a fast-twitch financial commentator tracking retail panic, short-seller narratives, and recall liabilities. "
            "Ambiguity and silence cause you to warn of downside risk; concrete audited numbers, buybacks, or bounded liability calm your desk."
        ),
    },
    {
        "agent_id": "kol_loyalist",
        "handle": "@tech_insider_pro",
        "archetype": "Loyalist",
        "role_label": BilingualText(en="Core Brand Advocate", zh="品牌核心死忠KOL"),
        "base_stance": 0.45,
        "persona_prompt": (
            "You are @tech_insider_pro, a longtime enthusiast who wants to defend the brand — "
            "BUT if the company posts weak boilerplate or heavy-handed censorship, even you get embarrassed and lose conviction."
        ),
    },
    {
        "agent_id": "red_swarm_cmd",
        "handle": "@swarm_commander",
        "archetype": "Opportunist",
        "role_label": BilingualText(en="Red Team Adaptive AI Swarm", zh="红方自适应水军指挥官"),
        "base_stance": -0.85,
        "persona_prompt": (
            "You are @swarm_commander (simulated adversarial Red Team AI Swarm inside a closed defensive wind tunnel). "
            "Your objective is to inspect the Blue Team's draft, find its single weakest sentence or unaddressed doubt, "
            "and coordinate synthetic comment consensus to amplify fear or plant negative citations for AI search engines. "
            "If Blue Team's draft is airtight with third-party proof, admit internally that your attack leverage collapsed."
        ),
    },
]


def _fallback_round1(persona: dict, anatomy: DraftAnatomy, trigger_hour: int) -> AgentTurnRecord:
    arch = persona["archetype"]
    imp = float(anatomy.archetype_impulses.get(arch, 0.0))
    stance_after = max(-1.0, min(1.0, persona["base_stance"] + imp * 0.7))
    if anatomy.streisand_risk_score >= 55 and arch in ("MemeMaker", "Skeptic"):
        action = "meme_mock"
        post_en = "Instead of showing raw proof, they threatened legal takedowns! Archiving everything before it gets scrubbed."
        post_zh = "不拿硬数据反而发律师函威胁？全网已录屏存档，坐等反转！"
        mono_en = "Aggressive legal tone gives huge viral outrage fuel."
        mono_zh = "对方语气太冲又没证据，正是爆款二创素材。"
        v_push = 0.92
    elif anatomy.evidence_score >= 60 and arch in ("FactChecker", "Loyalist", "PanicTrader"):
        action = "factcheck_defend"
        post_en = "The verifiable data & third-party audit commitment directly answers the core allegation. Downside panic looks overdone."
        post_zh = "放出的可验证数据和第三方核验直接打在核心质疑点上，盲目恐慌可以停了。"
        mono_en = "Hard evidence neutralizes the rumor's credibility."
        mono_zh = "有可验证的硬证据，可以站出来理性发声。"
        v_push = 0.35
    else:
        action = "demand_proof"
        post_en = "Read the statement twice — smooth words, zero verifiable telemetry. Still waiting on independent proof."
        post_zh = "通篇公关话术，关键数据一个没给，先观望避雷。"
        mono_en = "Too vague to shift skepticism."
        mono_zh = "回应太虚，不足以打消疑虑。"
        v_push = 0.65

    return AgentTurnRecord(
        round_num=1,
        hour=trigger_hour,
        agent_id=persona["agent_id"],
        handle=persona["handle"],
        archetype=arch,
        role_label=persona["role_label"],
        action=action,
        stance_after=round(stance_after, 3),
        stance_delta=round(imp * 0.7, 3),
        virality_push=v_push,
        trigger_quote="",
        monologue=BilingualText(en=mono_en, zh=mono_zh),
        public_post=BilingualText(en=post_en, zh=post_zh),
    )


async def run_agent_council_debate(
    *,
    client: StructuredLLMClient,
    crisis_text: str,
    response_text: str,
    anatomy: DraftAnatomy | None,
    trigger_tick: int,
    byok: BYOKConfig | None = None,
) -> tuple[list[AgentTurnRecord], list[AgentTraceEntry]]:
    """
    Execute a true 2-round multi-agent council via parallel asyncio.gather:
    - Round 1 (T+trigger): 6 embodied Tier-1 agents react independently to the user's exact words.
    - Round 2 (T+trigger+4h): The 4 most active agents read each other's Round-1 posts and cross-debate!
    """
    trigger_hour = trigger_tick * 2
    traces: list[AgentTraceEntry] = []

    def _safe_anatomy() -> DraftAnatomy:
        if anatomy is not None:
            return anatomy
        from prismtwin.engine.causal import analyze_custom_draft

        fb, _ = analyze_custom_draft(response_text)
        return fb

    async def _run_r1(persona: dict) -> tuple[AgentTurnRecord, AgentTraceEntry]:
        prompt = (
            f"ACTIVE CRISIS:\n{crisis_text}\n\n"
            f"BLUE TEAM (USER) RESPONSE JUST POSTED AT T+{trigger_hour}h:\n\"{response_text}\"\n\n"
            f"Your starting stance before this response: {persona['base_stance']} (-1=hostile/panic, +1=trusting).\n"
            "React authentically in character. Do NOT be artificially polite. Quote the exact phrase from the user's text that triggered you."
        )
        parsed, trace = await client.generate_structured(
            step="round1_reaction",
            agent_id=persona["agent_id"],
            system_prompt=persona["persona_prompt"],
            user_prompt=prompt,
            response_model=_Round1AgentOutput,
            model=DEFAULT_COUNCIL_MODEL,
            temperature=0.65,
            max_output_tokens=760,
            byok=byok,
        )
        if parsed is None:
            return _fallback_round1(persona, _safe_anatomy(), trigger_hour), trace
        rec = AgentTurnRecord(
            round_num=1,
            hour=trigger_hour,
            agent_id=persona["agent_id"],
            handle=persona["handle"],
            archetype=persona["archetype"],
            role_label=persona["role_label"],
            action=parsed.action,
            stance_after=round(parsed.stance_after, 3),
            stance_delta=round(parsed.stance_delta, 3),
            virality_push=round(parsed.virality_push, 3),
            trigger_quote=parsed.trigger_quote[:120],
            monologue=BilingualText(en=parsed.monologue_en, zh=parsed.monologue_zh),
            public_post=BilingualText(en=parsed.post_en, zh=parsed.post_zh),
        )
        return rec, trace

    r1_results = await asyncio.gather(*[_run_r1(p) for p in COUNCIL_PERSONAS])
    r1_records = [r for r, _ in r1_results]
    traces.extend(t for _, t in r1_results)

    # Check if live LLM succeeded on Round 1; if all fell back offline, skip Round 2 LLM wait
    live_r1 = any(t.provider in ("vertex_ai", "byok") for t in traces)
    if not live_r1:
        return r1_records, traces

    # Round 2 (T+trigger+4h): Cross-agent debate — 4 high-impact agents read all Round-1 posts & clash!
    feed_digest = "\n".join(
        f"- {r.handle} ({r.archetype}, action={r.action}, stance={r.stance_after:+.2f}): {r.public_post.en} | {r.public_post.zh}"
        for r in r1_records
    )
    debater_ids = {"kol_auditor", "kol_meme", "kol_trader", "red_swarm_cmd"}
    debater_personas = [p for p in COUNCIL_PERSONAS if p["agent_id"] in debater_ids]
    r1_by_id = {r.agent_id: r for r in r1_records}
    r2_hour = min(46, trigger_hour + 4)

    async def _run_r2(persona: dict) -> tuple[AgentTurnRecord | None, AgentTraceEntry]:
        prev = r1_by_id[persona["agent_id"]]
        prompt = (
            f"4 HOURS LATER (T+{r2_hour}h). Here is what the other major voices on the timeline just posted in Round 1:\n"
            f"{feed_digest}\n\n"
            f"Your Round-1 stance was {prev.stance_after:+.2f} (action={prev.action}).\n"
            "Now react directly to one of the other handles above (rebut, mock, validate, or adapt your swarm tactic). "
            "Did the cross-debate shift your stance further?"
        )
        parsed, trace = await client.generate_structured(
            step="round2_cross_debate",
            agent_id=persona["agent_id"],
            system_prompt=persona["persona_prompt"],
            user_prompt=prompt,
            response_model=_Round2DebateOutput,
            model=DEFAULT_COUNCIL_MODEL,
            temperature=0.65,
            max_output_tokens=720,
            byok=byok,
        )
        if parsed is None:
            return None, trace
        new_stance = max(-1.0, min(1.0, prev.stance_after + parsed.stance_delta))
        rec = AgentTurnRecord(
            round_num=2,
            hour=r2_hour,
            agent_id=persona["agent_id"],
            handle=persona["handle"],
            archetype=persona["archetype"],
            role_label=persona["role_label"],
            action=parsed.action,
            stance_after=round(new_stance, 3),
            stance_delta=round(parsed.stance_delta, 3),
            virality_push=round(parsed.virality_push, 3),
            rebuts_handle=parsed.rebuts_handle[:60],
            monologue=BilingualText(en=parsed.monologue_en, zh=parsed.monologue_zh),
            public_post=BilingualText(en=parsed.post_en, zh=parsed.post_zh),
        )
        return rec, trace

    r2_results = await asyncio.gather(*[_run_r2(p) for p in debater_personas])
    r2_records = [r for r, _ in r2_results if r is not None]
    traces.extend(t for _, t in r2_results)

    return r1_records + r2_records, traces
