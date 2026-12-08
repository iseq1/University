"""Централизованные параметры исследования"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Params:
    """Параметры запусков"""
    alpha: float = 0.1
    gamma: float = 0.99
    epsilon: float = 0.1
    decay: float = 1.0
    epsilon_min: float = 0.01


@dataclass(frozen=True)
class Config:
    """Конфиг исследования"""
    profile: str = 'full'
    env_name: str = 'Taxi-v4'
    max_steps: int = 200
    window: int = 100
    early: tuple = (100, 500, 1000)

    @property
    def quick(self):
        """Тумблер для быстрых тестов"""
        return self.profile == 'quick'

    @property
    def seeds(self):
        """Зерно распределения"""
        return (42, 43) if self.quick else (42, 43, 44)

    @property
    def final_seeds(self):
        """Итоговае зерно"""
        return (142, 143) if self.quick else (142, 143, 144)

    @property
    def episodes(self):
        """Количество эпизодов"""
        return 1000 if self.quick else 10000

    @property
    def eval_episodes(self):
        """Кол-во эпизодов оценки"""
        return 100 if self.quick else 1000

    @property
    def budgets(self):
        """"""
        return (100, 500, 1000) if self.quick else (100, 500, 1000, 3000, 5000, 10000, 30000)


    @property
    def sweeps(self):
        """Серия запусков"""

        if self.quick:
            return {
                'alpha': (0.1, 0.5),
                'gamma': (0.9, 0.99),
                'epsilon': (0.1, 0.3)
            }

        return {
            'alpha': (0.01, 0.05, 0.1, 0.2, 0.5, 0.7, 0.9),
            'gamma': (0.5, 0.7, 0.8, 0.9, 0.95, 0.99, 1.0),
            'epsilon': (0.01, 0.05, 0.1, 0.2, 0.3, 0.5)
        }
