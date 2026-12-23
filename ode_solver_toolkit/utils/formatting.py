import sympy as sp


def latex(expr):
    if expr is None:
        return "Not available"
    try:
        return sp.latex(sp.simplify(expr))
    except Exception:
        return str(expr)


def equation_latex(expr):
    return f"$${latex(expr)}$$"
