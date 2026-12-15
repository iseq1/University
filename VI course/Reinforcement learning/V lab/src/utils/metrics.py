"""Метрики эпизодов и условная сходимость."""
import numpy as np


def episode_metrics(rewards: list[float], lengths: list[int], limit: int = 500) -> dict:

    if not rewards or len(rewards) != len(lengths):
        raise ValueError('Нужны согласованные непустые эпизоды')

    return {
        'mean_reward': float(np.mean(rewards)),
        'max_reward': float(np.max(rewards)),
        'median_reward': float(np.median(rewards)),
        'reward_std': float(np.std(rewards)),
        'mean_length': float(np.mean(lengths)),
        'success_rate': float(np.mean(np.asarray(lengths) >= limit)),
    }


def convergence_episode(rewards: list[float], window: int, threshold: float) -> int | None:
    for end in range(window, len(rewards) + 1):
        if np.mean(rewards[end-window:end]) >= threshold:
            return end

    return None
