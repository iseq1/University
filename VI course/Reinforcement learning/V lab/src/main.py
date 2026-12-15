"""Командная строка проекта."""
import argparse
from dataclasses import replace
from pathlib import Path
from src.config import Config
from src.core.evaluator import evaluate, load_agent
from src.experiments.runner import run_experiment
from src.plotting.report import analyze_session
from src.plugins.networks import ARCHITECTURES
from src.utils.runtime import resolve_device
from src.utils.storage import new_session, write_csv, write_json

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser(description='Лабораторная №5: DQN CartPole')
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument('--experiment', choices=['all', 'architectures', 'episode-budget', 'learning-rate', 'epsilon-decay', 'train'])
    modes.add_argument('--plot-only', action='store_true')
    modes.add_argument('--evaluate', action='store_true')
    modes.add_argument('--demo', action='store_true')
    parser.add_argument('--architecture', choices=ARCHITECTURES, default='medium')
    parser.add_argument('--config', type=Path, default=ROOT / 'configs/default.json')
    parser.add_argument('--device', help='auto, cpu или cuda')
    parser.add_argument('--checkpoint', type=Path)
    parser.add_argument('--session', type=Path, help='Сессия результатов для plot-only')
    parser.add_argument('--source', type=Path, help='Сессия architectures для episode-budget')

    args = parser.parse_args()
    config = Config.load(args.config)
    root = ROOT / config.results

    if args.plot_only:
        sessions = [args.session] if args.session else sorted(p for p in root.glob('*') if p.is_dir())
        count = sum(analyze_session(p) for p in sessions)
        print(f'Обработано экспериментов: {count}')
        return

    device = resolve_device(args.device or config.device)
    if args.evaluate or args.demo:
        if args.checkpoint is None:
            parser.error('Нужен --checkpoint')

        agent, saved = load_agent(args.checkpoint, device)
        settings = replace(saved, eval_episodes=1) if args.demo else saved
        metrics, rows = evaluate(agent, settings, render=args.demo)
        print(metrics)

        if not args.demo:
            folder = new_session(root)
            write_json(folder / 'evaluation.json', metrics)
            write_csv(folder / 'evaluation.csv', rows)
        return

    name = args.experiment or 'architectures'
    if args.source and name != 'episode-budget':
        parser.error('--source применяется только к episode-budget')

    if any(a not in ARCHITECTURES for a in config.architectures):
        parser.error('Неизвестная архитектура в конфигурации')

    if name in ('all', 'episode-budget') and any(p > config.episodes for p in config.checkpoints):
        parser.error('Контрольные точки превышают бюджет')

    session = new_session(root)
    print(f'Устройство: {device}; результаты: {session}')

    run_experiment(name, config, device, session, args.architecture, args.source)
    analyze_session(session)


if __name__ == '__main__':
    main()
