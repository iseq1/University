"""Настройки исследования."""
from dataclasses import dataclass, field
import json
from pathlib import Path


@dataclass
class Config:
    architectures: list[str] = field(default_factory=lambda: ['linear', 'small', 'medium', 'deep'])
    seeds: list[int] = field(default_factory=lambda: [42, 43, 44])
    episodes: int = 500
    eval_episodes: int = 100
    eval_seed: int = 10000
    learning_rate: float = 0.001
    gamma: float = 0.99
    batch_size: int = 64
    buffer_size: int = 50000
    warmup: int = 1000
    epsilon_start: float = 1.0
    epsilon_min: float = 0.01
    epsilon_decay: float = 0.995
    target_update: int = 500
    max_steps: int = 500
    window: int = 50
    convergence: float = 475.0
    checkpoints: list[int] = field(default_factory=lambda: [50, 100, 200, 300, 500])
    learning_rates: list[float] = field(default_factory=lambda: [0.0001, 0.0005, 0.001, 0.005])
    epsilon_decays: list[float] = field(default_factory=lambda: [0.990, 0.995, 0.999])
    device: str = 'auto'
    results: str = 'results'
    cpu_threads: int = 1

    def __post_init__(self) -> None:

        if not self.architectures or not self.seeds or len(set(self.seeds)) != len(self.seeds):
            raise ValueError('Нужны архитектуры и уникальные seed')

        if min(
            self.episodes,
            self.eval_episodes,
            self.batch_size,
            self.target_update,
            self.window,
            self.cpu_threads
        ) <= 0:
            raise ValueError('Размеры и интервалы должны быть положительными')

        if not self.batch_size <= self.buffer_size or not 0 <= self.warmup <= self.buffer_size:
            raise ValueError('Некорректный размер буфера или warm-up')

        if not 0 <= self.gamma <= 1 or not 0 <= self.epsilon_min <= self.epsilon_start <= 1:
            raise ValueError('Некорректные gamma или epsilon')

        if not 0 < self.epsilon_decay <= 1 or self.learning_rate <= 0:
            raise ValueError('Некорректные decay или learning rate')

        if self.max_steps != 500:
            raise ValueError('Для стандартного CartPole-v1 лимит равен 500')

        if any(x <= 0 for x in self.checkpoints):
            raise ValueError('Контрольные точки должны быть положительными')

        if any(self.eval_seed <= s < self.eval_seed + self.eval_episodes for s in self.seeds):
            raise ValueError('Seed оценки пересекается с seed обучения')

    @classmethod
    def load(cls, path: Path) -> 'Config':
        return cls(**json.loads(path.read_text(encoding='utf-8')))
