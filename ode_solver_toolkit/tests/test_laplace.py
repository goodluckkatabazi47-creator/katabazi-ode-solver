import sympy as sp
from modules.laplace import laplace_assignment


def test_assignment_laplace():
    result = laplace_assignment()
    t = sp.symbols("t", positive=True)
    expected = 1 - 2*sp.exp(-t) + sp.exp(-2*t)
    assert sp.simplify(result["y_t"] - expected) == 0
