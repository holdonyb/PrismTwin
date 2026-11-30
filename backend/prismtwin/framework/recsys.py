"""For-You Algorithmic Recommendation Engine & Platform Governance (White Team)."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass
class LivePost:
    post_id: str
    tick_created: int
    author_tier: str
    stance: float  # -1.0 to +1.0
    arousal: float  # 0.0 to 1.0
    credibility: float  # 0.0 to 1.0
    engagement: float = 10.0
    throttled: bool = False


class ForYouRecSys:
    """
    Models modern horse-race For-You feeds (TikTok / Douyin / Xiaohongshu / X):
    S(p, t) = alpha * affinity + beta * log(1 + engagement) / (age + 1)^gamma + delta * arousal - lambda_mod
    """

    def __init__(self, for_you_weight: float = 0.70, virality_boost: float = 1.0) -> None:
        self.for_you_weight = float(np.clip(for_you_weight, 0.0, 1.0))
        self.virality_boost = float(virality_boost)
        self.posts: list[LivePost] = []
        self.streisand_triggered: bool = False

    def publish(self, post: LivePost) -> None:
        self.posts.append(post)

    def apply_platform_takedown(self, streisand_risk: float, current_velocity: float, rng: np.random.Generator) -> bool:
        """Attempt aggressive content takedown; may trigger Streisand secondary narrative."""
        for p in self.posts:
            if p.stance < -0.5:
                p.throttled = True
        rebound_prob = float(np.clip(streisand_risk * (0.55 + 0.65 * current_velocity), 0.0, 0.98))
        if rng.random() < rebound_prob:
            self.streisand_triggered = True
            self.publish(
                LivePost(
                    post_id=f"streisand_rebound_{len(self.posts)}",
                    tick_created=max((p.tick_created for p in self.posts), default=0),
                    author_tier="tier2_expressive",
                    stance=-0.95,
                    arousal=0.98,
                    credibility=0.65,
                    engagement=180.0,
                )
            )
            return True
        return False

    def compute_feed_pressure(self, tick: int, current_reach: float) -> tuple[float, float]:
        """
        Return (narrative_velocity, net_feed_sentiment_bias) across active posts in the horse-race pool.
        """
        if not self.posts:
            return 0.25, -0.35

        neg_energy = 0.0
        pos_energy = 0.0
        for p in self.posts:
            age = max(0, tick - p.tick_created)
            decay = 1.0 / ((age + 1.0) ** 0.62)
            mod_penalty = 0.45 if (p.throttled and not self.streisand_triggered) else 0.0
            score = max(0.0, (np.log1p(p.engagement) * 0.22 * decay + 0.35 * p.arousal) * self.virality_boost - mod_penalty)
            if p.stance < 0:
                neg_energy += score * abs(p.stance)
            else:
                pos_energy += score * p.stance * (0.6 + 0.6 * p.credibility)

        total_energy = neg_energy + pos_energy
        velocity = float(np.clip(0.18 + 0.32 * np.tanh(total_energy * 0.45) + 0.25 * current_reach, 0.08, 1.85))
        net_bias = float((pos_energy - neg_energy) / (total_energy + 1e-6))
        return velocity, net_bias
