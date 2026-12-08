import pandas as pd


def summarize(history: pd.DataFrame) -> dict:
    """Агрегирует показатели - награда за шаг взвешена по длине"""
    return {
        'reward': history.reward.mean(),
        'steps': history.steps.mean(),
        'reward_per_step': history.reward.sum() / history.steps.sum(),
        'success': history.success.mean(),
        'illegal': history.illegal.mean()
    }


def early_metrics(history: pd.DataFrame, windows: tuple) -> dict:
    """Показатели начального периода обучения"""
    return {
        f'first_{n}_{k}': v
        for n in windows if len(history) >= n
        for k, v in summarize(history.iloc[:n]).items()
    }
