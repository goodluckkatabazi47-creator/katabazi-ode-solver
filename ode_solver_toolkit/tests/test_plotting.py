import matplotlib.pyplot as plt
import numpy as np
import pytest
import sympy as sp

from modules.plotting import solution_plot


def test_solution_plot_handles_t_exponential_expression():
    t = sp.Symbol("t")
    expression = 1 - 2*sp.exp(-t) + sp.exp(-2*t)

    fig = solution_plot(expression, 0, 6)
    try:
        line = fig.axes[0].lines[0]
        xs = np.asarray(line.get_xdata())
        ys = np.asarray(line.get_ydata())

        np.testing.assert_allclose(ys, 1 - 2*np.exp(-xs) + np.exp(-2*xs))
        assert fig.axes[0].get_xlabel() == "t"
    finally:
        plt.close(fig)


def test_solution_plot_handles_common_x_functions():
    x = sp.Symbol("x")
    expression = sp.sin(x) + sp.cos(x) + sp.log(x) + sp.sqrt(x)

    fig = solution_plot(expression, 1, 3)
    try:
        line = fig.axes[0].lines[0]
        xs = np.asarray(line.get_xdata())
        ys = np.asarray(line.get_ydata())
        expected = np.sin(xs) + np.cos(xs) + np.log(xs) + np.sqrt(xs)

        np.testing.assert_allclose(ys, expected)
        assert fig.axes[0].get_xlabel() == "x"
    finally:
        plt.close(fig)


def test_solution_plot_rejects_unresolved_parameters_clearly():
    x, c1 = sp.symbols("x C1")

    with pytest.raises(ValueError, match="unresolved parameters: C1"):
        solution_plot(c1*sp.exp(x))
