from pathlib import Path
import re

import pytest

from modules.dynamics import vibration
from modules.laplace import general_laplace
from modules.plotting import solution_plot
from modules.second_order import solve_second_order
from utils.equation_parser import parse_constant, parse_expression


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_untrusted_expression_routes_do_not_call_sympy_sympify():
    files = [
        "app.py",
        "modules/dynamics.py",
        "modules/laplace.py",
        "modules/plotting.py",
        "modules/second_order.py",
    ]
    for relative_path in files:
        source = (PROJECT_ROOT / relative_path).read_text(encoding="utf-8")
        assert re.search(r"\bsympify\s*\(", source) is None, relative_path


@pytest.mark.parametrize(
    "expression",
    [
        "__import__('os').getcwd()",
        "open('sensitive-file')",
        "x.__class__",
    ],
)
def test_python_calls_and_attribute_access_are_rejected(expression):
    with pytest.raises(ValueError):
        parse_expression(expression, ("x", "t"))


def test_expression_size_complexity_and_exponent_are_bounded():
    with pytest.raises(ValueError, match="512 characters"):
        parse_expression("x" * 513)

    with pytest.raises(ValueError, match="syntax elements"):
        parse_expression("x+" * 70 + "x")

    with pytest.raises(ValueError, match="exponents"):
        parse_expression("x**101", ("x",))


def test_constant_parser_only_accepts_finite_real_numbers():
    assert str(parse_constant("1/2", "Coefficient")) == "1/2"

    with pytest.raises(ValueError, match="Unsupported symbol"):
        parse_constant("x", "Coefficient")

    with pytest.raises(ValueError, match="finite real"):
        parse_constant("I", "Coefficient")


@pytest.mark.parametrize(
    "solve",
    [
        lambda: solve_second_order(
            "__import__('os').getcwd()", 0, 1, 0
        ),
        lambda: solve_second_order(1, 0, 1, "__import__('os').getcwd()"),
        lambda: general_laplace("__import__('os').getcwd()"),
        lambda: vibration(
            1, 0, 1, "__import__('os').getcwd()", 0, 0, 1
        ),
        lambda: solution_plot("__import__('os').getcwd()"),
    ],
)
def test_solver_expression_entry_points_reject_python_code(solve):
    with pytest.raises(ValueError):
        solve()
