"""Agent 0: Semantic Discourse & Cognitive Framing Interpreter Agent."""

from __future__ import annotations

from pydantic import BaseModel, Field

from prismtwin.engine.causal import analyze_custom_draft
from prismtwin.harness.vertex_client import DEFAULT_INTERPRETER_MODEL, StructuredLLMClient
from prismtwin.models import (
    AgentTraceEntry,
    BYOKConfig,
    BilingualText,
    DraftAnatomy,
    QuoteDiagnosis,
    QuoteStrength,
)


class _InterpreterPayload(BaseModel):
    evidence_score: int = Field(ge=0, le=100)
    empathy_score: int = Field(ge=0, le=100)
    streisand_risk_score: int = Field(ge=0, le=100)
    geo_authority_score: int = Field(ge=0, le=100)
    archetype_impulses: dict[str, float] = Field(
        description="Per-archetype stance impulse in [-1.0, +1.0] for Skeptic, MemeMaker, Loyalist, PanicTrader, FactChecker, Opportunist"
    )
    quote_landmines: list[QuoteDiagnosis] = Field(default_factory=list)
    quote_strengths: list[QuoteStrength] = Field(default_factory=list)
    detected_cues: list[BilingualText] = Field(default_factory=list)
    geo_rag_verdict: BilingualText


_SYSTEM_PROMPT = """You are Agent 0 (Strategic Communications & Cognitive Framing Interpreter) inside PrismTwin, a defensive crisis wargaming wind tunnel.
Your job is NOT to be polite or sycophantic. You must ruthlessly and accurately dissect the user's exact response draft against the crisis context:
1. Detect subtle PR spin, defensive arrogance, implicit legal threats, vague promises, missing verifiable proof, or sarcasm traps (Streisand Effect triggers).
2. Extract 1-2 exact problematic quotes from the user's text (`quote_landmines`) with concrete rewrite fixes, and 1-2 strong quotes (`quote_strengths`) if present.
3. Score 4 causal mechanics (0-100):
   - evidence_score: concrete verifiable telemetry, third-party audits, raw data, exact numbers, live inspections (hollow denials score < 25).
   - empathy_score: genuine accountability, user safety priority, concrete compensation (arrogant/blaming tone scores < 20).
   - streisand_risk_score: likelihood that aggressive threats, censorship, or evasive arrogance trigger viral mockery & secondary outrage.
   - geo_authority_score: whether AI search engines (ChatGPT Search / Perplexity / Doubao / DeepSeek) will rank this as an authoritative verifiable citation vs. down-ranking it as low-signal PR fluff.
4. Assign heterogeneous `archetype_impulses` (each strictly between -1.0 and +1.0) for ALL 6 keys:
   Skeptic, MemeMaker, Loyalist, PanicTrader, FactChecker, Opportunist.
   (Positive = calms panic / increases trust; Negative = angers / increases mockery or panic.)
5. Provide concise bilingual (`en` and `zh`) explanations."""


async def run_interpreter_agent(
    *,
    client: StructuredLLMClient,
    crisis_text: str,
    response_text: str,
    scenario_title: str,
    byok: BYOKConfig | None = None,
) -> tuple[DraftAnatomy, AgentTraceEntry]:
    user_prompt = (
        f"Scenario Domain: {scenario_title}\n"
        f"Active Crisis / Rumor:\n{crisis_text}\n\n"
        f"User's Proposed Response / Action Draft:\n{response_text}\n\n"
        "Analyze how real-world audiences, viral short-video remixers, skeptical investors, and AI-Search RAG retrievers will interpret these exact words."
    )

    parsed, trace = await client.generate_structured(
        step="agent0_interpreter",
        agent_id="interpreter_agent",
        system_prompt=_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_model=_InterpreterPayload,
        model=DEFAULT_INTERPRETER_MODEL,
        temperature=0.25,
        max_output_tokens=1100,
        byok=byok,
    )

    if parsed is not None:
        clamped_imp = {
            k: round(max(-1.0, min(1.0, float(v))), 3)
            for k, v in parsed.archetype_impulses.items()
        }
        anatomy = DraftAnatomy(
            evidence_score=parsed.evidence_score,
            empathy_score=parsed.empathy_score,
            streisand_risk_score=parsed.streisand_risk_score,
            geo_authority_score=parsed.geo_authority_score,
            detected_cues=parsed.detected_cues[:4],
            quote_landmines=parsed.quote_landmines[:3],
            quote_strengths=parsed.quote_strengths[:2],
            archetype_impulses=clamped_imp,
            geo_rag_verdict=parsed.geo_rag_verdict,
        )
        return anatomy, trace

    # Deterministic graceful fallback if offline
    fallback_anatomy, _ = analyze_custom_draft(response_text)
    fallback_anatomy.archetype_impulses = {
        "Skeptic": round((fallback_anatomy.evidence_score - fallback_anatomy.streisand_risk_score) / 140.0, 3),
        "MemeMaker": round((-fallback_anatomy.streisand_risk_score * 0.9 + fallback_anatomy.empathy_score * 0.3) / 100.0, 3),
        "Loyalist": round((fallback_anatomy.evidence_score * 0.6 + fallback_anatomy.empathy_score * 0.4) / 120.0, 3),
        "PanicTrader": round((fallback_anatomy.evidence_score * 0.7 - fallback_anatomy.streisand_risk_score * 0.5) / 110.0, 3),
        "FactChecker": round((fallback_anatomy.evidence_score * 0.9 - 25) / 100.0, 3),
        "Opportunist": round((fallback_anatomy.empathy_score * 0.5 + fallback_anatomy.evidence_score * 0.4 - fallback_anatomy.streisand_risk_score * 0.5) / 120.0, 3),
    }
    fallback_anatomy.geo_rag_verdict = BilingualText(
        en=f"Heuristic RAG estimate: GEO citation authority {fallback_anatomy.geo_authority_score}/100.",
        zh=f"启发式 RAG 预估：AI 搜索权威信源对冲得分 {fallback_anatomy.geo_authority_score}/100。",
    )
    return fallback_anatomy, trace
