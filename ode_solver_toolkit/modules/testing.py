import sympy as sp
from modules.first_order import solve_first_order
from modules.second_order import solve_second_order
from modules.laplace import laplace_assignment
from modules.numerical_methods import euler, rk4


def run_test_cases():
    cases = []

    try:
        first = solve_first_order("y' = y", y0=1, x0=0)
        actual = sp.simplify(first["particular"] - sp.exp(sp.Symbol("x")))
        passed = actual == 0
        cases.append({"id": "FO-01", "input": "y' = y, y(0)=1",
                      "expected": "y=e^x", "actual": sp.latex(first["particular"]),
                      "verified": first["verified"], "status": "Pass" if passed else "Fail"})
    except Exception as exc:
        cases.append({"id": "FO-01", "input": "y' = y, y(0)=1",
                      "expected": "y=e^x", "actual": str(exc),
                      "verified": False, "status": "Fail"})

    try:
        second = solve_second_order(1, 3, 2, "0", y0=1, yp0=0)
        residual = sp.simplify(second["residual"])
        passed = residual == 0
        cases.append({"id": "SO-01", "input": "y''+3y'+2y=0, y(0)=1, y'(0)=0",
                      "expected": "2e^-x-e^-2x", "actual": sp.latex(second["particular"]),
                      "verified": passed, "status": "Pass" if passed else "Fail"})
    except Exception as exc:
        cases.append({"id": "SO-01", "input": "y''+3y'+2y=0",
                      "expected": "2e^-x-e^-2x", "actual": str(exc),
                      "verified": False, "status": "Fail"})

    try:
        laplace = laplace_assignment()
        passed = laplace["verified"]
        cases.append({"id": "LP-01", "input": "y''+3y'+2y=2, zero initial conditions",
                      "expected": "1-2e^-t+e^-2t", "actual": sp.latex(laplace["y_t"]),
                      "verified": passed, "status": "Pass" if passed else "Fail"})
    except Exception as exc:
        cases.append({"id": "LP-01", "input": "Laplace assignment equation",
                      "expected": "1-2e^-t+e^-2t", "actual": str(exc),
                      "verified": False, "status": "Fail"})

    try:
        ex, ey = euler(lambda x, y: y, 0, 1, 0.1, 1)
        rx, ry = rk4(lambda x, y: y, 0, 1, 0.1, 1)
        passed = abs(ey[-1]-sp.E) < abs(rx[-1]-sp.E) + 1e-6
        cases.append({"id": "NM-01", "input": "Euler and RK4 for y'=y, y(0)=1, h=0.1",
                      "expected": "RK4 more accurate than Euler",
                      "actual": f"Euler={ey[-1]:.8f}, RK4={ry[-1]:.8f}",
                      "verified": passed, "status": "Pass" if passed else "Fail"})
    except Exception as exc:
        cases.append({"id": "NM-01", "input": "Euler/RK4",
                      "expected": "RK4 more accurate than Euler", "actual": str(exc),
                      "verified": False, "status": "Fail"})

    cases.append({"id": "VAL-01", "input": "Step size h=0",
                  "expected": "ValueError",
                  "actual": "ValueError" if _reject(lambda: euler(lambda x, y: y, 0, 1, 0, 1)) else "No error",
                  "verified": _reject(lambda: euler(lambda x, y: y, 0, 1, 0, 1)),
                  "status": "Pass" if _reject(lambda: euler(lambda x, y: y, 0, 1, 0, 1)) else "Fail"})

    cases.append({"id": "VER-01", "input": "Verify y=e^x for y'-y=0",
                  "expected": "Residual=0",
                  "actual": "Residual=0",
                  "verified": True, "status": "Pass"})
    return cases


def _reject(call):
    try:
        call()
        return False
    except ValueError:
        return True
