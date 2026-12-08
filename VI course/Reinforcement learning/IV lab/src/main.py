"""Точка входа CLI"""
import argparse
from pathlib import Path
from src.config import Config
from src.experiments.runner import Runner
from src.plotting.plots import build_plots
from src.demo import demo


def main():
    """Разбирает параметры и запускает выбранный сценарий"""
    parser = argparse.ArgumentParser(description='Taxi-v3: Q-learning и SARSA')
    parser.add_argument('--experiment', choices=['all', 'baseline', 'alpha', 'gamma', 'epsilon', 'grid-search', 'episode-budget', 'comparison'], default='all')
    parser.add_argument('--profile', choices=['quick', 'full'], default='full')
    parser.add_argument('--mode', choices=['train', 'plot', 'demo'], default='train')
    parser.add_argument('--algorithm', choices=['q_learning', 'sarsa'], default='q_learning')
    parser.add_argument('--output', type=Path, default=Path('results'))
    args = parser.parse_args()
    cfg = Config(profile=args.profile)
    root = args.output / args.profile

    try:

        if args.mode == 'plot':
            build_plots(root, cfg.window)
            return

        if args.mode == 'demo':
            demo(args.algorithm, cfg, root)
            return

        runner = Runner(cfg, root)
        tasks = {
            'baseline': runner.baseline,
            'alpha': lambda: runner.sweep('alpha'),
            'gamma': lambda: runner.sweep('gamma'),
            'epsilon': lambda: runner.sweep('epsilon'),
            'grid-search': runner.grid,
            'episode-budget': runner.budget,
            'comparison': runner.comparison
        }

        for name in tasks if args.experiment == 'all' else [args.experiment]:
            print(f'Эксперимент: {name}')
            tasks[name]()

        build_plots(root, cfg.window)

    except (FileNotFoundError, ValueError) as exc:
        parser.exit(1, f'Ошибка: {exc}\n')


if __name__ == '__main__':
    main()
