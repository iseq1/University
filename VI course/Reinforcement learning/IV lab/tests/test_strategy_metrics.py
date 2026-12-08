import numpy as np
import pandas as pd
import pytest
from src.strategies.epsilon_greedy import EpsilonGreedyStrategy
from src.utils.metrics import summarize, early_metrics


def test_strategy():
    rng = np.random.default_rng(42)
    q = np.array([0, 5, 0])
    choose = EpsilonGreedyStrategy.choose
    assert {choose(q, 0, rng) for _ in range(100)} == {1}
    assert {choose(q, 1, rng) for _ in range(100)} == {0, 1, 2}
    assert {choose(np.array([1, 1, 0]), 0, rng) for _ in range(100)} == {0, 1}


def test_metrics():
    df = pd.DataFrame(dict(reward=[10, -5], steps=[2, 8], success=[1, 0], illegal=[0, 1]))
    result = summarize(df)
    assert result['reward'] == 2.5
    assert result['reward_per_step'] == 0.5
    assert result['success'] == 0.5
    assert result['steps'] == 5
    assert result['illegal'] == 0.5
    assert early_metrics(df, (1,))['first_1_reward'] == 10
