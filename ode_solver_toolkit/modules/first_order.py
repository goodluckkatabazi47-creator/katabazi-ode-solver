import sympy as sp
from utils.equation_parser import parse_first_order


def classify_first_order(x, y, rhs):
    derivatives = sp.solve(sp.Eq(y.diff(x), rhs), y.diff(x), dict=True)
    if rhs.diff(y) == 0:
        return "Separable (and directly integrable)", (
            "Since the right-hand side depends only on x, integrate with respect to x."
        )
    if rhs.is_polynomial(y) and sp.Poly(rhs, y).degree() == 1:
        return "Linear first-order", (
            "Write in standard form y' + P(x)y = Q(x), then use an integrating factor."
        )
    if rhs.diff(y) != 0:
        return "General first-order", (
            "SymPy dsolve is used for the general symbolic solution. "
            "An automatic classification beyond this case is not guaranteed."
        )
    return "Unclassified", "The equation type could not be identified."


def solve_first_order(text, y0=None, x0=0):
    x, y, rhs = parse_first_order(text)

    ode = sp.Eq(y.diff(x), rhs)
    try:
        general = sp.dsolve(ode, y)
    except Exception as exc:
        raise ValueError(f"SymPy could not solve this equation: {exc}") from exc

    general_expr = sp.simplify(general.rhs)
    particular = None
    if y0 is not None:
        try:
            constants = sp.solve([sp.Eq(general_expr.subs(x, sp.Rational(str(x0))), sp.Rational(str(y0)))],
                                 [c for c in general_expr.free_symbols if c.name.startswith("C")],
                                 dict=True)
            if constants:
                particular_expr = general_expr.subs(constants[0])
                particular = sp.Eq(y, sp.simplify(particular_expr))
        except Exception:
            particular = sp.dsolve(ode, y, ics={y.subs(x, x0): y0})

    equation_type, method = classify_first_order(x, y, rhs)
    residual = sp.simplify(sp.diff(general_expr, x) - rhs.subs(y, general_expr))
    steps = [
        f"Start with the equation $y' = {sp.latex(rhs)}$.",
        "Classify the equation and choose an integrating or separation method.",
        f"General symbolic solution: $y(x) = {sp.latex(general_expr)}$.",
    ]
    if particular is not None:
        steps.append(
            f"Apply the initial condition $y({x0}) = {y0}$ to obtain "
            f"$y(x) = {sp.latex(sp.simplify(particular.rhs))}$."
        )
    return {
        "equation": ode,
        "type": equation_type,
        "method": method,
        "general": general_expr,
        "particular": particular.rhs if particular is not None else None,
        "residual": residual,
        "verified": residual == 0,
        "steps": steps,
        "rhs": rhs,
    }
