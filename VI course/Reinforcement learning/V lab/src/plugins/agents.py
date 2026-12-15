"""DQN и базовый случайный агент."""
import random
from typing import Protocol
import numpy as np
import torch
from torch import nn
from src.config import Config
from src.core.replay_buffer import ReplayBuffer
from src.plugins.networks import QNetwork


class Agent(Protocol):
    def act(
        self,
        state: np.ndarray,
        epsilon: float = 0.0
    ) -> int: ...


def bellman_targets(
    rewards: torch.Tensor,
    terminated: torch.Tensor,
    next_q: torch.Tensor,
    gamma: float
) -> torch.Tensor:
    """Для истинного терминального состояния будущая награда отсутствует"""
    return rewards + gamma * (~terminated).float() * next_q.max(dim=1).values


class RandomAgent:

    def __init__(self, seed: int) -> None:
        self.rng = random.Random(seed)

    def act(
        self,
        state: np.ndarray,
        epsilon: float = 0.0
    ) -> int:
        return self.rng.randrange(2)


class DQNAgent:
    """Единый алгоритм обучения для всех архитектур."""

    def __init__(
        self,
        architecture: str,
        config: Config,
        device: torch.device,
        seed: int
    ) -> None:
        self.config = config
        self.device = device
        self.rng = random.Random(seed)
        self.online = QNetwork(architecture).to(device)
        self.target = QNetwork(architecture).to(device)
        self.target.requires_grad_(False)
        self.target.eval()
        self.sync_target()
        self.optimizer = torch.optim.Adam(self.online.parameters(), lr=config.learning_rate)
        self.loss_fn = nn.SmoothL1Loss()
        self.buffer = ReplayBuffer(config.buffer_size, seed + 1)


    def act(self, state: np.ndarray, epsilon: float = 0.0) -> int:
        """С вероятностью epsilon исследуем среду, иначе выбираем максимум Q"""

        if epsilon > 0 and self.rng.random() < epsilon:
            return self.rng.randrange(2)

        with torch.no_grad():
            x = torch.as_tensor(state, dtype=torch.float32, device=self.device)
            return int(self.online(x).argmax().item())

    def sync_target(self) -> None:
        """Фиксированная между обновлениями сеть стабилизирует TD-цели"""
        self.target.load_state_dict(self.online.state_dict())


    def optimize(self) -> float | None:
        """Один градиентный шаг по мини-батчу переходов"""

        c = self.config
        if len(self.buffer) < max(c.warmup, c.batch_size):
            return None

        s, a, r, ns, terminal = self.buffer.sample(c.batch_size, self.device)
        predicted = self.online(s).gather(1, a.unsqueeze(1)).squeeze(1)

        # Цель Беллмана не участвует в обратном распространении градиента.
        with torch.no_grad():
            target = bellman_targets(r, terminal, self.target(ns), c.gamma)

        loss = self.loss_fn(predicted, target)
        self.optimizer.zero_grad(set_to_none=True)

        loss.backward()
        self.optimizer.step()

        return float(loss.item())
