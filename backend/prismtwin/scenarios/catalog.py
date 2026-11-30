"""Built-in v0.1 playable bilingual wargaming scenarios."""

from __future__ import annotations

from prismtwin.models import BilingualText, BlueStrategyOption, ScenarioConfig

SCENARIOS: dict[str, ScenarioConfig] = {
    "ev_battery_swarm": ScenarioConfig(
        id="ev_battery_swarm",
        domain="brand_crisis",
        title=BilingualText(
            en="EV Battery Fire & AI Swarm Siege",
            zh="新能源车自燃谣言与 AI 水军蜂群围剿",
        ),
        subtitle=BilingualText(
            en="Staged thermal-runaway short videos boosted via For-You feeds + synthetic consensus botnets.",
            zh="剪辑拼贴的电池热失控短视频在算法推荐流赛马破圈，叠加自适应 AI 水军评论区伪造“合成共识”。",
        ),
        seed_narrative=BilingualText(
            en="A 15-second viral clip claims flagship EV Model-X spontaneously combusted in an underground garage; 300+ coordinated AI personas flood comment sections claiming 'hidden recall'.",
            zh="一段15秒卡点短视频宣称旗舰电车 Model-X 在地库静置自燃；300+ 协同 AI 水军账号在评论区同步刷屏“内部早有召回但压热搜”。",
        ),
        platform_mix={"for_you_video": 0.60, "social_feed": 0.25, "ai_search": 0.15},
        # [safety, finance, tech, outrage, meme, authority, conspiracy, consumer_value]
        topic_vector=[0.95, 0.35, 0.70, 0.90, 0.65, 0.40, 0.80, 0.85],
        initial_panic=24.0,
        initial_trust=72.0,
        initial_geo_pollution=18.0,
        red_swarm_intensity=0.78,
        population_marginals={
            "Skeptic": 0.22,
            "MemeMaker": 0.18,
            "Loyalist": 0.16,
            "PanicTrader": 0.14,
            "FactChecker": 0.12,
            "Opportunist": 0.18,
        },
        strategies=[
            BlueStrategyOption(
                id="do_nothing",
                name=BilingualText(en="Silent Wait (No Action)", zh="沉默观望（暂不回应）"),
                description=BilingualText(
                    en="Avoid drawing extra attention; hope the algorithmic clip decays naturally.",
                    zh="担心回应反而扩大声量，选择冷处理等待短视频热度自然衰减。",
                ),
                action_type="do_nothing",
                default_trigger_tick=3,
                credibility_boost=0.0,
                geo_authority_boost=0.0,
                streisand_risk=0.0,
                empathy_score=-0.10,
                cost_tier="low",
            ),
            BlueStrategyOption(
                id="legal_takedown",
                name=BilingualText(en="Aggressive Legal Takedown", zh="发律师函强硬投诉删帖"),
                description=BilingualText(
                    en="Issue cease-and-desist notices and request platform throttling without public telemetry.",
                    zh="不公开车辆后台数据，直接向博主发律师函并要求平台限流删视频（极高史翠珊反弹风险）。",
                ),
                action_type="legal_takedown",
                default_trigger_tick=3,
                credibility_boost=-0.22,
                geo_authority_boost=0.05,
                streisand_risk=0.88,
                empathy_score=-0.40,
                cost_tier="low",
            ),
            BlueStrategyOption(
                id="engineering_teardown",
                name=BilingualText(en="Live Telemetry & 3rd-Party Teardown", zh="6小时公开后台日志 + 第三方实测直播"),
                description=BilingualText(
                    en="Release unedited BMS logs within 6h and invite independent safety engineers for live inspection.",
                    zh="6小时内同步完整 BMS 电池热管理日志，邀请独立安全机构现场拆解直播，以硬证据击穿合成共识。",
                ),
                action_type="engineering_teardown",
                default_trigger_tick=3,
                credibility_boost=0.78,
                geo_authority_boost=0.62,
                streisand_risk=0.05,
                empathy_score=0.68,
                cost_tier="high",
            ),
            BlueStrategyOption(
                id="geo_schema_defense",
                name=BilingualText(en="Structured Safety Hub + AI-Search Defense", zh="结构化安全事实库 + AI搜索信源对冲"),
                description=BilingualText(
                    en="Publish schema-marked safety FAQ and authoritative lab citations to shield ChatGPT/Doubao answers.",
                    zh="上线带 Schema 标记的权威安全问答中心并联合垂直媒体同步评测，重点阻断大模型搜索答案污染。",
                ),
                action_type="geo_schema_defense",
                default_trigger_tick=4,
                credibility_boost=0.52,
                geo_authority_boost=0.88,
                streisand_risk=0.08,
                empathy_score=0.35,
                cost_tier="medium",
            ),
        ],
    ),
    "short_seller_flash": ScenarioConfig(
        id="short_seller_flash",
        domain="financial_ir",
        title=BilingualText(
            en="Short-Seller Dossier Flash Crash",
            zh="港美股科技公司突遭做空小作文狙击",
        ),
        subtitle=BilingualText(
            en="Coordinated short-seller report + retail panic cascade + institutional risk-desk contagion.",
            zh="匿名做空报告精准卡点盘前发布，联动社区游资与 AI 摘要机器人放大“财务造假与核心客户砍单”恐慌。",
        ),
        seed_narrative=BilingualText(
            en="An anonymous research dossier alleges 35% channel stuffing and major cloud customer churn 2 hours before market open.",
            zh="盘前2小时匿名机构发布长文小作文，指控公司存在35%渠道压货且核心大客户已秘密转向竞品。",
        ),
        platform_mix={"for_you_video": 0.25, "social_feed": 0.55, "ai_search": 0.20},
        topic_vector=[0.30, 0.98, 0.65, 0.82, 0.35, 0.80, 0.72, 0.45],
        initial_panic=32.0,
        initial_trust=64.0,
        initial_geo_pollution=25.0,
        red_swarm_intensity=0.72,
        population_marginals={
            "Skeptic": 0.20,
            "MemeMaker": 0.10,
            "Loyalist": 0.14,
            "PanicTrader": 0.30,
            "FactChecker": 0.16,
            "Opportunist": 0.10,
        },
        strategies=[
            BlueStrategyOption(
                id="do_nothing",
                name=BilingualText(en="No Intraday Statement", zh="盘中不予置评"),
                description=BilingualText(
                    en="Wait for market volatility to settle without issuing a clarification filing.",
                    zh="等待市场自行消化传闻，不发布盘中澄清公告。",
                ),
                action_type="do_nothing",
                default_trigger_tick=2,
                credibility_boost=0.0,
                geo_authority_boost=0.0,
                streisand_risk=0.0,
                empathy_score=-0.15,
                cost_tier="low",
            ),
            BlueStrategyOption(
                id="generic_denial",
                name=BilingualText(en="Boilerplate Legal Denial", zh="模板化严正声明（无数据支撑）"),
                description=BilingualText(
                    en="Publish a short boilerplate notice calling the report 'false and malicious' without numbers.",
                    zh="仅发布“严重失实、保留追诉权利”的套话公告，缺乏关键客户与审计数字对账。",
                ),
                action_type="generic_denial",
                default_trigger_tick=2,
                credibility_boost=-0.08,
                geo_authority_boost=0.12,
                streisand_risk=0.52,
                empathy_score=-0.20,
                cost_tier="low",
            ),
            BlueStrategyOption(
                id="audited_rebuttal_buyback",
                name=BilingualText(en="Line-by-Line Audited Rebuttal + Buyback", zh="逐条审计反驳 + 大股东/公司回购信号"),
                description=BilingualText(
                    en="Release auditor-verified revenue reconciliation, customer confirmation, and immediate buyback authorization.",
                    zh="4小时内发布逐条财务核对表、核心客户联合背书与回购额度公告，彻底扭转游资与机构预期。",
                ),
                action_type="audited_rebuttal_buyback",
                default_trigger_tick=2,
                credibility_boost=0.84,
                geo_authority_boost=0.76,
                streisand_risk=0.04,
                empathy_score=0.55,
                cost_tier="high",
            ),
            BlueStrategyOption(
                id="delayed_earnings_qa",
                name=BilingualText(en="Defer to Next Week Earnings Call", zh="推迟至下周财报电话会统一回应"),
                description=BilingualText(
                    en="Announce that detailed answers will be provided during the scheduled earnings call.",
                    zh="公告称将在既定业绩会上详细解答，短期内留出巨大做空舆论真空期。",
                ),
                action_type="delayed_earnings_qa",
                default_trigger_tick=3,
                credibility_boost=0.18,
                geo_authority_boost=0.22,
                streisand_risk=0.25,
                empathy_score=0.05,
                cost_tier="low",
            ),
        ],
    ),
    "geo_search_poisoning": ScenarioConfig(
        id="geo_search_poisoning",
        domain="geo_ai_search",
        title=BilingualText(
            en="TikTok & AI-Search (GEO) Poisoning",
            zh="短视频与 AI 搜索（GEO）信源投毒危机",
        ),
        subtitle=BilingualText(
            en="Competitor seeds fake safety/reliability reviews across high-weight forums to hijack ChatGPT, Perplexity & Doubao answers.",
            zh="竞品雇佣黑帽 GEO 矩阵向高权重评测站与论坛批量灌水，导致用户在 AI 搜索对比品牌时被系统性“劝退”。",
        ),
        seed_narrative=BilingualText(
            en="200+ AI-generated 'independent teardown' posts flood Reddit, Zhihu, and TikTok claiming flagship smart-home device leaks private audio.",
            zh="200余篇AI批量生成的“独立拆机测评”涌入高权重社区与短视频，宣称旗舰智能硬件存在后台窃听与隐私泄露。",
        ),
        platform_mix={"for_you_video": 0.40, "social_feed": 0.20, "ai_search": 0.40},
        topic_vector=[0.88, 0.25, 0.92, 0.65, 0.45, 0.85, 0.78, 0.90],
        initial_panic=19.0,
        initial_trust=75.0,
        initial_geo_pollution=34.0,
        red_swarm_intensity=0.82,
        population_marginals={
            "Skeptic": 0.26,
            "MemeMaker": 0.14,
            "Loyalist": 0.18,
            "PanicTrader": 0.08,
            "FactChecker": 0.20,
            "Opportunist": 0.14,
        },
        strategies=[
            BlueStrategyOption(
                id="do_nothing",
                name=BilingualText(en="Ignore AI-Search Drift", zh="放任 AI 搜索信源漂移"),
                description=BilingualText(
                    en="Focus only on traditional SEO while letting poisoned forum threads dominate LLM retrieval.",
                    zh="只关注传统网页搜索首页，忽视大模型 RAG 引用池已被黑帽测评占领。",
                ),
                action_type="do_nothing",
                default_trigger_tick=3,
                credibility_boost=0.0,
                geo_authority_boost=0.0,
                streisand_risk=0.0,
                empathy_score=-0.05,
                cost_tier="low",
            ),
            BlueStrategyOption(
                id="pr_press_release",
                name=BilingualText(en="Traditional PR Wire Blast", zh="传统门户通稿全网刷屏"),
                description=BilingualText(
                    en="Distribute generic promotional press releases that RAG retrievers down-rank as low-signal ads.",
                    zh="批量投放传统品牌软文通稿，但现代 AI 搜索引擎普遍对公关软文降权，难以覆盖技术社区负评。",
                ),
                action_type="pr_press_release",
                default_trigger_tick=3,
                credibility_boost=0.20,
                geo_authority_boost=0.18,
                streisand_risk=0.15,
                empathy_score=0.10,
                cost_tier="medium",
            ),
            BlueStrategyOption(
                id="structured_geo_counter",
                name=BilingualText(en="Open Security Audit + Schema GEO Citations", zh="开源固件审计 + Schema 权威信源对冲"),
                description=BilingualText(
                    en="Publish independent penetration-test report, machine-readable FAQ schema, and high-authority tech benchmark citations.",
                    zh="联合权威安全实验室发布可验证固件审计报告，并铺设结构化 Schema FAQ 与高权重技术信源，快速清洗大模型引用池。",
                ),
                action_type="structured_geo_counter",
                default_trigger_tick=3,
                credibility_boost=0.72,
                geo_authority_boost=0.95,
                streisand_risk=0.03,
                empathy_score=0.58,
                cost_tier="medium",
            ),
            BlueStrategyOption(
                id="influencer_counter_wave",
                name=BilingualText(en="Creator Video Counter-Wave", zh="头部科技达人短视频反击"),
                description=BilingualText(
                    en="Sponsor 20 tech creators on TikTok/Douyin to debunk the rumor; strong on social reach, moderate on RAG citations.",
                    zh="签约20位头部科技达人发拆机辟谣视频，社交端降温极快，但对AI搜索长期文本引用清洗略逊于权威审计文档。",
                ),
                action_type="influencer_counter_wave",
                default_trigger_tick=3,
                credibility_boost=0.60,
                geo_authority_boost=0.48,
                streisand_risk=0.12,
                empathy_score=0.62,
                cost_tier="high",
            ),
        ],
    ),
}


def list_scenarios() -> list[ScenarioConfig]:
    return list(SCENARIOS.values())


def get_scenario(scenario_id: str) -> ScenarioConfig:
    if scenario_id not in SCENARIOS:
        raise KeyError(f"Unknown scenario_id: {scenario_id}")
    return SCENARIOS[scenario_id]


def register_custom_scenario(scenario: ScenarioConfig) -> ScenarioConfig:
    SCENARIOS[scenario.id] = scenario
    return scenario
