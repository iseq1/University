"""Независимая оценка фиксированной стратегии."""
from pathlib import Path
from typing import Any

import torch
from src.config import Config
from src.core.environment import make_env
from src.plugins.agents import Agent, DQNAgent, RandomAgent
from src.utils.metrics import episode_metrics


def evaluate(agent: Agent, config: Config, render: bool = False) -> tuple[dict, list[dict[str, int | float | Any]]] | None:
    """Жадная оценка без оптимизации и записи переходов в память"""

    env = make_env(render)
    network = agent.online if isinstance(agent, DQNAgent) else None
    training = network.training if network is not None else False

    if network is not None:
        network.eval()

    rows = []
    try:
        with torch.no_grad():
            for i in range(config.eval_episodes):
                seed = config.eval_seed + i
                state, _ = env.reset(seed=seed)
                env.action_space.seed(seed)

                if isinstance(agent, RandomAgent):
                    agent.rng.seed(seed)

                reward_sum, steps = 0.0, 0
                while True:
                    state, reward, terminated, truncated, _ = env.step(agent.act(state))
                    reward_sum += reward
                    steps += 1

                    if terminated or truncated:
                        break

                rows.append(
                    dict(
                        episode=i + 1,
                        seed=seed,
                        reward=reward_sum,
                        length=steps
                    )
                )

    finally:
        env.close()
        if network is not None:
            network.train(training)

    return episode_metrics([r['reward'] for r in rows], [r['length'] for r in rows], config.max_steps), rows


def load_agent(path: Path, device: torch.device) -> tuple[DQNAgent, Config]:
    """Восстанавливает архитектуру и веса из собственного checkpoint"""
    data = torch.load(path, map_location=device, weights_only=True)
    config = Config(**data['config'])
    agent = DQNAgent(data['architecture'], config, device, data['seed'])
    agent.online.load_state_dict(data['online'])
    agent.sync_target()
    return agent, config
