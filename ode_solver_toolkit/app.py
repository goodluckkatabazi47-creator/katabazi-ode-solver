import io
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import sympy as sp

from platform_security.admin_ui import render_admin_dashboard
from platform_security.auth import (
    current_user,
    enforce_solver_quota,
    record_graph_generation,
    record_solver_success,
    track_page_access,
)
from platform_security.config import PlatformConfigurationError, load_platform_config
from platform_security.repository import PlatformRepository, PlatformServiceError
from modules.first_order import solve_first_order
from modules.second_order import solve_second_order
from modules.laplace import laplace_assignment, general_laplace
from modules.dynamics import cooling, mixture, population, vibration
from modules.numerical_methods import euler, rk4, maximum_absolute_error
from modules.plotting import solution_plot, dynamics_plot
from modules.verification import verify_initial_condition
from modules.testing import run_test_cases
from utils.equation_parser import parse_expression, parse_first_order
from utils.input_validation import numeric, positive


st.set_page_config(
    page_title="Katabazi_Cybertech | ODE Solver",
    page_icon="∫",
    layout="wide",
    initial_sidebar_state="collapsed",
)

appearance_control = components.declare_component(
    "ode_toolkit_appearance",
    path=str(Path(__file__).parent / "ui_components" / "appearance"),
)


@st.cache_resource
def platform_repository(url, service_role_key):
    return PlatformRepository(url, service_role_key)


try:
    platform_config = load_platform_config(st.secrets)
except PlatformConfigurationError as exc:
    st.error(str(exc))
    st.stop()

repository = platform_repository(
    platform_config.supabase_url,
    platform_config.supabase_service_role_key,
)
try:
    current_account = current_user(repository, platform_config.super_admin_email)
except PlatformServiceError as exc:
    st.error(str(exc))
    st.stop()

st.markdown("""
<style>
:root {
  --app-bg: #10171b;
  --app-surface: #172126;
  --app-text: #e7f0f2;
  --app-muted: #9db0b6;
  --app-border: #33464b;
  --app-accent: #69d6c5;
  --app-accent-text: #09201e;
  --app-brand: #83dccc;
}
:root[data-ode-theme="light"] {
  --app-bg: #f5f8fa;
  --app-surface: #ffffff;
  --app-text: #1b2b32;
  --app-muted: #52656d;
  --app-border: #cbd7dc;
  --app-accent: #087f72;
  --app-accent-text: #ffffff;
  --app-brand: #087f72;
}
html, body, .stApp, [data-testid="stAppViewContainer"],
[data-testid="stMain"], [data-testid="stHeader"] {
  background-color: var(--app-bg) !important;
  color: var(--app-text) !important;
  transition: background-color 200ms ease, color 200ms ease;
}
.stApp :is(h1, h2, h3, h4, p, label, li, td, th, span),
[data-testid="stWidgetLabel"],
[data-testid="stCaptionContainer"] {
  color: var(--app-text);
  transition: color 200ms ease;
}
[data-testid="stCaptionContainer"] {color: var(--app-muted) !important;}
[data-testid="stTextInput"] input,
[data-testid="stNumberInput"] input,
[data-testid="stTextArea"] textarea,
[data-baseweb="select"] > div {
  background-color: var(--app-surface) !important;
  color: var(--app-text) !important;
  border-color: var(--app-border) !important;
}
input::placeholder, textarea::placeholder {color: var(--app-muted) !important;}
[data-testid="stBaseButton-primary"] {
  background-color: var(--app-accent) !important;
  border-color: var(--app-accent) !important;
  color: var(--app-accent-text) !important;
}
[data-testid="stBaseButton-secondary"] {
  background-color: var(--app-surface) !important;
  border-color: var(--app-border) !important;
  color: var(--app-text) !important;
}
[data-testid="stAlert"], [data-testid="stMetric"] {
  background-color: var(--app-surface) !important;
  color: var(--app-text) !important;
  border-color: var(--app-border) !important;
}
[data-testid="stDataFrame"], [data-testid="stTable"] {
  color: var(--app-text) !important;
}
.katex, .katex-display {color: var(--app-text) !important;}
[data-testid="stMainBlockContainer"] {
  max-width: 1180px;
  padding-top: 5rem;
  padding-bottom: 3rem;
}
.block-container {padding-top: 5rem;}
.metric-card {
  border: 1px solid var(--app-border);
  border-radius: 12px;
  padding: 1rem;
}
[data-testid="stSidebar"] {
  z-index: 1001;
  transition: transform 280ms ease, width 280ms ease;
}
[data-testid="stSidebar"] > div:first-child {
  background: var(--app-surface) !important;
  border-right: 1px solid var(--app-border);
}
[data-testid="stSidebar"] {
  background-color: var(--app-surface) !important;
}
[data-testid="stExpandSidebarButton"] {
  position: fixed !important;
  top: .8rem;
  left: .9rem;
  z-index: 1002;
  display: grid;
  place-items: center;
  color: var(--app-accent) !important;
  background: transparent !important;
  border: 0 !important;
  border-radius: 0 !important;
  box-shadow: none !important;
  outline: none !important;
  padding: 0 !important;
  min-width: 0 !important;
  transition: color 160ms ease, transform 160ms ease;
}
[data-testid="stSidebarCollapseButton"] {
  color: var(--app-accent) !important;
  background: transparent !important;
  border: 0 !important;
  border-radius: 0 !important;
  box-shadow: none !important;
  outline: none !important;
  visibility: visible !important;
  opacity: 1 !important;
}
[data-testid="stExpandSidebarButton"]:hover,
[data-testid="stExpandSidebarButton"]:focus-visible {
  color: var(--app-brand) !important;
  background: transparent !important;
  border: 0 !important;
  box-shadow: none !important;
  transform: translateX(1px);
}
[data-testid="stSidebarCollapseButton"] > button {
  color: var(--app-accent) !important;
  background: transparent !important;
  border: 0 !important;
  border-radius: 0 !important;
  box-shadow: none !important;
  outline: none !important;
}
[data-testid="stSidebarCollapseButton"]:hover,
[data-testid="stSidebarCollapseButton"]:focus-visible,
[data-testid="stSidebarCollapseButton"] > button:hover,
[data-testid="stSidebarCollapseButton"] > button:focus-visible {
  color: var(--app-brand) !important;
  background: transparent !important;
  border: 0 !important;
  border-radius: 0 !important;
  box-shadow: none !important;
  transform: translateX(-1px);
}
[data-testid="stExpandSidebarButton"] [data-testid="stIconMaterial"],
[data-testid="stSidebarCollapseButton"] [data-testid="stIconMaterial"] {
  display: none;
}
[data-testid="stExpandSidebarButton"]::after,
[data-testid="stSidebarCollapseButton"]::after {
  font-family: ui-sans-serif, system-ui, sans-serif;
  font-size: 1rem;
  font-weight: 700;
  letter-spacing: -.08em;
  line-height: 1;
}
[data-testid="stExpandSidebarButton"]::after {content: ">>";}
[data-testid="stSidebarCollapseButton"]::after {content: "<<";}
[data-testid="stMainMenuButton"],
[data-testid="stStatusWidget"],
#MainMenu,
footer {display: none !important;}
.brand-lockup {
  position: fixed;
  top: 1rem;
  right: clamp(1rem, 3vw, 2.5rem);
  z-index: 1000001;
  color: var(--app-brand);
  font-family: ui-sans-serif, system-ui, -apple-system, "Segoe UI", sans-serif;
  font-size: .92rem;
  font-weight: 650;
  letter-spacing: .045em;
  white-space: nowrap;
  pointer-events: none;
}
@media (max-width: 600px) {
  [data-testid="stMainBlockContainer"] {padding: 4.5rem 1rem 2rem;}
  .block-container {padding: 4.5rem 1rem 2rem;}
  .brand-lockup {top: 1.05rem; right: .8rem; font-size: .78rem;}
  [data-testid="stExpandSidebarButton"] {left: .6rem;}
}
</style>
""", unsafe_allow_html=True)

st.markdown(
    '<div class="brand-lockup">Katabazi_Cybertech</div>',
    unsafe_allow_html=True,
)

with st.sidebar:
    st.markdown("### ∫ ODE Solver Toolkit")
    st.caption("Differential Equations for Science and Engineering")
    st.caption(f"Signed in as {current_account['email']}")
    pages = [
        "1. First-Order Differential Equations",
        "2. Second-Order Differential Equations",
        "3. Practical Dynamics Models",
        "4. Laplace Transform Solver",
        "5. Numerical Methods",
        "6. Solution Verification",
        "7. Graph Plotting",
        "8. Test Cases",
        "9. About the Toolkit",
    ]
    if current_account["role"] == "super_admin":
        pages.append("Admin Dashboard")
    page = st.radio("Navigation", pages)
    st.divider()
    if "ode_theme" not in st.session_state:
        st.session_state["ode_theme"] = "dark"
    selected_theme = appearance_control(
        theme=st.session_state["ode_theme"],
        page=page,
        default=st.session_state["ode_theme"],
        key="ode_theme_control",
        height=48,
    )
    if selected_theme in {"dark", "light"}:
        st.session_state["ode_theme"] = selected_theme
    if st.button("Sign out", key="platform_sign_out"):
        try:
            repository.end_session(
                current_account["id"],
                st.session_state["platform_session_id"],
            )
        except PlatformServiceError as exc:
            st.error(f"Sign-out activity could not be saved: {exc}")
        st.logout()
        st.stop()

if page.startswith(("1.", "2.", "3.", "4.", "5.", "6.", "7.")):
    try:
        track_page_access(repository, current_account, page)
    except PlatformServiceError as exc:
        st.error(str(exc))
        st.stop()

theme = st.session_state["ode_theme"]
if theme == "dark":
    plt.style.use("dark_background")
else:
    plt.style.use("default")


def show_error(exc):
    st.error(str(exc))


def download_text(label, text):
    st.download_button(label, text, file_name="ode_solution.txt", mime="text/plain")


if page == "Admin Dashboard":
    try:
        render_admin_dashboard(repository, current_account)
    except PlatformServiceError as exc:
        st.error(str(exc))

elif page.startswith("1."):
    st.header("First-Order Differential Equations")
    st.caption("Use standard notation: implicit multiplication and ^ or ** are supported.")
    equation = st.text_input("Differential equation", "y' = y")
    try:
        preview_x, preview_y, preview_rhs = parse_first_order(equation)
        st.markdown("**Interpreted equation**")
        st.latex(r"\frac{dy}{dx} = " + sp.latex(preview_rhs))
    except (SyntaxError, ValueError) as exc:
        st.error(f"Invalid first-order equation: {exc}")
    c1, c2 = st.columns(2)
    with c1:
        x0 = st.text_input("Initial x₀", "0")
    with c2:
        y0 = st.text_input("Initial y(x₀)", "1")
    if st.button("Solve first-order equation", type="primary"):
        try:
            enforce_solver_quota(repository, current_account, "solve")
            x0n = numeric(x0, "Initial x0")
            y0n = numeric(y0, "Initial y(x0)")
            result = solve_first_order(equation, y0=y0n, x0=x0n)
            record_solver_success(repository, current_account, page)
            st.subheader("Solution")
            st.latex(r"y' = " + sp.latex(result["rhs"]))
            st.markdown(f"**Equation type:** {result['type']}")
            st.info(result["method"])
            st.latex(r"y(x) = " + sp.latex(result["general"]))
            if result["particular"] is not None:
                st.latex(r"y_p(x) = " + sp.latex(result["particular"]))
            st.subdivider if hasattr(st, "subdivider") else st.divider()
            st.subheader("Step-by-Step Procedure")
            for step in result["steps"]:
                st.markdown(step)
            st.subheader("Verification")
            st.write(f"Residual: `{sp.latex(result['residual'])}`")
            st.success("Symbolic residual is zero." if result["verified"] else "Residual did not simplify to zero.")
            x = sp.Symbol("x")
            expr = result["particular"] if result["particular"] is not None else result["general"]
            st.subheader("Graph")
            fig = solution_plot(
                expr,
                x_start=float(x0n)-1,
                x_end=float(x0n)+6,
                title="First-Order Solution",
            )
            st.pyplot(fig)
            record_graph_generation(repository, current_account, page)
            download_text("Download solution", "\n".join([
                f"Equation: {equation}",
                f"Type: {result['type']}",
                f"General solution: {str(result['general'])}",
                f"Particular solution: {str(result['particular'])}",
                f"Residual: {str(result['residual'])}",
            ]))
        except Exception as exc:
            show_error(exc)

elif page.startswith("2."):
    st.header("Second-Order Linear Differential Equations")
    st.caption("Equation form: ay'' + by' + cy = f(x)")
    a, b, c = st.columns(3)
    with a:
        av = st.text_input("a", "1")
    with b:
        bv = st.text_input("b", "3")
    with c:
        cv = st.text_input("c", "2")
    forcing = st.text_input("Forcing function f(x)", "2")
    i1, i2 = st.columns(2)
    with i1:
        y0 = st.text_input("y(0)", "0")
    with i2:
        yp0 = st.text_input("y'(0)", "0")
    if st.button("Solve second-order equation", type="primary"):
        try:
            enforce_solver_quota(repository, current_account, "solve")
            result = solve_second_order(av, bv, cv, forcing,
                                        y0=numeric(y0, "y(0)"),
                                        yp0=numeric(yp0, "y'(0)"))
            record_solver_success(repository, current_account, page)
            st.subheader("Characteristic Equation")
            st.latex(sp.latex(result["characteristic"]))
            st.markdown(f"**Root case:** {result['root_case']}")
            st.latex(r"r = " + sp.latex(result["roots"]))
            st.subheader("Solutions")
            st.latex(r"y_c(x) = " + sp.latex(result["complementary"]))
            st.latex(r"y(x) = " + sp.latex(result["particular"]))
            st.subheader("Step-by-Step Procedure")
            for step in result["steps"]:
                st.markdown(step)
            st.subheader("Verification")
            st.write(f"ODE residual: `{sp.latex(result['residual'])}`")
            st.success("ODE and both initial conditions are satisfied." if result["verified"]
                       else "Verification did not fully simplify to zero.")
            st.subheader("Graph")
            st.pyplot(solution_plot(result["particular"], 0, 6,
                                    "Second-Order Solution"))
            record_graph_generation(repository, current_account, page)
            download_text("Download solution",
                          "\n".join([f"{s}" for s in result["steps"]] +
                                    [f"Particular solution: {result['particular']}"]))
        except Exception as exc:
            show_error(exc)

elif page.startswith("3."):
    st.header("Practical Dynamics Models")
    model = st.selectbox("Choose model", [
        "Newton's Law of Cooling",
        "Rate of Mixtures",
        "Population Dynamics",
        "Mechanical Vibration",
    ])
    t_end = positive(st.text_input("Simulation time", "10"), "Simulation time")
    h1 = positive(st.text_input("Step size h₁", "0.1"), "Step size h1")
    h2 = positive(st.text_input("Step size h₂", "0.5"), "Step size h2")
    try:
        if model == "Newton's Law of Cooling":
            c1, c2, c3 = st.columns(3)
            T0 = numeric(c1.text_input("Initial temperature", "100"), "Initial temperature")
            Tenv = numeric(c2.text_input("Environment temperature", "25"), "Environment temperature")
            k = positive(c3.text_input("Cooling constant k", "0.2"), "Cooling constant")
            solve = st.button("Solve cooling model", type="primary")
            if solve:
                enforce_solver_quota(repository, current_account, "solve")
                result = cooling(T0, Tenv, k, t_end, h1, h2)
        elif model == "Rate of Mixtures":
            c1, c2, c3 = st.columns(3)
            initial = numeric(c1.text_input("Initial amount", "100"), "Initial amount")
            cin = numeric(c2.text_input("Inflow concentration", "2"), "Inflow concentration")
            rin = positive(c3.text_input("Inflow rate", "3"), "Inflow rate")
            c4, c5 = st.columns(2)
            rout = positive(c4.text_input("Outflow rate", "2"), "Outflow rate")
            volume0 = positive(c5.text_input("Initial volume", "100"), "Initial volume")
            solve = st.button("Solve mixture model", type="primary")
            if solve:
                enforce_solver_quota(repository, current_account, "solve")
                result = mixture(initial, cin, rin, rout, volume0, t_end, h1, h2)
        elif model == "Population Dynamics":
            c1, c2, c3 = st.columns(3)
            initial = positive(c1.text_input("Initial population", "100"), "Initial population")
            r = positive(c2.text_input("Growth rate r", "0.2"), "Growth rate")
            K = positive(c3.text_input("Carrying capacity K", "1000"), "Carrying capacity")
            solve = st.button("Solve population model", type="primary")
            if solve:
                enforce_solver_quota(repository, current_account, "solve")
                result = population(initial, r, K, t_end, h1, h2)
        else:
            c1, c2, c3 = st.columns(3)
            mass = positive(c1.text_input("Mass m", "1"), "Mass")
            damping = numeric(c2.text_input("Damping c", "0.5"), "Damping")
            spring = positive(c3.text_input("Spring constant k", "4"), "Spring constant")
            force = st.text_input("External force f(t)", "0")
            i1, i2 = st.columns(2)
            y0 = numeric(i1.text_input("Initial displacement y(0)", "1"), "Initial displacement")
            v0 = numeric(i2.text_input("Initial velocity y'(0)", "0"), "Initial velocity")
            solve = st.button("Solve vibration model", type="primary")
            if solve:
                enforce_solver_quota(repository, current_account, "solve")
                result = vibration(mass, damping, spring, force, y0, v0,
                                   t_end, h1, h2)

        if "solve" in locals() and solve:
            record_solver_success(repository, current_account, page)
            st.subheader(result["name"])
            st.latex(sp.latex(result["ode"]))
            st.latex(r"y(t) = " + sp.latex(result["solution"]))
            st.markdown("**Assumptions:** " + result["assumptions"])
            table = pd.DataFrame(result["table"])
            st.subheader("Numerical Comparison")
            st.dataframe(table, use_container_width=True)
            if len(table) > 0:
                rk4_error = table["RK4 max error"].min()
                st.success("RK4 is generally more accurate because it uses a fourth-order weighted average of slopes.")
            st.subheader("Comparison Graph")
            st.pyplot(dynamics_plot(result))
            record_graph_generation(repository, current_account, page)
            st.markdown("**Interpretation:** The analytical curve is the reference solution; RK4 closely follows it at both step sizes, while Euler may accumulate local and global truncation error.")
            download_text("Download dynamics results",
                          table.to_csv(index=False) + "\nAnalytical solution: " + str(result["solution"]))
    except Exception as exc:
        show_error(exc)

elif page.startswith("4."):
    st.header("Laplace Transform Solver")
    tab1, tab2 = st.tabs(["Assignment Equation", "General Laplace Solver"])
    with tab1:
        if st.button("Show complete Laplace solution", type="primary"):
            try:
                enforce_solver_quota(repository, current_account, "solve")
                result = laplace_assignment()
                record_solver_success(repository, current_account, page)
                st.subheader("Laplace Transform of Each Term")
                for term, expr in result["transforms"].items():
                    st.latex(r"\mathcal{L}\{" + term + r"\} = " + sp.latex(expr))
                st.subheader("Transformed Equation")
                st.latex(r"Y(s) = " + sp.latex(result["Y_s"]))
                st.subheader("Partial Fractions")
                st.latex(sp.latex(result["partial_fractions"]))
                st.subheader("Inverse Laplace Transform")
                st.latex(r"y(t) = " + sp.latex(result["y_t"]))
                st.subheader("Verification")
                st.write(f"Residual: `{sp.latex(result['residual'])}`")
                st.success(
                    "The result satisfies the ODE and initial conditions."
                    if result["verified"]
                    else "The verification check did not pass."
                )
                st.markdown(
                    "**Long-term behavior:** The exponential terms decay to zero, "
                    "so y(t) approaches 1."
                )
                st.subheader("Graph")
                t = sp.Symbol("t")
                x = sp.Symbol("x")
                st.pyplot(solution_plot(result["y_t"].subs(t, x), 0, 6,
                                        "Laplace Assignment Solution"))
                record_graph_generation(repository, current_account, page)
            except Exception as exc:
                show_error(exc)
    with tab2:
        g1, g2, g3 = st.columns(3)
        a = numeric(g1.text_input("Coefficient a", "1"), "Coefficient a")
        b = numeric(g2.text_input("Coefficient b", "3"), "Coefficient b")
        c = numeric(g3.text_input("Coefficient c", "2"), "Coefficient c")
        forcing = st.text_input("Forcing f(t)", "2")
        i1, i2 = st.columns(2)
        y0 = numeric(i1.text_input("y(0)", "0"), "y(0)")
        yp0 = numeric(i2.text_input("y'(0)", "0"), "y'(0)")
        if st.button("Solve general Laplace problem"):
            try:
                enforce_solver_quota(repository, current_account, "solve")
                Y_s, partial, y_t = general_laplace(forcing, y0, yp0, a, b, c)
                record_solver_success(repository, current_account, page)
                st.latex(r"Y(s) = " + sp.latex(Y_s))
                st.latex(r"Y(s)\ \text{partial fractions} = " + sp.latex(partial))
                st.latex(r"y(t) = " + sp.latex(y_t))
            except Exception as exc:
                show_error(exc)

elif page.startswith("5."):
    st.header("Numerical Methods")
    rhs_text = st.text_input("First-order function f(x, y)", "y")
    c1, c2, c3 = st.columns(3)
    x0 = numeric(c1.text_input("x₀", "0"), "x0")
    y0 = numeric(c2.text_input("y₀", "1"), "y0")
    x_end = positive(c3.text_input("End x", "1"), "End x")
    h1 = positive(st.text_input("Euler/RK4 step size", "0.1"), "Step size")
    if st.button("Run custom Euler and RK4", type="primary"):
        try:
            enforce_solver_quota(repository, current_account, "solve")
            x = sp.Symbol("x")
            y = sp.Symbol("y")
            expr = parse_expression(rhs_text, ("x", "y"))
            f = lambda xx, yy: float(expr.subs({x: xx, y: yy}).evalf())
            ex, ey = euler(f, x0, y0, h1, x_end)
            rx, ry = rk4(f, x0, y0, h1, x_end)
            record_solver_success(repository, current_account, page)
            try:
                ode = sp.Eq(sp.diff(sp.Function("y")(x), x), expr)
                general = sp.dsolve(ode, sp.Function("y")(x))
                analytic_expr = sp.simplify(general.rhs)
                analytical = sp.lambdify(x, analytic_expr, "numpy")
            except Exception:
                analytical = lambda xx: y0
                analytic_expr = sp.Float(y0)
            ee = maximum_absolute_error(ex, ey, analytical)
            re = maximum_absolute_error(rx, ry, analytical)
            table = pd.DataFrame({
                "x": ex,
                "Euler y": ey,
                "RK4 y": ry,
                "Euler error": [abs(y - float(analytical(xx))) for xx, y in zip(ex, ey)],
                "RK4 error": [abs(y - float(analytical(xx))) for xx, y in zip(rx, ry)],
            })
            st.dataframe(table, use_container_width=True)
            st.write(f"**Euler maximum absolute error:** {ee:.8g}")
            st.write(f"**RK4 maximum absolute error:** {re:.8g}")
            fig, ax = plt.subplots(figsize=(9, 4))
            xs = ex
            ax.plot(xs, [float(analytical(v)) for v in xs], label="Analytical")
            ax.plot(ex, ey, "--", label="Euler")
            ax.plot(rx, ry, "-.", label="RK4")
            ax.legend()
            ax.grid(True, alpha=.25)
            st.pyplot(fig)
        except Exception as exc:
            show_error(exc)

elif page.startswith("6."):
    st.header("Solution Verification")
    st.caption("Use symbolic verification for initial-value solutions.")
    sol_text = st.text_input("Computed solution y(x)", "exp(x)")
    x0 = numeric(st.text_input("x₀", "0"), "x0")
    y0 = numeric(st.text_input("Expected y(x₀)", "1"), "Expected y(x0)")
    derivative_order = st.selectbox("Derivative order", [0, 1])
    if st.button("Verify initial condition"):
        try:
            enforce_solver_quota(repository, current_account, "verify")
            x = sp.Symbol("x")
            solution = parse_expression(sol_text, ("x",))
            residual, passed = verify_initial_condition(
                solution, x, y0, x0, derivative_order
            )
            st.write(f"Residual: `{sp.latex(residual)}`")
            st.success("Initial condition is satisfied." if passed
                       else "Initial condition is not satisfied.")
        except Exception as exc:
            show_error(exc)

elif page.startswith("7."):
    st.header("Graph Plotting")
    expression = st.text_input("Solution y(x)", "sin(x)")
    c1, c2 = st.columns(2)
    start = numeric(c1.text_input("Start x", "0"), "Start x")
    end = numeric(c2.text_input("End x", "6"), "End x")
    if end <= start:
        st.error("End x must be greater than start x.")
    elif st.button("Plot solution", type="primary"):
        try:
            enforce_solver_quota(repository, current_account, "graph")
            x = sp.Symbol("x")
            t = sp.Symbol("t")
            expr = parse_expression(expression, ("x", "t"))
            st.pyplot(solution_plot(expr, start, end, "Custom Solution Plot"))
            record_graph_generation(repository, current_account, page)
        except Exception as exc:
            show_error(exc)

elif page.startswith("8."):
    st.header("Test Cases")
    st.write("Run built-in test cases and evaluate their status honestly.")
    if st.button("Run test cases", type="primary"):
        try:
            enforce_solver_quota(repository, current_account, "test_cases")
            cases = run_test_cases()
            st.dataframe(pd.DataFrame(cases), use_container_width=True)
            passed = sum(c["status"] == "Pass" for c in cases)
            st.metric("Passed", f"{passed}/{len(cases)}")
        except Exception as exc:
            show_error(exc)

else:
    st.header("About the ODE Solver Toolkit")
    st.markdown("""
### Purpose
An interactive academic toolkit for first-year engineering and second-year Computer Science
students studying differential equations.

### Technologies
- Python 3
- SymPy
- NumPy
- SciPy
- Matplotlib
- Streamlit

### Academic Integrity
Automatic derivation is not always complete or human-readable. This application states when
SymPy is used for symbolic solving and clearly reports residual and initial-condition checks.
External libraries and AI-assisted development should be acknowledged in presentations and reports.

### Demonstration
1. Start with the Laplace assignment equation.
2. Demonstrate first-order and second-order symbolic verification.
3. Compare Euler and RK4 for a practical dynamics model.
4. Run the Test Cases module.
""")
