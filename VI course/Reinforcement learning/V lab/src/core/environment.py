"""Стандартная среда без изменения физики"""
import gymnasium as gym


def make_env(render: bool = False) -> gym.Env:
    """Создание рабочего окружения"""

    return gym.make(
        'CartPole-v1',
        render_mode='human' if render else None
    )
