import sympy as sp

from utils.equation_parser import parse_constant, parse_expression


def laplace_assignment():
    t, s = sp.symbols("t s", positive=True)
    y = sp.Function("y")
    Y = sp.Symbol("Y")
    ode = y(t).diff(t, 2) + 3*y(t).diff(t) + 2*y(t) - 2
    transforms = {
        "y''": sp.laplace_transform(y(t).diff(t, 2), t, s, noconds=True),
        "3y'": 3*sp.laplace_transform(y(t).diff(t), t, s, noconds=True),
        "2y": 2*Y,
        "2": sp.laplace_transform(sp.Integer(2), t, s, noconds=True),
    }
    transformed = sp.simplify((s**2*Y - s*0 - 0) +
                              3*(s*Y - 0) + 2*Y - 2/s)
    transformed_ys = sp.factor(transformed)
    Y_s = sp.solve(sp.Eq(transformed_ys, 0), Y)[0]
    Y_s = sp.factor(sp.cancel(Y_s))
    y_t = sp.inverse_laplace_transform(Y_s, s, t)
    y_t = sp.simplify(y_t)
    residual = sp.simplify(sp.diff(y_t, t, 2) + 3*sp.diff(y_t, t) + 2*y_t - 2)

    decomposition = sp.apart(Y_s, s)
    return {
        "transforms": transforms,
        "transformed_equation": transformed_ys,
        "Y_s": Y_s,
        "partial_fractions": decomposition,
        "y_t": y_t,
        "residual": residual,
        "verified": residual == 0 and y_t.subs(t, 0) == 0
                    and sp.diff(y_t, t).subs(t, 0) == 0,
        "steps": [
            "Apply the Laplace transform term by term.",
            r"$\mathcal{L}\{y''\}=s^2Y(s)-sy(0)-y'(0)=s^2Y(s)$.",
            r"$\mathcal{L}\{3y'\}=3(sY(s)-y(0))=3sY(s)$.",
            r"$\mathcal{L}\{2y\}=2Y(s)$.",
            r"$\mathcal{L}\{2\}=2/s$.",
            f"$Y(s) = {sp.latex(Y_s)}$.",
            f"Partial fractions: $Y(s) = {sp.latex(decomposition)}$.",
            f"Inverse transform: $y(t) = {sp.latex(y_t)}$.",
        ],
    }


def general_laplace(forcing, y0=0, yp0=0, a=1, b=0, c=0):
    t, s = sp.symbols("t s")
    Y = sp.Symbol("Y")
    forcing_expr = parse_expression(str(forcing), ("t",))
    a = parse_constant(a, "Coefficient a")
    b = parse_constant(b, "Coefficient b")
    c = parse_constant(c, "Coefficient c")
    if sp.simplify(a) == 0:
        raise ValueError("Coefficient a cannot be zero.")
    left = a*(s**2*Y-s*y0-yp0) + b*(s*Y-y0) + c*Y
    right = sp.laplace_transform(forcing_expr, t, s, noconds=True)
    Y_s = sp.factor(sp.solve(sp.Eq(left, right), Y)[0])
    y_t = sp.simplify(sp.inverse_laplace_transform(Y_s, s, t))
    return Y_s, sp.apart(Y_s, s), y_t
