"""Обучение одного агента и сохранение контрольных точек."""
from dataclasses import asdict
from pathlib import Path
from time import perf_counter
from typing import Any

import numpy as np
import torch
from tqdm import trange
from src.config import Config
from src.core.environment import make_env
from src.core.evaluator import evaluate
from src.core.replay_buffer import Transition
from src.plugins.agents import DQNAgent
from src.utils.metrics import episode_metrics
from src.utils.runtime import seed_everything
from src.utils.storage import write_csv, write_json


def train(
    config: Config,
    architecture: str,
    seed: int,
    device: torch.device,
    directory: Path,
    experiment: str,
    label: str
) -> dict[str, str | int | float | dict | Any] | None:
    """Фиксированный бюджет, без досрочного выбора лучшей тестовой модели"""

    directory.mkdir(parents=True, exist_ok=False)
    seed_everything(seed, config.cpu_threads)

    agent = DQNAgent(architecture, config, device, seed)
    metadata = dict(
        experiment=experiment,
        label=label,
        architecture=architecture,
        seed=seed,
        device=str(device),
        config=asdict(config)
    )
    write_json(directory / 'config.json', metadata)

    env = make_env()
    history, rewards = [], []
    steps = 0
    epsilon = config.epsilon_start
    elapsed = 0.0
    points = set(config.checkpoints) | {config.episodes}
    convergence = None

    try:
        env.action_space.seed(seed)
        for episode in trange(1, config.episodes + 1, desc=f'{label} seed={seed}'):

            if device.type == 'cuda':
                torch.cuda.synchronize(device)

            start = perf_counter()
            state, _ = env.reset(seed=seed if episode == 1 else None)
            total, length, losses = 0.0, 0, []

            while True:
                action = agent.act(state, epsilon)
                next_state, reward, terminated, truncated, _ = env.step(action)
                agent.buffer.add(Transition(state, action, reward, next_state, terminated, truncated))
                loss = agent.optimize()

                if loss is not None:
                    losses.append(loss)

                steps += 1
                length += 1
                total += reward

                if steps % config.target_update == 0:
                    agent.sync_target()
                state = next_state

                if terminated or truncated:
                    break

            if device.type == 'cuda':
                torch.cuda.synchronize(device)

            elapsed += perf_counter() - start
            rewards.append(total)
            rolling = float(np.mean(rewards[-config.window:]))

            if convergence is None and episode >= config.window and rolling >= config.convergence:
                convergence = episode

            history.append(
                dict(
                    episode=episode,
                    reward=total,
                    length=length,
                    rolling_reward=rolling,
                    loss=float(np.mean(losses)) if losses else None,
                    updates=len(losses),
                    epsilon=epsilon,
                    env_steps=steps,
                    training_seconds=elapsed
                )
            )

            # Уменьшение epsilon один раз после каждого эпизода.
            epsilon = max(config.epsilon_min, epsilon * config.epsilon_decay)
            if episode in points:
                checkpoint = directory / f'episode_{episode}.pt'
                torch.save(
                    dict(
                        online=agent.online.state_dict(),
                        architecture=architecture,
                        config=asdict(config),
                        seed=seed,
                        episode=episode
                    ),
                    checkpoint
                )

                write_csv(directory / 'history.csv', history)
                metrics, rows = evaluate(agent, config)
                write_csv(directory / f'eval_{episode}.csv', rows)

                result = dict(
                    experiment=experiment,
                    label=label,
                    architecture=architecture,
                    seed=seed,
                    episode=episode,
                    device=str(device),
                    parameters=agent.online.parameter_count,
                    training_seconds=elapsed,
                    env_steps=steps,
                    convergence_episode=convergence,
                    converged=convergence is not None,
                    checkpoint=checkpoint.name,
                    training_metrics=episode_metrics(rewards, [h['length'] for h in history], config.max_steps),
                    **metrics
                )
                write_json(directory / f'metrics_{episode}.json', result)

                if episode == config.episodes:
                    write_json(directory / 'metrics.json', result)

            elif episode % 10 == 0:
                write_csv(directory / 'history.csv', history)

    finally:
        env.close()

    return result
