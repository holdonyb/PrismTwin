"""Agent 0: Semantic Discourse & Cognitive Framing Interpreter Agent (Gemini 3.5 Flash Flat Schema)."""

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


class _LandmineItem(BaseModel):
    quote: str = Field(description="Exact problematic phrase from user's text (avoid unescaped quotes)")
    why_en: str = Field(description="1 concise sentence why this triggers backlash")
    why_zh: str = Field(description="简短1句话指出为何这句话会引爆群嘲或反感")
    rewrite_en: str = Field(description="Complete improved full-draft replacement in English")
    rewrite_zh: str = Field(description="可直接替换全文的高分改写版公关声明（含硬证据承诺与担当）")


class _CueItem(BaseModel):
    en: str
    zh: str


class _InterpreterPayload(BaseModel):
    evidence_score: int = Field(ge=0, le=100)
    empathy_score: int = Field(ge=0, le=100)
    streisand_risk_score: int = Field(ge=0, le=100)
    geo_authority_score: int = Field(ge=0, le=100)
    imp_skeptic: float = Field(ge=-1.0, le=1.0)
    imp_mememaker: float = Field(ge=-1.0, le=1.0)
    imp_loyalist: float = Field(ge=-1.0, le=1.0)
    imp_panictrader: float = Field(ge=-1.0, le=1.0)
    imp_factchecker: float = Field(ge=-1.0, le=1.0)
    imp_opportunist: float = Field(ge=-1.0, le=1.0)
    landmines: list[_LandmineItem] = Field(default_factory=list, max_length=2)
    cues: list[_CueItem] = Field(default_factory=list, max_length=3)
    geo_verdict_en: str
    geo_verdict_zh: str


_SYSTEM_PROMPT = """You are Agent 0 (Strategic Communications & Cognitive Framing Interpreter) inside PrismTwin.
Ruthlessly dissect the user's exact response draft against the crisis context:
1. Detect subtle PR spin, victim-blaming (e.g. blaming driver distraction or manual pages), lecturing ("act responsibly / 好自为之"), legal takedown threats, or missing verifiable data.
2. Score 4 causal levers (0-100):
   - evidence_score: concrete verifiable telemetry, third-party lab audits, raw logs (hollow denials/excuses score < 25).
   - empathy_score: genuine user accountability & compensation (blaming users/arrogance scores < 20).
   - streisand_risk_score: risk of viral mockery & secondary outrage (victim-blaming, lecturing, or censorship MUST score 72-96!).
   - geo_authority_score: whether AI search engines (Doubao/Perplexity/ChatGPT) cite this as hard verified evidence vs PR spin.
3. Extract 1-2 exact verbal landmines (`landmines`), where `rewrite_zh` / `rewrite_en` is a complete drop-in improved draft the user can re-test in 1 click.
4. Output stance impulses in [-1.0, +1.0] for all 6 archetypes (+ calms/builds trust, - angers/triggers mockery)."""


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
        f"User's Proposed Response Draft:\n{response_text}\n\n"
        "Return strict JSON evaluating framing scores, 1-2 verbal landmines with full rewrites, and 6 archetype impulses."
    )

    parsed, trace = await client.generate_structured(
        step="agent0_interpreter",
        agent_id="interpreter_agent",
        system_prompt=_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_model=_InterpreterPayload,
        model=DEFAULT_INTERPRETER_MODEL,
        temperature=0.2,
        max_output_tokens=1800,
        byok=byok,
    )

    if parsed is not None:
        impulses = {
            "Skeptic": round(float(parsed.imp_skeptic), 3),
            "MemeMaker": round(float(parsed.imp_mememaker), 3),
            "Loyalist": round(float(parsed.imp_loyalist), 3),
            "PanicTrader": round(float(parsed.imp_panictrader), 3),
            "FactChecker": round(float(parsed.imp_factchecker), 3),
            "Opportunist": round(float(parsed.imp_opportunist), 3),
        }
        landmines = [
            QuoteDiagnosis(
                quote=lm.quote,
                why_dangerous=BilingualText(en=lm.why_en, zh=lm.why_zh),
                rewrite=BilingualText(en=lm.rewrite_en, zh=lm.rewrite_zh),
            )
            for lm in parsed.landmines[:2]
        ]
        cues = [BilingualText(en=c.en, zh=c.zh) for c in parsed.cues[:3]]
        anatomy = DraftAnatomy(
            evidence_score=parsed.evidence_score,
            empathy_score=parsed.empathy_score,
            streisand_risk_score=parsed.streisand_risk_score,
            geo_authority_score=parsed.geo_authority_score,
            detected_cues=cues,
            quote_landmines=landmines,
            quote_strengths=[],
            archetype_impulses=impulses,
            geo_rag_verdict=BilingualText(en=parsed.geo_verdict_en, zh=parsed.geo_verdict_zh),
        )
        return anatomy, trace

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
