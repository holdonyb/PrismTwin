"""Free-form user draft analyzer & counterfactual causal-chain attribution engine."""

from __future__ import annotations

from dataclasses import dataclass
import re

from prismtwin.engine.simulator import run_ensemble_simulation
from prismtwin.models import (
    BilingualText,
    BlueStrategyOption,
    CausalStep,
    CustomTestRequest,
    CustomTestResult,
    DraftAnatomy,
    SimulationRequest,
)
from prismtwin.scenarios.catalog import get_scenario

_EVIDENCE_PATTERNS = re.compile(
    r"(日志|数据|审计|第三方|检测|直播|拆解|回购|开源|实测|原始|证据|报告|核验|telemetry|log|audit|third-party|lab|verified|raw|buyback|proof|data|teardown|open-source)",
    re.IGNORECASE,
)
_EMPATHY_PATTERNS = re.compile(
    r"(致歉|道歉|赔付|补偿|召回|安全第一|透明|负责|倾听|退一赔|诚意|关切|sorry|apolog|compensat|refund|recall|safety first|transparent|accountab)",
    re.IGNORECASE,
)
_STREISAND_PATTERNS = re.compile(
    r"(律师函|起诉|删帖|限流|封号|造谣者|严正警告|追究法律|不实言论|谣言止于|抹黑|法务|好自为之|分心驾驶|说明书|带节奏|操作不当|takedown|sue|lawsuit|cease|legal action|delete|defam|malicious|suppress|distraction|manual|act responsibly)",
    re.IGNORECASE,
)
_GEO_PATTERNS = re.compile(
    r"(白皮书|faq|schema|官网|权威媒体|测评|技术文档|百科|信源|专栏|结构化|whitepaper|citation|documentation|benchmark|press|independent review)",
    re.IGNORECASE,
)


def analyze_custom_draft(response_text: str) -> tuple[DraftAnatomy, BlueStrategyOption]:
    """Decompose any user-authored response draft into 4 transparent causal simulation levers."""
    text = response_text.strip()
    ev_hits = len(_EVIDENCE_PATTERNS.findall(text))
    emp_hits = len(_EMPATHY_PATTERNS.findall(text))
    str_hits = len(_STREISAND_PATTERNS.findall(text))
    geo_hits = len(_GEO_PATTERNS.findall(text))
    has_numbers = bool(re.search(r"\d+%|\d+小时|\d+h|\d+万|\$\d+", text, re.IGNORECASE))

    evidence_score = min(98, 18 + ev_hits * 22 + (14 if has_numbers else 0))
    empathy_score = min(95, 15 + emp_hits * 26)
    # Legal threats without hard evidence dramatically amplify Streisand rebound risk
    raw_streisand = str_hits * 32 - ev_hits * 10
    streisand_risk_score = max(4, min(96, raw_streisand if str_hits > 0 else 8))
    geo_authority_score = min(96, 15 + geo_hits * 24 + ev_hits * 12)

    detected_cues: list[BilingualText] = []
    if ev_hits > 0 or has_numbers:
        detected_cues.append(
            BilingualText(
                en=f"Verifiable evidence signals detected (+{evidence_score} credibility)",
                zh=f"检测到可验证硬证据/具体数字信号（可信度锚点 {evidence_score}/100）",
            )
        )
    if emp_hits > 0:
        detected_cues.append(
            BilingualText(
                en=f"Accountability & empathy framing detected ({empathy_score}/100)",
                zh=f"检测到共情与担当措辞（情绪安抚力 {empathy_score}/100）",
            )
        )
    if str_hits > 0:
        detected_cues.append(
            BilingualText(
                en=f"Aggressive legal/takedown tone triggers Streisand risk ({streisand_risk_score}%)",
                zh=f"检测到强硬法务/删帖措辞，显著抬升史翠珊反弹风险（{streisand_risk_score}%）",
            )
        )
    if geo_hits > 0:
        detected_cues.append(
            BilingualText(
                en=f"Structured citation/FAQ signals strengthen AI-Search RAG defense ({geo_authority_score}/100)",
                zh=f"检测到权威文档/结构化 FAQ 信号，可直接对冲 AI 搜索 RAG 污染（{geo_authority_score}/100）",
            )
        )
    if not detected_cues:
        detected_cues.append(
            BilingualText(
                en="Generic PR phrasing without hard proof or structured citations — weak persuasion on skeptics.",
                zh="文案偏常规公关表态，缺少可验证硬数据与结构化信源，对质疑派说服力有限。",
            )
        )

    anatomy = DraftAnatomy(
        evidence_score=evidence_score,
        empathy_score=empathy_score,
        streisand_risk_score=streisand_risk_score,
        geo_authority_score=geo_authority_score,
        detected_cues=detected_cues,
    )

    # Map 0-100 scores to exact simulation mechanics
    cred_boost = (evidence_score / 100.0) * 0.85 - (0.30 if streisand_risk_score >= 60 and evidence_score < 40 else 0.0)
    strategy = BlueStrategyOption(
        id="custom_user_draft",
        name=BilingualText(en="Your Custom Draft", zh="你的自定义干预方案"),
        description=BilingualText(en=text[:240], zh=text[:240]),
        action_type="engineering_teardown" if evidence_score >= 55 else ("legal_takedown" if streisand_risk_score >= 55 else "pr_press_release"),
        default_trigger_tick=3,
        credibility_boost=round(max(-0.35, min(0.95, cred_boost)), 3),
        geo_authority_boost=round(geo_authority_score / 100.0, 3),
        streisand_risk=round(streisand_risk_score / 100.0, 3),
        empathy_score=round((empathy_score / 100.0) * 0.85 - (0.25 if streisand_risk_score >= 60 else 0.0), 3),
        cost_tier="medium",
    )
    return anatomy, strategy


def run_custom_counterfactual_test(req: CustomTestRequest) -> CustomTestResult:
    """Run Baseline (Do Nothing) vs User Custom Draft under identical random seeds & explain causal chain."""
    base_scenario = get_scenario(req.scenario_id)
    anatomy, custom_strategy = analyze_custom_draft(req.custom_response_text)

    # Create an ephemeral scenario copy carrying user's optional crisis override + custom strategy
    scenario_copy = base_scenario.model_copy(deep=True)
    if req.custom_crisis_text and req.custom_crisis_text.strip():
        txt = req.custom_crisis_text.strip()
        scenario_copy.seed_narrative = BilingualText(en=txt, zh=txt)
    scenario_copy.strategies = [s for s in scenario_copy.strategies if s.id != "custom_user_draft"] + [custom_strategy]

    # Temporarily register ephemeral scenario for identical-seed parallel runs
    from prismtwin.scenarios.catalog import SCENARIOS

    ephemeral_id = f"_tmp_{base_scenario.id}"
    scenario_copy.id = ephemeral_id
    SCENARIOS[ephemeral_id] = scenario_copy
    try:
        baseline = run_ensemble_simulation(
            SimulationRequest(
                scenario_id=ephemeral_id,
                strategy_id="do_nothing",
                trigger_tick=req.trigger_tick,
                population_size=req.population_size,
                ensemble_size=req.ensemble_size,
                ticks=req.ticks,
                red_swarm_multiplier=req.red_swarm_multiplier,
                for_you_weight=req.for_you_weight,
                seed=req.seed,
            )
        )
        custom_run = run_ensemble_simulation(
            SimulationRequest(
                scenario_id=ephemeral_id,
                strategy_id="custom_user_draft",
                trigger_tick=req.trigger_tick,
                population_size=req.population_size,
                ensemble_size=req.ensemble_size,
                ticks=req.ticks,
                red_swarm_multiplier=req.red_swarm_multiplier,
                for_you_weight=req.for_you_weight,
                seed=req.seed,
            )
        )
    finally:
        SCENARIOS.pop(ephemeral_id, None)

    custom_run.scenario_id = base_scenario.id
    baseline.scenario_id = base_scenario.id

    panic_delta = round(custom_run.summary.peak_panic_p90 - baseline.summary.peak_panic_p90, 2)
    trust_delta = round(custom_run.summary.final_trust_p50 - baseline.summary.final_trust_p50, 2)
    geo_delta = round(custom_run.summary.final_geo_pollution_p50 - baseline.summary.final_geo_pollution_p50, 2)

    # Identify which cluster shifted most vs baseline
    base_by_id = {c.id: c for c in baseline.clusters}
    biggest_mover = max(
        custom_run.clusters,
        key=lambda c: abs(c.panic_pct - base_by_id[c.id].panic_pct),
    )
    mover_delta = round(biggest_mover.panic_pct - base_by_id[biggest_mover.id].panic_pct, 1)

    t_hour = req.trigger_tick * 2
    causal_chain = [
        CausalStep(
            stage="1_input_parse",
            hour=t_hour,
            title=BilingualText(
                en="Your Draft Parsed into Simulation Mechanics",
                zh="① 你的文案被拆解为 4 项传播力学参数",
            ),
            detail=BilingualText(
                en=f"Evidence {anatomy.evidence_score}/100 · Empathy {anatomy.empathy_score}/100 · Streisand Risk {anatomy.streisand_risk_score}% · GEO Authority {anatomy.geo_authority_score}/100.",
                zh=f"硬证据 {anatomy.evidence_score}/100 · 共情力 {anatomy.empathy_score}/100 · 史翠珊反弹风险 {anatomy.streisand_risk_score}% · AI信源权威度 {anatomy.geo_authority_score}/100。",
            ),
            impact="negative" if anatomy.streisand_risk_score >= 55 else ("positive" if anatomy.evidence_score >= 55 else "neutral"),
        ),
        CausalStep(
            stage="2_first_mover",
            hour=min(46, t_hour + 4),
            title=BilingualText(
                en=f"Primary Audience Shift: {biggest_mover.label.en}",
                zh=f"② 核心先导群体转向：{biggest_mover.label.zh}",
            ),
            detail=BilingualText(
                en=f"This group moved {mover_delta:+.1f}% in panic vs. staying silent, acting as the tipping point for downstream repost cascades.",
                zh=f"该群体恐慌率相对「沉默观望」变化了 {mover_delta:+.1f}%，成为撬动后续推荐流二次扩散的关键支点。",
            ),
            impact="negative" if mover_delta > 3 else ("positive" if mover_delta < -3 else "neutral"),
        ),
        CausalStep(
            stage="3_geo_rag",
            hour=min(46, t_hour + 10),
            title=BilingualText(
                en="AI-Search (GEO) Retrieval Index Impact",
                zh="③ AI 搜索 (GEO) 引用池净变化",
            ),
            detail=BilingualText(
                en=f"AI-Search brand pollution shifted by {geo_delta:+.1f}% vs. baseline (ending at {custom_run.summary.final_geo_pollution_p50}%).",
                zh=f"大模型搜索污染率较沉默基准变化 {geo_delta:+.1f}%（48h 终态落点 {custom_run.summary.final_geo_pollution_p50}%）。",
            ),
            impact="negative" if geo_delta > 3 else ("positive" if geo_delta < -5 else "neutral"),
        ),
        CausalStep(
            stage="4_net_verdict",
            hour=48,
            title=BilingualText(
                en="48h Net Counterfactual Verdict (vs. Do Nothing)",
                zh="④ 48h 净因果裁决（对比不作为基准线）",
            ),
            detail=BilingualText(
                en=f"P90 Peak Panic {panic_delta:+.1f}% · Final Trust {trust_delta:+.1f} pts · Streisand Rebound Prob {custom_run.summary.streisand_probability}%.",
                zh=f"P90 峰值恐慌 {panic_delta:+.1f}% · 终态信任 {trust_delta:+.1f} 分 · 史翠珊反弹概率 {custom_run.summary.streisand_probability}%。",
            ),
            impact="negative" if panic_delta > 3 else ("positive" if panic_delta < -5 else "neutral"),
        ),
    ]

    return CustomTestResult(
        anatomy=anatomy,
        custom_run=custom_run,
        baseline_run=baseline,
        panic_delta_p90=panic_delta,
        trust_delta_p50=trust_delta,
        geo_delta_p50=geo_delta,
        causal_chain=causal_chain,
    )
