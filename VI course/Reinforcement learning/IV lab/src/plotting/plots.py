"""Построение графиков исключительно по сохранённым данным."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def build_plots(root: Path, window: int = 100):
    """Строит доступные графики, не запуская обучение"""
    out = root / 'plots'
    out.mkdir(parents=True, exist_ok=True)

    def finish(fig, ax, name, title, xlabel, ylabel):
        ax.set(title=title, xlabel=xlabel, ylabel=ylabel)
        ax.grid(alpha=0.2)

        if ax.get_legend_handles_labels()[0]:
            ax.legend()

        fig.tight_layout()
        fig.savefig(out / f'{name}.png', dpi=180)
        plt.close(fig)

    for experiment in ('baseline', 'comparison'):
        for metric, title in [
            ('reward', 'Вознаграждение'),
            ('steps', 'Длина эпизода'),
            ('success', 'Доля доставок'),
            ('illegal', 'Ошибочные действия'),
            ('epsilon', 'Параметр ε')
        ]:

            fig, ax = plt.subplots(figsize=(9, 5))
            for algorithm in ('q_learning', 'sarsa'):
                paths = sorted((root / 'histories').glob(f'{experiment}_{algorithm}_*.csv'))
                paths = [p for p in paths if '_eval' not in p.stem]

                if not paths:
                    continue

                curves = np.array([pd.read_csv(p)[metric].rolling(window, min_periods=1).mean() for p in paths])
                x = np.arange(1, curves.shape[1] + 1)
                mean, std = curves.mean(0), curves.std(0, ddof=1 if len(curves) > 1 else 0)
                line, = ax.plot(x, mean, label=algorithm)
                ax.fill_between(x, mean - std, mean + std, color=line.get_color(), alpha=0.15)

            if ax.lines:
                finish(fig, ax, f'{experiment}_{metric}', f'{experiment}: {title}', 'Эпизод', title)

            else:
                plt.close(fig)

    for name in ('alpha', 'gamma', 'epsilon', 'episode_budget'):
        path = root / 'metrics' / f'{name}.csv'

        if not path.exists():
            continue

        df = pd.read_csv(path)
        field = 'budget' if name == 'episode_budget' else name
        metric = 'reward' if name == 'episode_budget' else 'first_1000_reward'
        fig, ax = plt.subplots(figsize=(8, 5))

        for algorithm, group in df[df.label != 'decay'].groupby('algorithm'):
            stats = group.groupby(field)[metric].agg(['mean', 'std']).sort_index()
            ax.errorbar(stats.index, stats['mean'], yerr=stats['std'].fillna(0), marker='o', label=algorithm)

        if name == 'episode_budget':
            ax.set_xscale('log')

        finish(fig, ax, name, f'Влияние {field}', field, metric)
        if name == 'epsilon':
            fig, ax = plt.subplots(figsize=(8, 5))
            data = df[(df.label == 'decay') | ((df.epsilon == 0.1) & (df.decay == 1))].copy()
            data['mode'] = np.where(data.decay == 1, 'fixed 0.1', 'decay')

            for i, (algorithm, group) in enumerate(data.groupby('algorithm')):
                stats = group.groupby('mode')[metric].agg(['mean', 'std']).reindex(['fixed 0.1', 'decay'])
                ax.bar(np.arange(2) + (i - 0.5) * 0.35, stats['mean'], width=0.35, yerr=stats['std'].fillna(0), label=algorithm)

            ax.set_xticks(range(2), ['fixed 0.1', 'decay'])
            finish(fig, ax, 'epsilon_schedule', 'Режимы исследования', 'Режим', metric)

    path = root / 'metrics' / 'grid_ranking.csv'
    if path.exists():
        for algorithm, group in pd.read_csv(path).groupby('algorithm'):

            for (epsilon, decay), part in group.groupby(['epsilon', 'decay']):
                pivot = part.pivot(index='alpha', columns='gamma', values='mean')
                fig, ax = plt.subplots(figsize=(7, 5))
                im = ax.imshow(pivot.values, aspect='auto', cmap='viridis')
                ax.set_xticks(range(len(pivot.columns)), [str(x) for x in pivot.columns])
                ax.set_yticks(range(len(pivot.index)), [str(x) for x in pivot.index])

                for i in range(len(pivot.index)):
                    for j in range(len(pivot.columns)):
                        ax.text(j, i, f'{pivot.iloc[i, j]:.1f}', ha='center', color='white')

                fig.colorbar(im, ax=ax, label='Награда первых 1000 эпизодов')
                finish(fig, ax, f'grid_{algorithm}_{epsilon}_{decay}', f'{algorithm}: ε={epsilon}, decay={decay}', 'gamma', 'alpha')

    path = root / 'metrics' / 'comparison.csv'
    if path.exists():
        df = pd.read_csv(path)

        for metric in ('reward', 'steps', 'reward_per_step', 'success', 'illegal', 'seconds', 'first_1000_reward'):
            stats = df.groupby('algorithm')[metric].agg(['mean', 'std'])
            fig, ax = plt.subplots(figsize=(6, 4))
            ax.bar(stats.index, stats['mean'], yerr=stats['std'].fillna(0), capsize=5)
            finish(fig, ax, f'final_{metric}', f'Итоговое сравнение: {metric}', 'Алгоритм', metric)
