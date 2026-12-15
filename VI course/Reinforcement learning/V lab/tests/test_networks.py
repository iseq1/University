import pytest
import torch
from src.plugins.networks import QNetwork


@pytest.mark.parametrize('name,count', [('linear', 10), ('small', 226),
                                        ('medium', 4610), ('deep', 25538)])
def test_network(name, count):
    model = QNetwork(name)
    assert model(torch.zeros(4)).shape == (2,)
    assert model(torch.zeros(8, 4)).shape == (8, 2)
    assert model.parameter_count == count
    assert isinstance(model.layers[-1], torch.nn.Linear)
