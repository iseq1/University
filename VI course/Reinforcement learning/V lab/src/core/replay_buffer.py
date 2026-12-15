"""Хранение и случайная выборка переходов"""
from typing import NamedTuple
import random
import numpy as np
import torch


class Transition(NamedTuple):
    state: np.ndarray
    action: int
    reward: float
    next_state: np.ndarray
    terminated: bool
    truncated: bool


class ReplayBuffer:
    """Буфер снижает корреляцию между соседними обучающими примерами"""

    def __init__(self, capacity: int, seed: int) -> None:
        self.data: list[Transition] = []
        self.capacity = capacity
        self.position = 0
        self.rng = random.Random(seed)

    def __len__(self) -> int:
        return len(self.data)

    def add(self, transition: Transition) -> None:
        """Добавить запись"""

        item = transition._replace(
            state=transition.state.copy(),
            next_state=transition.next_state.copy()
        )

        if len(self.data) < self.capacity:
            self.data.append(item)
        else:
            self.data[self.position] = item

        self.position = (self.position + 1) % self.capacity


    def sample(self, size: int, device: torch.device) -> tuple[torch.Tensor, ...]:

        batch = self.rng.sample(self.data, size)
        s, a, r, ns, terminal, _ = zip(*batch)

        # truncated намеренно не входит в маску Беллмана.
        return tuple(
            torch.as_tensor(x, dtype=d, device=device) for x, d in (
                (np.stack(s), torch.float32),
                (a, torch.long),
                (r, torch.float32),
                (np.stack(ns), torch.float32),
                (terminal, torch.bool)
            )
        )
