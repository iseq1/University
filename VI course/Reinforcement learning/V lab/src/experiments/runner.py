"""Сценарии исследований и повторное использование контрольных точек."""
from dataclasses import asdict, replace
from pathlib import Path
import json
import torch
from src.config import Config
from src.core.trainer import train
from src.core.evaluator import evaluate
from src.plugins.agents import RandomAgent
from src.utils.storage import write_json, write_csv


def run_experiment(
    name: str,
    config: Config,
    device: torch.device,
    session: Path,
    architecture: str = 'medium',
    source: Path | None = None
) -> None:
    """Выполняет выбранный сценарий с одинаковыми условиями для всех seed"""

    if name == 'all':
        for item in ('architectures', 'episode-budget', 'learning-rate', 'epsilon-decay'):
            run_experiment(item, config, device, session, architecture, session)
        return

    destination = session / name
    destination.mkdir(exist_ok=False)
    write_json(destination / 'experiment.json', asdict(config))

    if name == 'architectures':
        variants = [(a, a, config) for a in config.architectures]

    elif name == 'train':
        variants = [(architecture, architecture, config)]

    elif name == 'learning-rate':
        variants = [
            (f'lr={v:g}', 'medium', replace(config, learning_rate=v))
            for v in config.learning_rates
        ]

    elif name == 'epsilon-decay':
        variants = [
            (f'decay={v:g}', 'medium', replace(config, epsilon_decay=v))
            for v in config.epsilon_decays
        ]

    elif name == 'episode-budget':
        # При отдельном запуске без источника обучаем один раз до максимума.
        points = sorted(set(config.checkpoints + [config.episodes]))

        if max(points) > config.episodes:
            raise ValueError('Контрольные точки превышают бюджет обучения')

        if source is not None:
            rows = []

            for a in config.architectures:
                for seed in config.seeds:
                    folder = source / 'architectures' / a / f'seed_{seed}'
                    old = json.loads((folder / 'config.json').read_text(encoding='utf-8'))

                    if old['config'] != asdict(config) or old['device'] != str(device):
                        raise ValueError('Конфигурация источника или устройство отличаются')

                    for point in points:
                        row = json.loads((folder / f'metrics_{point}.json').read_text(encoding='utf-8'))
                        row.update(experiment=name, checkpoint=str((folder / row['checkpoint']).resolve()))
                        rows.append(row)

            write_csv(destination / 'budget.csv', rows)
            return

        variants = [
            (a, a, config)
            for a in config.architectures
        ]

    else:
        raise ValueError(f'Неизвестный эксперимент: {name}')

    budget_rows = []
    for label, arch, settings in variants:
        for seed in settings.seeds:
            folder = destination / label / f'seed_{seed}'
            train(settings, arch, seed, device, folder, name, label)

            if name == 'episode-budget':
                for point in sorted(set(settings.checkpoints + [settings.episodes])):
                    row = json.loads((folder / f'metrics_{point}.json').read_text(encoding='utf-8'))
                    row['checkpoint'] = str((folder / row['checkpoint']).resolve())
                    budget_rows.append(row)

                write_csv(destination / 'budget.csv', budget_rows)

    if name == 'architectures':
        metrics, rows = evaluate(RandomAgent(config.eval_seed), config)
        folder = destination / 'random'
        write_csv(folder / 'evaluation.csv', rows)
        write_json(folder / 'baseline.json', metrics)
