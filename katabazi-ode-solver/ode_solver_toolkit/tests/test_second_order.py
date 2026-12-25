import sympy as sp
from modules.second_order import solve_second_order


def test_second_order_homogeneous():
    result = solve_second_order(1, 3, 2, 0, y0=1, yp0=0)
    x = sp.Symbol("x")
    assert sp.simplify(result["particular"] - (2*sp.exp(-x)-sp.exp(-2*x))) == 0
