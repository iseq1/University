import gymnasium as gym
from src.config import Config


def make_env(cfg: Config, render_mode=None):
    """Создаёт независимую среду с единым лимитом шагов"""

    return gym.make(
        cfg.env_name,
        max_episode_steps=cfg.max_steps,
        render_mode=render_mode
    )
