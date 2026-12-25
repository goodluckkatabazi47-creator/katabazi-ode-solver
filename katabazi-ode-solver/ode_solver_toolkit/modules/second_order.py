import sympy as sp

from utils.equation_parser import parse_constant, parse_expression


def solve_second_order(a, b, c, forcing, y0=0, yp0=0):
    x = sp.Symbol("x")
    y = sp.Function("y")(x)
    a = parse_constant(a, "Coefficient a")
    b = parse_constant(b, "Coefficient b")
    c = parse_constant(c, "Coefficient c")
    if sp.simplify(a) == 0:
        raise ValueError("Coefficient a cannot be zero for a second-order equation.")

    forcing = parse_expression(str(forcing), ("x",))
    ode = sp.Eq(a*y.diff(x, 2) + b*y.diff(x) + c*y, forcing)
    r = sp.Symbol("r")
    characteristic = sp.Eq(a*r**2 + b*r + c, 0)
    roots = sp.solve(characteristic, r)

    if len(roots) == 2 and sp.im(roots[0]) == 0:
        root_case = "Distinct real roots"
        C1, C2 = sp.symbols("C1 C2")
        complementary = C1*sp.exp(roots[0]*x) + C2*sp.exp(roots[1]*x)
    elif len(set(roots)) == 1:
        root_case = "Repeated real roots"
        C1, C2 = sp.symbols("C1 C2")
        repeated = roots[0]
        complementary = (C1 + C2*x)*sp.exp(repeated*x)
    else:
        root_case = "Complex conjugate roots"
        C1, C2 = sp.symbols("C1 C2")
        alpha = sp.re(roots[0])
        beta = abs(sp.im(roots[0]))
        complementary = sp.exp(alpha*x)*(C1*sp.cos(beta*x) + C2*sp.sin(beta*x))

    try:
        solution = sp.dsolve(ode, y, ics={y.subs(x, 0): y0, sp.diff(y, x).subs(x, 0): yp0})
        particular = sp.simplify(solution.rhs)
        general = sp.dsolve(ode, y)
        general_expr = sp.simplify(general.rhs)
    except Exception as exc:
        raise ValueError(f"The second-order equation could not be solved: {exc}") from exc

    residual = sp.simplify(a*sp.diff(particular, x, 2) +
                           b*sp.diff(particular, x) + c*particular - forcing)
    ic0 = sp.simplify(particular.subs(x, 0) - y0)
    ic1 = sp.simplify(sp.diff(particular, x).subs(x, 0) - yp0)

    return {
        "ode": ode,
        "characteristic": characteristic,
        "roots": roots,
        "root_case": root_case,
        "complementary": complementary,
        "general": general_expr,
        "particular": particular,
        "residual": residual,
        "verified": residual == 0 and ic0 == 0 and ic1 == 0,
        "steps": [
            f"Characteristic equation: ${sp.latex(characteristic)}$.",
            f"Characteristic roots: ${sp.latex(roots)}$.",
            f"Root case: {root_case}.",
            f"Complementary solution: $y_c(x) = {sp.latex(complementary)}$.",
            f"Apply undetermined coefficients or SymPy dsolve for $f(x) = {sp.latex(forcing)}$.",
            f"Final solution: $y(x) = {sp.latex(particular)}$.",
        ],
    }
