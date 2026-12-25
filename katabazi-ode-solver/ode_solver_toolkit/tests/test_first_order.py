import sympy as sp
from modules.first_order import solve_first_order
from utils.equation_parser import parse_expression


def test_first_order_exp():
    result = solve_first_order("y' = y", y0=1, x0=0)
    x = sp.Symbol("x")
    assert sp.simplify(result["particular"] - sp.exp(x)) == 0


def test_standard_math_notation():
    x, y = sp.symbols("x y")
    cases = {
        "2x^3": 2*x**3,
        "x^2+3x": x**2 + 3*x,
        "xy+2x": x*y + 2*x,
        "sin(x)": sp.sin(x),
    }
    for source, expected in cases.items():
        assert sp.simplify(parse_expression(source, ("x", "y")) - expected) == 0


def test_first_order_solver_accepts_implicit_multiplication_and_caret():
    result = solve_first_order("y' = 2x^3", y0=1, x0=0)
    x = sp.Symbol("x")
    assert sp.simplify(result["particular"] - (x**4/2 + 1)) == 0
    assert result["verified"]


def test_invalid_first_order_equation_has_clear_error():
    import pytest
    with pytest.raises(ValueError, match="Invalid mathematical expression"):
        parse_expression("2x + @", ("x", "y"))
