import numpy as np
import torch
from src.config import Config
from src.core.replay_buffer import Transition
from src.plugins.agents import DQNAgent, RandomAgent, bellman_targets


def test_bellman_targets():
    target = bellman_targets(torch.tensor([1., 1.]), torch.tensor([True, False]),
                             torch.tensor([[2., 4.], [2., 4.]]), .5)
    torch.testing.assert_close(target, torch.tensor([1., 3.]))


def test_actions_and_target_update():
    config = Config(batch_size=2, warmup=2)
    agent = DQNAgent('linear', config, torch.device('cpu'), 42)
    state = np.ones(4, dtype=np.float32)
    for epsilon in (0., 1.):
        assert agent.act(state, epsilon) in (0, 1)
    assert RandomAgent(42).act(state) in (0, 1)
    before = [p.clone() for p in agent.target.parameters()]
    for _ in range(2):
        agent.buffer.add(Transition(state, 0, 10., state, True, False))
    assert agent.optimize() is not None
    assert all(torch.equal(a, b) for a, b in zip(before, agent.target.parameters()))
    agent.sync_target()
    assert all(torch.equal(a, b) for a, b in zip(agent.online.parameters(), agent.target.parameters()))
