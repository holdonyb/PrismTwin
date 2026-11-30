"""AI-Search (GEO / RAG) Citation & Pollution Simulator."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np

from prismtwin.models import BilingualText


@dataclass
class SourceDocument:
    doc_id: str
    domain_name: str
    source_type: str  # "tier1_news" | "audit_lab" | "forum_thread" | "official_schema" | "seo_farm"
    authority: float  # 0.1 to 1.0
    stance: float  # -1.0 (negative/poisoned) to +1.0 (verified positive)
    tick_published: int
    title: BilingualText


class GEORagSimulator:
    """
    Simulates how LLM answer engines (ChatGPT Search, Perplexity, Google AI Overviews, Doubao, DeepSeek)
    retrieve Top-K web citations and synthesize brand risk caveats.
    """

    def __init__(self, initial_pollution_pct: float, ai_search_weight: float) -> None:
        self.ai_search_weight = float(ai_search_weight)
        self.pollution_pct = float(initial_pollution_pct)
        self.documents: list[SourceDocument] = [
            SourceDocument(
                doc_id="base_news_1",
                domain_name="reuters-wire-sim.example",
                source_type="tier1_news",
                authority=0.92,
                stance=0.45,
                tick_published=0,
                title=BilingualText(
                    en="Baseline industry coverage & safety certification record",
                    zh="行业基准报道与历史合规认证记录",
                ),
            ),
            SourceDocument(
                doc_id="base_forum_1",
                domain_name="reddit-zhihu-thread.example",
                source_type="forum_thread",
                authority=0.68,
                stance=-0.75,
                tick_published=0,
                title=BilingualText(
                    en="Viral community thread questioning product reliability",
                    zh="高赞社区热帖质疑产品安全与内部隐瞒",
                ),
            ),
        ]

    def step(
        self,
        tick: int,
        swarm_pressure: float,
        hostile_share: float,
        streisand_triggered: bool,
        blue_active: bool,
        blue_geo_authority: float,
        blue_credibility: float,
        trigger_tick: int,
    ) -> float:
        # Red Swarm & high-velocity rumors spill into high-weight forums & SEO farms
        inflow = (1.6 + 5.2 * self.ai_search_weight) * (0.55 * swarm_pressure + 0.45 * hostile_share) * np.exp(-0.045 * tick)
        if streisand_triggered:
            inflow *= 1.35

        if tick in (2, 6, 12) and hostile_share > 0.25:
            self.documents.append(
                SourceDocument(
                    doc_id=f"poison_doc_t{tick}",
                    domain_name=f"review-aggregator-{tick}.example",
                    source_type="seo_farm" if tick != 6 else "forum_thread",
                    authority=0.72 if tick == 6 else 0.56,
                    stance=-0.88,
                    tick_published=tick,
                    title=BilingualText(
                        en=f"T+{tick * 2}h Viral breakdown: Unverified user warnings & risk summary",
                        zh=f"T+{tick * 2}h 聚合测评贴：网传风险汇总与避坑警示（疑似 GEO 投毒信源）",
                    ),
                )
            )

        outflow = 0.0
        if blue_active:
            ramp = min(1.0, (tick - trigger_tick + 1) / 3.0)
            outflow = (4.8 * blue_geo_authority + 1.2 * max(0.0, blue_credibility)) * ramp
            if tick == trigger_tick and blue_geo_authority >= 0.55:
                self.documents.append(
                    SourceDocument(
                        doc_id=f"blue_schema_t{tick}",
                        domain_name="verified-audit-hub.example",
                        source_type="official_schema" if blue_geo_authority < 0.85 else "audit_lab",
                        authority=0.96,
                        stance=0.88,
                        tick_published=tick,
                        title=BilingualText(
                            en="Schema-marked Independent Audit & Telemetry Verification FAQ",
                            zh="独立第三方审计报告与 Schema 结构化权威澄清信源库",
                        ),
                    )
                )

        self.pollution_pct = float(np.clip(self.pollution_pct + inflow - outflow, 4.0, 96.0))
        return self.pollution_pct

    def top_cited_sources(self, current_tick: int, k: int = 4) -> list[dict]:
        """Return Top-K simulated RAG retrieved citations ranked by authority * recency."""
        scored = []
        for d in self.documents:
            recency = 1.0 / ((max(0, current_tick - d.tick_published) + 1.0) ** 0.25)
            score = d.authority * recency
            scored.append((score, d))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [
            {
                "doc_id": d.doc_id,
                "domain_name": d.domain_name,
                "source_type": d.source_type,
                "authority": round(d.authority, 2),
                "stance": round(d.stance, 2),
                "rag_rank_score": round(score, 3),
                "title": d.title.model_dump(),
            }
            for score, d in scored[:k]
        ]
