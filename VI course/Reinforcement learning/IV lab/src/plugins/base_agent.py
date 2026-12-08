"""Общие операции табличных агентов"""
from abc import ABC, abstractmethod
from pathlib import Path
import numpy as np
from src.config import Params
from src.strategies.epsilon_greedy import EpsilonGreedyStrategy


class BaseAgent(ABC):
    """Хранит оценки действий и параметры обучения"""

    def __init__(self, states: int, actions: int, params: Params, seed: int):
        self.states, self.actions = states, actions
        self.params = params
        self.q = np.zeros((states, actions), dtype=np.float64)
        self.rng = np.random.default_rng(seed)


    def act(self, state: int, epsilon: float) -> int:
        """Выбор действия с исследованием"""
        return EpsilonGreedyStrategy.choose(
            values=self.q[state],
            epsilon=epsilon,
            rng=self.rng
        )

    def policy(self) -> np.ndarray:
        """Детерминированная жадная стратегия для оценки"""
        return self.q.argmax(axis=1)


    def save(self, path: Path) -> None:
        """Сохраняет таблицу"""
        np.save(path, self.q)


    def load(self, path: Path) -> None:
        """Загружает таблицу с проверкой размеров"""

        q = np.load(path, allow_pickle=False)
        if q.shape != self.q.shape or not np.isfinite(q).all():
            raise ValueError(
                'Некорректная Q-таблица'
            )

        self.q = q.astype(float)

    @abstractmethod
    def update(
        self,
        s: int,
        a: int,
        reward: float,
        next_s: int,
        terminated: bool,
        next_a: int = 0
    ) -> None:
        """Выполняет TD-обновление"""
