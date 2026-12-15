import pytest
from src.utils.metrics import episode_metrics, convergence_episode


def test_metrics():
    result = episode_metrics([100., 500.], [100, 500])
    assert result['mean_reward'] == 300
    assert result['median_reward'] == 300
    assert result['reward_std'] == 200
    assert result['success_rate'] == .5
    assert result['max_reward'] == 500


def test_convergence():
    assert convergence_episode([500] * 49, 50, 475) is None
    assert convergence_episode([500] * 50, 50, 475) == 50
    assert convergence_episode([100] * 500, 50, 475) is None
    assert convergence_episode([100, 500, 500], 2, 475) == 3
    with pytest.raises(ValueError):
        episode_metrics([], [])
