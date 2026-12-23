import sympy as sp


def cooling(T0, Tenv, k, t_end, h1=0.1, h2=0.5):
    t = sp.Symbol("t")
    T = sp.Symbol("T")
    ode = sp.Eq(sp.diff(T, t), -k*(T-Tenv))
    solution = Tenv + (T0-Tenv)*sp.exp(-k*t)
    f = lambda tt, yy: -k*(yy-Tenv)
    from modules.numerical_methods import euler, rk4
    return _build_dynamics("Newton's Law of Cooling", ode, solution, f,
                           0, T0, t_end, h1, h2, t,
                           "The surrounding temperature is constant and the heat-transfer coefficient is constant.")


def mixture(initial, inflow_concentration, inflow_rate, outflow_rate, volume0, t_end,
            h1=0.1, h2=0.5):
    t = sp.Symbol("t")
    volume = sp.Function("V")(t)
    V_expr = sp.simplify(volume0 + (inflow_rate-outflow_rate)*t)
    A = sp.Function("A")(t)
    ode_rhs = inflow_concentration*inflow_rate - outflow_rate*A/V_expr
    try:
        solution = sp.simplify(
            sp.dsolve(sp.Eq(sp.diff(A, t), ode_rhs), A).rhs.subs(sp.symbols("C1"), initial)
        )
    except Exception:
        solution = sp.Integer(initial)
    f = lambda tt, aa: inflow_concentration*inflow_rate - outflow_rate*aa/(volume0 + (inflow_rate-outflow_rate)*tt)
    from modules.numerical_methods import euler, rk4
    return _build_dynamics("Rate of Mixtures", sp.Eq(sp.diff(A, t), ode_rhs), solution, f,
                           0, initial, t_end, h1, h2, t,
                           "The tank is well mixed; inflow and outflow rates and concentrations are known.")


def population(initial, growth_rate, carrying_capacity, t_end, h1=0.1, h2=0.5):
    t = sp.Symbol("t")
    P = sp.Symbol("P")
    ode = sp.Eq(sp.diff(P, t), growth_rate*P*(1-P/carrying_capacity))
    solution = (carrying_capacity*initial*sp.exp(growth_rate*t)
                / (carrying_capacity + initial*(sp.exp(growth_rate*t)-1)))
    f = lambda tt, pp: growth_rate*pp*(1-pp/carrying_capacity)
    return _build_dynamics("Population Dynamics", ode, solution, f,
                           0, initial, t_end, h1, h2, t,
                           "Growth is logistic, resources are limited, and carrying capacity is constant.")


def vibration(mass, damping, spring, external_force, y0, v0, t_end, h1=0.02, h2=0.1):
    t = sp.Symbol("t")
    y = sp.Function("y")(t)
    force = sp.sympify(external_force, locals={"t": t, "sin": sp.sin, "cos": sp.cos,
                                               "exp": sp.exp})
    ode = sp.Eq(mass*y.diff(t, 2) + damping*y.diff(t) + spring*y, force)
    try:
        solution = sp.simplify(sp.dsolve(
            ode, y, ics={y.subs(t, 0): y0, sp.diff(y, t).subs(t, 0): v0}
        ).rhs)
    except Exception as exc:
        raise ValueError(f"Vibration equation could not be solved: {exc}") from exc

    def f(tt, state):
        yy, vv = state
        return (vv, (force.subs(t, tt) - damping*vv - spring*yy)/mass)

    def euler_system(h):
        xs = [0.0]
        ys = [float(y0)]
        tt, state = 0.0, (float(y0), float(v0))
        while tt < t_end - 1e-12:
            hs = min(h, t_end-tt)
            vv, aa = f(tt, state)
            state = (state[0] + hs*vv, state[1] + hs*aa)
            tt += hs
            xs.append(tt)
            ys.append(state[0])
        return xs, ys

    def rk4_system(h):
        xs = [0.0]
        ys = [float(y0)]
        tt, state = 0.0, (float(y0), float(v0))
        while tt < t_end - 1e-12:
            hs = min(h, t_end-tt)
            k1 = f(tt, state)
            k2 = f(tt+hs/2, (state[0]+hs*k1[0]/2, state[1]+hs*k1[1]/2))
            k3 = f(tt+hs/2, (state[0]+hs*k2[0]/2, state[1]+hs*k2[1]/2))
            k4 = f(tt+hs, (state[0]+hs*k3[0], state[1]+hs*k3[1]))
            state = (
                state[0] + hs/6*(k1[0]+2*k2[0]+2*k3[0]+k4[0]),
                state[1] + hs/6*(k1[1]+2*k2[1]+2*k3[1]+k4[1]),
            )
            tt += hs
            xs.append(tt)
            ys.append(state[0])
        return xs, ys

    return _build_vibration(ode, solution, euler_system, rk4_system, t,
                            h1, h2, y0, v0,
                            "Assume linear, constant-coefficient motion with viscous damping.")


def _build_dynamics(name, ode, solution, f, x0, y0, x_end, h1, h2, t, assumptions):
    from modules.numerical_methods import euler, rk4, maximum_absolute_error
    analytical = sp.lambdify(t, solution, modules=["numpy"])
    rows = []
    methods = {}
    for h in sorted(set([h1, h2])):
        ex, ey = euler(f, x0, y0, h, x_end)
        rx, ry = rk4(f, x0, y0, h, x_end)
        ee = maximum_absolute_error(ex, ey, analytical)
        re = maximum_absolute_error(rx, ry, analytical)
        rows.append({"step": h, "Euler max error": ee, "RK4 max error": re,
                     "Euler final": ey[-1], "RK4 final": ry[-1]})
        methods[h] = {"Euler": (ex, ey), "RK4": (rx, ry)}
    return {"name": name, "ode": ode, "solution": solution, "assumptions": assumptions,
            "table": rows, "methods": methods, "analytical": analytical, "x_end": x_end,
            "h1": h1, "h2": h2}


def _build_vibration(ode, solution, euler_method, rk4_method, t, h1, h2, y0, v0, assumptions):
    from modules.numerical_methods import maximum_absolute_error
    analytical = sp.lambdify(t, solution, modules=["numpy"])
    rows = []
    methods = {}
    for h in sorted(set([h1, h2])):
        ex, ey = euler_method(h)
        rx, ry = rk4_method(h)
        ee = maximum_absolute_error(ex, ey, analytical)
        re = maximum_absolute_error(rx, ry, analytical)
        rows.append({"step": h, "Euler max error": ee, "RK4 max error": re,
                     "Euler final": ey[-1], "RK4 final": ry[-1]})
        methods[h] = {"Euler": (ex, ey), "RK4": (rx, ry)}
    return {"name": "Mechanical Vibration", "ode": ode, "solution": solution,
            "assumptions": assumptions, "table": rows, "methods": methods,
            "analytical": analytical, "x_end": float(max(methods[h]["RK4"][0][-1] for h in methods)),
            "h1": h1, "h2": h2}
