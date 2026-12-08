from time import perf_counter
import pandas as pd
from tqdm import trange
from src.config import Config, Params
from src.environment.taxi_env import make_env
from src.plugins.q_learning import QLearningAgent
from src.plugins.sarsa import SARSAAgent

AGENTS = {'q_learning': QLearningAgent, 'sarsa': SARSAAgent}


def train(
    algorithm: str,
    params: Params,
    cfg: Config,
    seed: int,
    episodes: int,
    checkpoints=(),
    on_checkpoint=None
):
    """Обучает агента, сохраняя историю и вызывая контрольные оценки"""
    env = make_env(cfg)
    agent = AGENTS[algorithm](env.observation_space.n, env.action_space.n, params, seed)
    rows = []
    elapsed = 0.0

    try:

        for ep in trange(episodes, desc=f'{algorithm} seed={seed}', leave=False):
            start = perf_counter()
            epsilon = (
                params.epsilon
                if params.decay == 1.0
                else max(params.epsilon_min, params.epsilon * params.decay ** ep)
            )

            s, _ = env.reset(seed=seed + ep)
            a = agent.act(s, epsilon)
            total, illegal, steps = 0, 0, 0

            while True:
                ns, reward, terminated, truncated, _ = env.step(a)
                # При TimeLimit сохраняем bootstrap; только terminated обнуляет его.
                na = 0 if terminated else agent.act(ns, epsilon)
                agent.update(s, a, reward, ns, terminated, na)
                total += reward
                illegal += int(reward == -10)
                steps += 1

                if terminated or truncated:
                    break
                # SARSA использует именно то действие, которое вошло в TD-цель.
                s, a = ns, na

            rows.append(
                dict(
                    episode=ep + 1,
                    reward=total,
                    steps=steps,
                    illegal=illegal,
                    success=int(terminated),
                    epsilon=epsilon
                )
            )

            elapsed += perf_counter() - start
            if ep + 1 in checkpoints and on_checkpoint is not None:
                on_checkpoint(ep + 1, agent, elapsed)

    finally:
        env.close()

    return agent, pd.DataFrame(rows), elapsed
