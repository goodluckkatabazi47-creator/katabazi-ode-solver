import numbers
import sympy as sp


def numeric(value, name="Value"):
    if isinstance(value, bool):
        raise ValueError(f"{name} must be numeric.")
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name} must be numeric.") from exc
    if not (-float("inf") < number < float("inf")):
        raise ValueError(f"{name} must be finite.")
    return number


def positive(value, name="Value"):
    number = numeric(value, name)
    if number <= 0:
        raise ValueError(f"{name} must be greater than zero.")
    return number


def coefficient(value, name="Coefficient"):
    number = numeric(value, name)
    return sp.Rational(str(number)) if number.is_integer() else sp.Float(number)
