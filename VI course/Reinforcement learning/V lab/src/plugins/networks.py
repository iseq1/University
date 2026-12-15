"""Полносвязные аппроксиматоры Q(s, a)."""
import torch
from torch import nn

ARCHITECTURES = {
    'linear': (),
    'small': (32,),
    'medium': (64, 64),
    'deep': (128, 128, 64),
}


class QNetwork(nn.Module):
    """Вектор состояния отображается в оценки двух действий, не вероятности."""

    def __init__(self, architecture: str) -> None:
        super().__init__()
        widths = (4, *ARCHITECTURES[architecture], 2)
        layers: list[nn.Module] = []

        for index, (left, right) in enumerate(zip(widths, widths[1:])):
            layers.append(nn.Linear(left, right))

            if index < len(widths) - 2:
                layers.append(nn.ReLU())

        self.layers = nn.Sequential(*layers)


    def forward(self, state: torch.Tensor) -> torch.Tensor:
        return self.layers(state)


    @property
    def parameter_count(self) -> int:
        return sum(p.numel() for p in self.parameters() if p.requires_grad)
