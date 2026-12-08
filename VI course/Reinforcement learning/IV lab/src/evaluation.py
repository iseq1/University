import pandas as pd
from src.environment.taxi_env import make_env
from src.config import Config


def evaluate(agent, cfg: Config, seed: int) -> pd.DataFrame:
    """Оценивает фиксированную стратегию без обновления таблицы"""
    env = make_env(cfg)
    policy = agent.policy()
    rows = []

    try:

        for episode in range(cfg.eval_episodes):
            s, _ = env.reset(seed=seed + episode)
            total, illegal, steps = 0, 0, 0

            while True:
                s, reward, terminated, truncated, _ = env.step(int(policy[s]))
                total += reward
                illegal += int(reward == -10)
                steps += 1

                if terminated or truncated:
                    break

            rows.append(
                dict(
                    episode=episode + 1,
                    reward=total,
                    steps=steps,
                    illegal=illegal,
                    success=int(terminated)
                )
            )

    finally:
        env.close()

    return pd.DataFrame(rows)
