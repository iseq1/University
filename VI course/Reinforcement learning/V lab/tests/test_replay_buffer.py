import numpy as np
import torch
from src.core.replay_buffer import ReplayBuffer, Transition


def test_capacity_and_terminal_mask():
    buffer = ReplayBuffer(2, 42)
    state = np.zeros(4, dtype=np.float32)
    buffer.add(Transition(state, 0, 1., state, False, False))
    buffer.add(Transition(state, 1, 1., state, False, True))
    buffer.add(Transition(state, 0, 1., state, True, False))
    assert len(buffer) == 2
    s, a, r, ns, terminal = buffer.sample(2, torch.device('cpu'))
    assert s.shape == ns.shape == (2, 4)
    assert terminal.sum().item() == 1
    assert not terminal[a == 1].item()
    assert terminal[a == 0].item()
