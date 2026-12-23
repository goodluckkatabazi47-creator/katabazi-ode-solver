import sympy as sp


def verify_symbolic(ode_expression, solution, independent="x", dependent="y"):
    x = sp.Symbol(independent)
    y = sp.Function(dependent)
    residual = sp.simplify(ode_expression.subs(y(x), solution))
    residual = sp.simplify(residual.subs(sp.diff(solution, x, 2), sp.diff(solution, x, 2)))
    return residual, sp.simplify(residual) == 0


def verify_initial_condition(solution, variable, value, at_value, derivative_order=0):
    x = sp.Symbol(str(variable))
    expression = sp.diff(solution, x, derivative_order).subs(x, at_value)
    residual = sp.simplify(expression - value)
    return residual, residual == 0
