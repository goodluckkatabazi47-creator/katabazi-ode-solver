import matplotlib.pyplot as plt
import numpy as np

from utils.equation_parser import parse_expression


def solution_plot(solution_expr, x_start=0, x_end=6, title="ODE Solution"):
    import sympy as sp
    try:
        if not isinstance(solution_expr, sp.Basic):
            solution_expr = parse_expression(str(solution_expr), ("x", "t"))
        free_symbols = solution_expr.free_symbols
        named_variables = [
            symbol for symbol in free_symbols if symbol.name in {"x", "t"}
        ]
        if len(named_variables) > 1:
            raise ValueError("Use only one independent variable, either x or t.")
        if named_variables:
            variable = named_variables[0]
        elif len(free_symbols) == 1:
            variable = next(iter(free_symbols))
        elif free_symbols:
            names = ", ".join(sorted(str(symbol) for symbol in free_symbols))
            raise ValueError(f"Cannot plot an expression with unresolved symbols: {names}.")
        else:
            variable = sp.Symbol("x")

        unresolved_symbols = free_symbols - {variable}
        if unresolved_symbols:
            names = ", ".join(sorted(str(symbol) for symbol in unresolved_symbols))
            raise ValueError(f"Cannot plot unresolved parameters: {names}.")

        f = sp.lambdify(variable, solution_expr, modules=["numpy"])
        xs = np.linspace(x_start, x_end, 500)
        ys = np.asarray(f(xs), dtype=float)
        if ys.ndim == 0:
            ys = np.full_like(xs, ys.item(), dtype=float)
        elif ys.shape != xs.shape:
            ys = np.broadcast_to(ys, xs.shape).astype(float, copy=False)
        ys = np.where(np.isfinite(ys), ys, np.nan)

        fig, ax = plt.subplots(figsize=(8, 4))
        ax.plot(xs, ys, label="Solution")
        ax.axhline(0, color="gray", linewidth=0.6)
        ax.axvline(0, color="gray", linewidth=0.6)
        ax.set_title(title)
        ax.set_xlabel(str(variable))
        ax.set_ylabel(f"y({variable})")
        ax.grid(True, alpha=0.25)
        ax.legend()
        fig.tight_layout()
        return fig
    except Exception as exc:
        raise ValueError(f"Could not plot the solution: {exc}") from exc


def dynamics_plot(result):
    import numpy as np
    fig, ax = plt.subplots(figsize=(9, 4.5))
    xs = np.linspace(0, result["x_end"], 500)
    ax.plot(xs, result["analytical"](xs), linewidth=2, label="Analytical")
    for h, data in result["methods"].items():
        ex, ey = data["Euler"]
        rx, ry = data["RK4"]
        ax.plot(ex, ey, "--", alpha=0.75, label=f"Euler h={h:g}")
        ax.plot(rx, ry, "-.", alpha=0.75, label=f"RK4 h={h:g}")
    ax.set_title(result["name"])
    ax.set_xlabel("Time")
    ax.set_ylabel("Solution")
    ax.grid(True, alpha=0.25)
    ax.legend()
    fig.tight_layout()
    return fig
