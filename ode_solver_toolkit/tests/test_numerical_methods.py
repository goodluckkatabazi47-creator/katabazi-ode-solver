import math
import pytest
from modules.numerical_methods import euler, rk4


def test_euler_growth():
    xs, ys = euler(lambda x, y: y, 0, 1, 0.1, 1)
    assert abs(ys[-1] - 1.1**10) < 1e-12


def test_rk4_growth():
    xs, ys = rk4(lambda x, y: y, 0, 1, 0.1, 1)
    assert abs(ys[-1] - math.e) < 1e-4


def test_step_must_be_positive():
    with pytest.raises(ValueError):
        euler(lambda x, y: y, 0, 1, 0, 1)
