"""Графики и агрегирование исключительно сохранённых результатов."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from src.utils.storage import write_csv


METRICS = [
    'mean_reward',
    'max_reward',
    'median_reward',
    'reward_std',
    'mean_length',
    'success_rate',
    'parameters',
    'training_seconds',
    'env_steps'
]


def save(fig, path: Path) -> None:
    fig.tight_layout()
    fig.savefig(path, dpi=180, bbox_inches='tight')
    plt.close(fig)


def bar(
    table: pd.DataFrame,
    column: str,
    title: str,
    ylabel: str,
    path: Path,
    error: str | None = None,
    baseline: float | None = None
) -> None:
    """Столбчатая диаграмма"""

    fig, ax = plt.subplots(figsize=(8, 4.5))
    values = table[column].to_numpy(dtype=float)
    err = table[error].fillna(0).to_numpy() if error else None
    ax.bar(table['label'], values, yerr=err, capsize=4)

    if baseline is not None:
        ax.axhline(baseline, linestyle='--', label='Случайный агент')
        ax.legend()

    ax.set(title=title, ylabel=ylabel, xlabel='Конфигурация')
    ax.tick_params(axis='x', labelrotation=15)
    ax.grid(axis='y', alpha=.25)
    save(fig, path)


def curves(
    histories: list[pd.DataFrame],
    column: str,
    title: str,
    ylabel: str,
    path: Path,
    individual: bool = False
) -> None:
    """Линейная диаграмма"""

    fig, ax = plt.subplots(figsize=(9, 5))
    for label in sorted({str(h['label'].iloc[0]) for h in histories}):
        data = pd.concat([h for h in histories if h['label'].iloc[0] == label])

        if individual:
            for seed, group in data.groupby('seed'):
                ax.plot(group['episode'], group[column], alpha=.55, label=f'{label}/{seed}')

        else:
            group = data.groupby('episode')[column]
            mean = group.mean()
            std = group.std(ddof=0).fillna(0)
            ax.plot(mean.index, mean.to_numpy(), label=label)
            ax.fill_between(mean.index, (mean-std).to_numpy(), (mean+std).to_numpy(), alpha=.15)

    ax.set(title=title, xlabel='Эпизод', ylabel=ylabel)
    ax.grid(alpha=.25)
    ax.legend(fontsize=8)
    save(fig, path)


def analyze_budget(folder: Path, output: Path) -> None:
    """Влияние кол-ва шагов в эпизоде"""

    data = pd.read_csv(folder / 'budget.csv')
    grouped = data.groupby(['architecture', 'episode'])['mean_reward']
    table = grouped.agg(mean='mean', std=lambda x: x.std(ddof=0), n='count').reset_index()
    write_csv(output / 'budget_summary.csv', table)
    fig, ax = plt.subplots(figsize=(8, 5))

    for name, group in table.groupby('architecture'):
        ax.errorbar(group['episode'], group['mean'], yerr=group['std'], marker='o', label=name)

    ax.set(title='Влияние бюджета обучения', xlabel='Эпизоды обучения', ylabel='Средняя награда оценки')
    ax.grid(alpha=.25)
    ax.legend()
    save(fig, output / 'episode_budget.png')


def analyze(folder: Path) -> bool:
    """Агрегирует завершённые запуски одного эксперимента, не смешивая сессии"""

    files = sorted(folder.glob('*/seed_*/metrics.json'))
    budget = folder / 'budget.csv'

    if not files and not budget.exists():
        return False

    output = folder / 'analysis'
    output.mkdir(exist_ok=True)

    if budget.exists():
        analyze_budget(folder, output)

    if not files:
        table = pd.read_csv(output / 'budget_summary.csv')
        lines = [
            '# Влияние бюджета обучения',
            '',
            '| Архитектура | Эпизоды | Награда | Std | Seed |',
            '|---|---:|---:|---:|---:|'
        ]

        for row in table.itertuples(index=False):
            lines.append(f'| {row.architecture} | {row.episode} | {row.mean:.2f} | {row.std:.2f} | {row.n} |')

        (output / 'summary.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        return True

    data = pd.DataFrame([json.loads(p.read_text(encoding='utf-8')) for p in files])
    write_csv(output / 'runs.csv', data)
    rows = []

    for label, group in data.groupby('label'):
        row = dict(
            label=label,
            architecture=group['architecture'].iloc[0],
            n_seeds=len(group)
        )

        for metric in METRICS:
            row[metric] = float(group[metric].mean())
            row[metric + '_std'] = float(group[metric].std(ddof=0))

        converged = group['convergence_episode'].dropna()
        row.update(
            converged_runs=len(converged),
            convergence_rate=len(converged)/len(group),
            convergence_episode=float(converged.mean()) if len(converged) else np.nan
        )
        rows.append(row)

    table = pd.DataFrame(rows)
    write_csv(output / 'comparison.csv', table)
    baseline_file = folder / 'random' / 'baseline.json'
    baseline = json.loads(baseline_file.read_text(encoding='utf-8')) if baseline_file.exists() else None
    histories = []

    for p in files:
        h = pd.read_csv(p.parent / 'history.csv')
        meta = json.loads(p.read_text(encoding='utf-8'))
        histories.append(h.assign(label=meta['label'], seed=meta['seed']))

    for col, title, ylabel, name, individual in [
        ('reward', 'Кривые обучения отдельных запусков', 'Награда', 'learning_curves', True),
        ('rolling_reward', 'Скользящее среднее отдельных запусков', 'Награда', 'rolling_individual', True),
        ('rolling_reward', 'Средняя динамика ± std между seed', 'Награда', 'rolling_mean_std', False),
        ('loss', 'Динамика Huber Loss', 'Средняя потеря за эпизод', 'loss', False),
        ('epsilon', 'Динамика исследования', 'ε', 'epsilon', False),
    ]:
        curves(
            histories=histories,
            column=col,
            title=title,
            ylabel=ylabel,
            path=output / f'{name}.png',
            individual=individual
        )

    for col, title, ylabel, error in [
        ('mean_reward', 'Итоговая награда', 'Награда', 'mean_reward_std'),
        ('success_rate', 'Доля эпизодов длиной 500', 'Доля', 'success_rate_std'),
        ('convergence_episode', 'Эпизоды до сходимости (только достигшие)', 'Эпизод', None),
        ('convergence_rate', 'Доля запусков, достигших критерия', 'Доля', None),
        ('parameters', 'Размер нейронной сети', 'Параметры', None),
        ('training_seconds', 'Продолжительность обучения', 'Секунды', 'training_seconds_std'),
    ]:
        bar(
            table=table,
            column=col,
            title=title,
            ylabel=ylabel,
            path=output / f'{col}.png',
            error=error,
            baseline=baseline.get(col) if baseline and col in ('mean_reward', 'success_rate') else None
        )

    if folder.name in ('learning-rate', 'epsilon-decay'):
        bar(
            table=table,
            column='mean_reward',
            title='Влияние ' + ('learning rate' if folder.name == 'learning-rate' else 'epsilon decay'),
            ylabel='Средняя награда оценки',
            path=output / 'sensitivity.png',
            error='mean_reward_std'
        )

    lines = [
        '# Результаты исследования: ' + folder.name,
        '',
        'Std в таблице — стандартное отклонение средних наград между seed (ddof=0).',
        'Сходимость — средний эпизод только среди достигших критерия; n/N приведено отдельно.',
        '',
        '| Конфигурация | Параметры | Награда | Std | Успех, % | Сходимость | Время, с |',
        '|---|---:|---:|---:|---:|---|---:|'
    ]

    for r in rows:
        conv = 'не достигнута' if not r['converged_runs'] else f"{r['convergence_episode']:.1f}"
        lines.append(
            f"| {r['label']} | {r['parameters']:.0f} | {r['mean_reward']:.2f} | "
            f"{r['mean_reward_std']:.2f} | {100*r['success_rate']:.1f} | "
            f"{conv} ({r['converged_runs']}/{r['n_seeds']}) | {r['training_seconds']:.2f} |"
        )

    for metric, title, best in [
        ('mean_reward', 'Максимальная средняя награда', max),
        ('training_seconds', 'Минимальное время обучения', min),
        ('mean_reward_std', 'Минимальная вариативность', min)
    ]:
        value = best(r[metric] for r in rows)
        labels = ', '.join(r['label'] for r in rows if np.isclose(r[metric], value))
        lines.append(f'\n- {title}: {labels} ({value:.2f}).')

    if baseline:
        lines.append(f"- Случайный агент: {baseline['mean_reward']:.2f}, успех {100*baseline['success_rate']:.1f}%.")

    expected = json.loads((folder / 'experiment.json').read_text(encoding='utf-8'))
    count = len(expected['seeds'])
    variants = {
        'architectures': len(expected['architectures']),
        'episode-budget': len(expected['architectures']),
        'learning-rate': len(expected['learning_rates']),
        'epsilon-decay': len(expected['epsilon_decays']),
        'train': 1
    }

    if len(rows) != variants.get(folder.name, len(rows)) or any(r['n_seeds'] != count for r in rows):
        lines.append('\nВНИМАНИЕ: исследование неполное; сравнение предварительное.')

    lines.append('\nЭто описательное сравнение, не доказательство статистической значимости или оптимальности.')
    (output / 'summary.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    return True


def analyze_session(session: Path) -> int:
    return sum(analyze(p) for p in sorted(session.iterdir()) if p.is_dir())
