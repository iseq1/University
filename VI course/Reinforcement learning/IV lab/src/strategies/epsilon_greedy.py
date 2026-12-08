"""Стратегия исследования пространства действий"""
import numpy as np


class EpsilonGreedyStrategy:
    """Выбирает случайное либо лучшее действие"""

    @staticmethod
    def choose(
        values: np.ndarray,
        epsilon: float,
        rng: np.random.Generator
    ) -> int:
        """Выбор действия"""

        if rng.random() < epsilon:
            return int(rng.integers(len(values)))

        return int(rng.choice(np.flatnonzero(values == values.max())))
