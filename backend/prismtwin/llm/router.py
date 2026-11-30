"""OpenAI-compatible BYOK LLM router & grounded agent interrogation."""

from __future__ import annotations

import httpx

from prismtwin.framework.population import ARCHETYPE_SPECS
from prismtwin.models import BYOKConfig, BilingualText, InterrogateRequest, InterrogateResponse, SyntheticPost


async def enrich_posts_with_byok(
    posts: list[SyntheticPost],
    scenario_title: str,
    strategy_name: str,
    byok: BYOKConfig | None,
) -> tuple[list[SyntheticPost], bool, float]:
    if not byok or not byok.enabled or not byok.api_key.strip():
        return posts, False, 0.0

    target_indices = [i for i, p in enumerate(posts) if p.author_tier in ("tier1_kol", "blue_official")][:3]
    if not target_indices:
        return posts, False, 0.0

    prompt_lines = [
        f"Scenario: {scenario_title}",
        f"Blue Team Strategy: {strategy_name}",
        "Rewrite the following 3 synthetic social media posts to sound realistic, punchy, and non-sycophantic.",
        "Return strictly 3 lines separated by '|||' in format: EN_TEXT ### ZH_TEXT",
    ]
    for idx in target_indices:
        p = posts[idx]
        prompt_lines.append(f"- [{p.author_handle} / {p.archetype} / stance={p.stance:.2f}]: {p.content.en}")

    url = byok.base_url.rstrip("/") + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {byok.api_key.strip()}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": byok.model,
        "temperature": 0.7,
        "max_tokens": 420,
        "messages": [
            {"role": "system", "content": "You are a realistic social-media discourse simulator for defensive crisis wargaming."},
            {"role": "user", "content": "\n".join(prompt_lines)},
        ],
    }

    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            text = data["choices"][0]["message"]["content"].strip()
            parts = [chunk.strip() for chunk in text.split("|||") if "###" in chunk]
            if len(parts) == len(target_indices):
                for pos, part in zip(target_indices, parts):
                    en_part, zh_part = [s.strip() for s in part.split("###", 1)]
                    posts[pos].content = BilingualText(en=en_part, zh=zh_part)
            usage = data.get("usage", {})
            total_tokens = int(usage.get("total_tokens", 700))
            est_cost = round(total_tokens * 0.0000006, 5)
            return posts, True, est_cost
    except Exception:
        return posts, False, 0.0


async def interrogate_agent_persona(req: InterrogateRequest) -> InterrogateResponse:
    """Interrogate a simulated behavioral cluster about why it panicked, stayed silent, or changed stance."""
    spec = ARCHETYPE_SPECS.get(req.archetype) or ARCHETYPE_SPECS["Opportunist"]
    label = spec["label"]

    if req.byok and req.byok.enabled and req.byok.api_key.strip():
        url = req.byok.base_url.rstrip("/") + "/chat/completions"
        headers = {
            "Authorization": f"Bearer {req.byok.api_key.strip()}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": req.byok.model,
            "temperature": 0.65,
            "max_tokens": 300,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        f"Roleplay as a representative of the '{req.archetype}' audience cluster in a defensive crisis simulation. "
                        f"Your final panic rate is {req.panic_pct:.1f}%, average sentiment is {req.avg_sentiment:.2f}, "
                        f"and Streisand rebound probability was {req.streisand_probability:.1f}%. "
                        "Answer concisely in format: EN_ANSWER ### ZH_ANSWER"
                    ),
                },
                {"role": "user", "content": req.question},
            ],
        }
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                text = resp.json()["choices"][0]["message"]["content"].strip()
                if "###" in text:
                    en_a, zh_a = [s.strip() for s in text.split("###", 1)]
                    return InterrogateResponse(
                        archetype=req.archetype,
                        persona_label=label,
                        answer=BilingualText(en=en_a, zh=zh_a),
                        llm_mode="byok_hybrid",
                    )
        except Exception:
            pass

    # Grounded deterministic behavioral diagnostic fallback
    if req.streisand_probability >= 40.0:
        ans = BilingualText(
            en=(
                f"As part of {label.en} (panic {req.panic_pct:.0f}%), seeing aggressive takedown notices instead of raw evidence "
                f"convinced our feed that something was being hidden. Even skeptics who ignored the first clip started reposting."
            ),
            zh=(
                f"作为「{label.zh}」群体（当前恐慌率 {req.panic_pct:.0f}%），我们原本还在观望，但看到官方不给原始数据反而发律师函删帖，"
                f"算法流里全是“越删越心虚”的二创，直接把我们推向了彻底不信任。"
            ),
        )
    elif req.avg_sentiment >= 0.15:
        ans = BilingualText(
            en=(
                f"For {label.en} (sentiment {req.avg_sentiment:+.2f}), the fast verifiable evidence and authoritative third-party "
                f"citations broke the bot-driven comment consensus. Most of us stopped amplifying the rumor within 12 hours."
            ),
            zh=(
                f"对于「{label.zh}」（终态情绪 {req.avg_sentiment:+.2f}），黄金窗口内放出的可验证硬数据和第三方权威信源直接击穿了水军节奏，"
                f"12小时内我们圈层基本停止了转发恐慌。"
            ),
        )
    else:
        ans = BilingualText(
            en=(
                f"Within {label.en} (panic {req.panic_pct:.0f}%), repeated exposure in For-You feeds plus negative AI-search summaries "
                f"left too much ambiguity. Without concrete third-party proof, the safest move is pausing trust and waiting."
            ),
            zh=(
                f"在「{label.zh}」（恐慌率 {req.panic_pct:.0f}%）视角下，推荐流高频推送叠加 AI 搜索里全是负面风险提示，"
                f"官方回应缺乏硬核证据，普通人最理性的选择就是先避雷观望。"
            ),
        )

    return InterrogateResponse(
        archetype=req.archetype,
        persona_label=label,
        answer=ans,
        llm_mode="deterministic_fast",
    )
