import numpy as np
import pytest
from src.config import Params
from src.plugins.q_learning import QLearningAgent
from src.plugins.sarsa import SARSAAgent


@pytest.mark.parametrize('cls, expected', [(QLearningAgent, 2.8), (SARSAAgent, 1.9)])
def test_update(cls, expected):
    agent = cls(3, 2, Params(alpha=0.5, gamma=0.9), 42)
    agent.q[0, 0] = 1
    agent.q[1] = [4, 2]
    agent.update(0, 0, 1, 1, False, 1)
    assert agent.q[0, 0] == pytest.approx(expected)


@pytest.mark.parametrize('cls', [QLearningAgent, SARSAAgent])
def test_terminal(cls):
    agent = cls(3, 2, Params(alpha=0.5), 42)
    agent.q[1] = 100
    agent.update(0, 0, 20, 1, True, 1)
    assert agent.q[0, 0] == 10


@pytest.mark.parametrize('cls', [QLearningAgent, SARSAAgent])
def test_truncation_bootstrap(cls):
    agent = cls(3, 2, Params(alpha=1, gamma=0.5), 42)
    agent.q[1] = 8
    # truncated=True, terminated=False: тренер передаёт False.
    agent.update(0, 0, -1, 1, False, 1)
    assert agent.q[0, 0] == 3


def test_storage(tmp_path):
    agent = QLearningAgent(3, 2, Params(), 42)
    agent.q[1, 1] = 3
    path = tmp_path / 'q.npy'
    agent.save(path)
    other = QLearningAgent(3, 2, Params(), 43)
    other.load(path)
    np.testing.assert_array_equal(agent.q, other.q)
