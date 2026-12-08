"""Текстовая визуализация среды Gymnasium"""
from pathlib import Path
from src.config import Config, Params
from src.environment.taxi_env import make_env
from src.training import AGENTS


def demo(algorithm: str, cfg: Config, root: Path, episodes: int = 3):
    """Демонстрирует доставку с фиксированной жадной стратегией"""
    env = make_env(cfg, 'ansi')

    try:
        agent = AGENTS[algorithm](env.observation_space.n, env.action_space.n, Params(), 42)
        agent.load(root / 'q_tables' / f'{algorithm}.npy')
        policy = agent.policy()

        for ep in range(episodes):
            state, _ = env.reset(seed=90000 + ep)
            total, steps = 0, 0
            print(env.render())

            while True:
                action = int(policy[state])
                state, reward, terminated, truncated, _ = env.step(action)
                total += reward
                steps += 1

                print(f'Шаг {steps}: действие={action}, награда={reward}, сумма={total}')
                print(env.render())

                if terminated or truncated:
                    print(f'Доставка: {terminated}; шагов: {steps}; награда: {total}')
                    break
    finally:
        env.close()
