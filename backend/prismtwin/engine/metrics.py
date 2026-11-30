"""Quantitative evaluation metrics aligned with DARPA SocialSim & INCAS standards."""

from __future__ import annotations

import numpy as np


def emd_1d(p: list[float] | np.ndarray, q: list[float] | np.ndarray) -> float:
    """Compute 1D Earth Mover's Distance (Wasserstein-1) between two non-negative distributions."""
    a = np.asarray(p, dtype=np.float64)
    b = np.asarray(q, dtype=np.float64)
    if a.shape != b.shape or a.size == 0:
        raise ValueError("Inputs must be non-empty arrays of identical length.")
    a_sum = float(np.sum(np.maximum(a, 0.0)))
    b_sum = float(np.sum(np.maximum(b, 0.0)))
    if a_sum == 0.0 or b_sum == 0.0:
        return 0.0
    cdf_a = np.cumsum(np.maximum(a, 0.0) / a_sum)
    cdf_b = np.cumsum(np.maximum(b, 0.0) / b_sum)
    return float(np.mean(np.abs(cdf_a - cdf_b)))


def dtw_distance(seq_a: list[float] | np.ndarray, seq_b: list[float] | np.ndarray) -> float:
    """Compute Dynamic Time Warping distance between two 1D time series."""
    a = np.asarray(seq_a, dtype=np.float64)
    b = np.asarray(seq_b, dtype=np.float64)
    n, m = len(a), len(b)
    if n == 0 or m == 0:
        return 0.0
    dp = np.full((n + 1, m + 1), np.inf, dtype=np.float64)
    dp[0, 0] = 0.0
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = abs(a[i - 1] - b[j - 1])
            dp[i, j] = cost + min(dp[i - 1, j], dp[i, j - 1], dp[i - 1, j - 1])
    return float(dp[n, m] / max(n, m))


def brier_score(predicted_probs: list[float], actual_outcomes: list[int]) -> float:
    """Compute Brier score (lower is better; 0.0 is perfect calibration)."""
    p = np.asarray(predicted_probs, dtype=np.float64)
    y = np.asarray(actual_outcomes, dtype=np.float64)
    if p.shape != y.shape or p.size == 0:
        raise ValueError("Inputs must be non-empty arrays of identical length.")
    return float(np.mean((p - y) ** 2))
