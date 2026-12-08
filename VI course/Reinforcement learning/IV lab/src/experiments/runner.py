"""Экспериментальные сценарии и сохранение результатов"""
from dataclasses import asdict, replace
from itertools import product
import json
from pathlib import Path
import pandas as pd
from src.config import Config, Params
from src.training import train, AGENTS
from src.evaluation import evaluate
from src.utils.metrics import summarize, early_metrics


class Runner:
    """Организует независимые запуски и подбор параметров"""

    def __init__(self, cfg: Config, root: Path):
        self.cfg, self.root = cfg, root

        for folder in ('metrics', 'histories', 'q_tables', 'plots'):
            (root / folder).mkdir(parents=True, exist_ok=True)

        self.metrics = root / 'metrics'
        self.write_json(
        'config', asdict(cfg) |
              {
                  'seeds': cfg.seeds,
                  'final_seeds': cfg.final_seeds,
                  'episodes': cfg.episodes,
                  'eval_episodes': cfg.eval_episodes,
                  'budgets': cfg.budgets,
                  'sweeps': cfg.sweeps
              }
        )


    def write_json(self, name, data):
        """Запись метрик в json"""

        (self.metrics / f'{name}.json').write_text(
            json.dumps(
                data,
                indent=2,
                ensure_ascii=False
            ),
            encoding='utf-8'
        )


    def run_group(self, name, configs, seeds, episodes=None, checkpoints=(), assess=True):
        """Выполняет набор конфигураций с новой таблицей на каждый seed"""

        rows, budget_rows = [], []
        episodes = episodes or self.cfg.episodes

        for algorithm, label, params in configs:

            for seed in seeds:
                ident = f'{name}_{algorithm}_{label}_{seed}'
                base = dict(
                    algorithm=algorithm,
                    label=label,
                    seed=seed,
                    **asdict(params)
                )

                def checkpoint(n, agent, elapsed):
                    evaluation = evaluate(agent, self.cfg, 200000)
                    budget_rows.append(base | {'budget': n, 'seconds': elapsed} | summarize(evaluation))
                    evaluation.to_csv(self.root / 'histories' / f'{ident}_eval_{n}.csv', index=False)

                agent, history, elapsed = train(
                    algorithm=algorithm,
                    params=params,
                    cfg=self.cfg,
                    seed=seed,
                    episodes=episodes,
                    checkpoints=checkpoints,
                    on_checkpoint=checkpoint
                )

                history.to_csv(self.root / 'histories' / f'{ident}.csv', index=False)
                agent.save(self.root / 'q_tables' / f'{ident}.npy')
                row = base | {'seconds': elapsed} | early_metrics(history, self.cfg.early)
                row |= {f'train_{k}': v for k, v in summarize(history).items()}

                if assess:
                    evaluation = evaluate(agent, self.cfg, 100000 if name == 'comparison' else 200000)
                    evaluation.to_csv(self.root / 'histories' / f'{ident}_eval.csv', index=False)
                    row |= summarize(evaluation)
                rows.append(row)

        frame = pd.DataFrame(rows)
        frame.to_csv(self.metrics / f'{name}.csv', index=False)
        self.aggregate(frame, name)

        if budget_rows:
            budget = pd.DataFrame(budget_rows)
            budget.to_csv(self.metrics / 'episode_budget.csv', index=False)
            self.aggregate(budget, 'episode_budget', ['budget'])

        return frame


    def aggregate(self, frame, name, extra=None):
        """Агрегация результатов"""

        keys = ['algorithm', 'label'] + (extra or [])
        columns = [
            column
            for column in frame.select_dtypes('number')
            if column not in keys + ['seed']
        ]

        agg = frame.groupby(keys)[columns].agg(['mean', 'std'])
        agg.columns = ['_'.join(c) for c in agg.columns]
        agg.reset_index().to_csv(self.metrics / f'{name}_aggregate.csv', index=False)

        return agg


    def baseline(self):
        """Базовый запуск"""
        return self.run_group(
            name='baseline',
            configs=[(a, 'base', Params()) for a in AGENTS],
            seeds=self.cfg.seeds
        )


    def sweep(self, field):
        """Серия запусков"""

        configs = [
            (a, str(v), replace(Params(), **{field: v}))
            for a in AGENTS for v in self.cfg.sweeps[field]
        ]

        if field == 'epsilon':
            configs += [
                (a, 'decay', Params(epsilon=1.0, decay=0.9995))
                for a in AGENTS
            ]

        return self.run_group(field, configs, self.cfg.seeds)


    def grid(self):
        """Сетка запусков"""

        configs = []
        for algorithm in AGENTS:
            choices = []

            for field in ('alpha', 'gamma', 'epsilon'):

                path = self.metrics / f'{field}.csv'
                if not path.exists():

                    raise FileNotFoundError(
                        f'Сначала запустите --experiment {field}'
                    )

                df = pd.read_csv(path)
                df = df[df.algorithm == algorithm]

                ranked = df.groupby('label')['first_1000_reward'].mean().sort_values(ascending=False)
                choices.append(list(ranked.index[:2]))

            for i, (alpha, gamma, epsilon) in enumerate(product(*choices)):
                p = Params(
                    alpha=float(alpha),
                    gamma=float(gamma),
                    epsilon=1.0 if epsilon == 'decay' else float(epsilon),
                    decay=0.9995 if epsilon == 'decay' else 1.0
                )
                configs.append((algorithm, str(i), p))

        df = self.run_group(
            name='grid_search',
            configs=configs,
            seeds=self.cfg.seeds,
            assess=False
        )

        rank = df.groupby(['algorithm', 'label', 'alpha', 'gamma', 'epsilon', 'decay', 'epsilon_min'])['first_1000_reward'].agg(['mean', 'std']).reset_index()
        rank = rank.sort_values(['algorithm', 'mean', 'std', 'label'], ascending=[True, False, True, True])
        rank.to_csv(self.metrics / 'grid_ranking.csv', index=False)

        best = {
            a: {
                k: float(r[k])
                for k in asdict(Params())
            }
            for a, r in rank.groupby('algorithm').first().iterrows()
        }
        self.write_json('best_parameters', best)


    def best(self):
        """Фиксация лучших результатов"""

        path = self.metrics / 'best_parameters.json'

        if not path.exists():
            raise FileNotFoundError(
                'Сначала запустите --experiment grid-search'
            )

        return [
            (a, 'best', Params(**p))
            for a, p in json.loads(path.read_text(encoding='utf-8')).items()
        ]


    def budget(self):
        """Цена"""

        self.run_group(
            name='budget_training',
            configs=self.best(),
            seeds=self.cfg.seeds,
            episodes=max(self.cfg.budgets),
            checkpoints=self.cfg.budgets,
            assess=False
        )


    def comparison(self):
        """Сравнение результатов"""
        df = self.run_group('comparison', self.best(), self.cfg.final_seeds)
        summary = pd.read_csv(self.metrics / 'comparison_aggregate.csv')
        self.write_json('final_comparison', json.loads(summary.to_json(orient='records')))

        for algorithm in AGENTS:
            seed = self.cfg.final_seeds[0]
            source = self.root / 'q_tables' / f'comparison_{algorithm}_best_{seed}.npy'
            (self.root / 'q_tables' / f'{algorithm}.npy').write_bytes(source.read_bytes())
