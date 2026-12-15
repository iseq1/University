"""Устройство и воспроизводимость."""
import random
import numpy as np
import torch


def resolve_device(name: str) -> torch.device:
    if name == 'auto':
        name = 'cuda' if torch.cuda.is_available() else 'cpu'

    device = torch.device(name)
    if device.type not in ('cpu', 'cuda'):
        raise ValueError('Поддерживаются CPU и CUDA')

    if device.type == 'cuda' and not torch.cuda.is_available():
        raise RuntimeError('CUDA недоступна в установленном PyTorch')

    return device


def seed_everything(seed: int, threads: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.set_num_threads(threads)
    torch.cuda.manual_seed_all(seed) if torch.cuda.is_available() else None
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
