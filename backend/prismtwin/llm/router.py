"""OpenAI-compatible BYOK LLM router with zero-cost deterministic fallback."""

from __future__ import annotations

import httpx

from prismtwin.models import BYOKConfig, BilingualText, SyntheticPost


async def enrich_posts_with_byok(
    posts: list[SyntheticPost],
    scenario_title: str,
    strategy_name: str,
    byok: BYOKConfig | None,
) -> tuple[list[SyntheticPost], bool, float]:
    """
    Optionally enrich Tier-1 KOL / Official Blue Team posts using a user-supplied
    OpenAI-compatible API endpoint (DeepSeek, Gemini Flash, OpenAI, local Ollama).
    Falls back gracefully to deterministic high-fidelity templates if disabled or unreachable.
    """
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
            # Conservative estimate using 2026 fast-tier rates (~$0.60 / 1M blended)
            est_cost = round(total_tokens * 0.0000006, 5)
            return posts, True, est_cost
    except Exception:
        return posts, False, 0.0
