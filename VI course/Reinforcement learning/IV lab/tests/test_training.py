from types import SimpleNamespace
import pytest
from src import training
from src.config import Config, Params


@pytest.mark.parametrize('algorithm', ['q_learning', 'sarsa'])
def test_time_limit(monkeypatch, algorithm):
    class Env:
        observation_space = SimpleNamespace(n=2)
        action_space = SimpleNamespace(n=1)
        closed = False

        def reset(self, seed):
            return 0, {}

        def step(self, action):
            return 0, -1, False, True, {}

        def close(self):
            self.closed = True

    env = Env()
    monkeypatch.setattr(training, 'make_env', lambda cfg: env)
    agent, history, _ = training.train(algorithm, Params(alpha=1, gamma=0.5), Config(), 42, 2)
    assert agent.q[0, 0] == -1.5
    assert list(history.success) == [0, 0]
    assert list(history.steps) == [1, 1]
    assert env.closed
