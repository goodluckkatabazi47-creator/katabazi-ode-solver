# ODE SOLVER TOOLKIT

## Cover Page

**Project:** ODE Solver Toolkit  
**Institution:** Arusha Technical College  
**Course:** Differential Equations (GSU 07312)  
**Programme:** Bachelor of Computer Science, Second Year, NTA Level 7-2  

**Group Members:** [Complete during group submission]  
**Registration Numbers:** [Complete during group submission]  
**Submission Date:** [Complete during group submission]  

---

## 1. Introduction

This report documents an interactive Ordinary Differential Equation (ODE) Solver Toolkit implemented in Python. The toolkit combines symbolic computation, numerical integration, graphical visualization, verification, and academic explanations.

## 2. Objectives

The objectives are to solve first-order and second-order ODEs, demonstrate Laplace methods, model practical dynamics, implement Euler and fourth-order Runge-Kutta methods, verify solutions, and provide a professional demonstration interface.

## 3. System Requirements

The system requires Python 3, SymPy, NumPy, SciPy, Matplotlib, and Streamlit. It provides sidebar navigation, validated inputs, equations in LaTeX, graphs, numerical tables, and test reporting.

## 4. System Design

The application separates the interface from mathematical modules:

- `app.py`: Streamlit navigation and user interface
- `modules/`: equation solvers, dynamics, Laplace, numerical methods, plotting, verification, and tests
- `utils/`: safe expression parsing, validation, and formatting
- `tests/`: pytest unit tests

## 5. Part A: First-Order Differential Equations

The toolkit accepts `y' = f(x, y)`. It identifies separable/directly integrable, linear, and general cases where possible. SymPy produces the symbolic solution. The initial condition is used to determine the particular solution when possible. The residual is computed as `y' - f(x,y)`.

### Example

For `y' = y`, `y(0)=1`:

The hand solution separates variables:

`dy/y = dx`

`ln|y| = x + C`

`y = Ce^x`

Using `y(0)=1` gives `C=1`, hence `y=e^x`.

The program performs the symbolic solve and substitutes the particular solution into `y'-y=0`.

## 6. Part B: Second-Order Differential Equations

For

`ay'' + by' + cy = f(x)`,

the characteristic equation is

`ar^2 + br + c = 0`.

The resulting roots determine the complementary solution:

- two distinct real roots: `C1e^(r1x) + C2e^(r2x)`
- repeated real root: `(C1+C2x)e^(rx)`
- complex roots `alpha +/- beta i`: `e^(alpha x)[C1 cos(beta x)+C2 sin(beta x)]`

SymPy obtains the particular solution and applies initial conditions.

### Assignment-style Example

For `y''+3y'+2y=0`, `y(0)=1`, `y'(0)=0`:

The characteristic equation is `(r+1)(r+2)=0`, giving `r=-1,-2`.

`y=C1e^-x+C2e^-2x`.

Applying the initial conditions gives `y=2e^-x-e^-2x`.

## 7. Part C: Practical Dynamics and Numerical Methods

The custom Euler method is:

`y[n+1] = y[n] + h f(x[n], y[n])`.

The custom fourth-order Runge-Kutta method is:

`k1=h f(x,y)`

`k2=h f(x+h/2,y+k1/2)`

`k3=h f(x+h/2,y+k2/2)`

`k4=h f(x+h,y+k3)`

`y[n+1]=y[n]+(k1+2k2+2k3+k4)/6`.

No SciPy Euler or RK4 solver is used. Two step sizes are compared with the analytical solution. The maximum absolute error is:

`max |y_numeric(x) - y_analytical(x)|`.

Models include Newton's Law of Cooling, rate of mixtures, population dynamics, and mechanical vibration.

## 8. Part D: Laplace Transform

For

`y''+3y'+2y=2`, `y(0)=y'(0)=0`,

Laplace transformation gives:

`(s^2+3s+2)Y(s)=2/s`.

Therefore:

`Y(s)=2/[s(s+1)(s+2)]`.

Partial fractions:

`Y(s)=1/s-2/(s+1)+1/(s+2)`.

Hence:

`y(t)=1-2e^-t+e^-2t`.

Differentiation and substitution verify the ODE; both exponential terms decay, so `y(t)` tends to 1.

## 9. Part E: Program Design and Testing

The test suite covers first-order solutions, second-order solutions, Laplace solutions, Euler and RK4 accuracy, and invalid step sizes. Built-in test cases report expected output, actual output, verification state, and Pass/Fail.

## 10. Part F: Demonstration and Teamwork

### Demonstration Sequence

1. Open the Laplace assignment page.
2. Solve `y'=y` with `y(0)=1`.
3. Solve `y''+3y'+2y=2` with zero initial conditions.
4. Compare cooling or vibration using two step sizes.
5. Run test cases.

### Group Contribution Table

| Member Name | Registration Number | Responsibility | Signature |
|---|---|---|---|
| [Complete] | [Complete] | [Complete] | [Complete] |
| [Complete] | [Complete] | [Complete] | [Complete] |
| [Complete] | [Complete] | [Complete] | [Complete] |

## 11. Results and Graphs

Insert captured application graphs and numerical comparison tables here during the demonstration. Do not claim a result until it has been generated and verified by the application.

## 12. Conclusion

The ODE Solver Toolkit provides a structured environment for symbolic solving, numerical approximation, verification, and graphical interpretation. It supports learning while reporting assumptions and limitations clearly.

## 13. References

- SymPy documentation: https://docs.sympy.org/
- Streamlit documentation: https://docs.streamlit.io/
- NumPy documentation: https://numpy.org/doc/
- Matplotlib documentation: https://matplotlib.org/
- SciPy documentation: https://docs.scipy.org/
- Course notes and textbooks provided for GSU 07312

## 14. Academic Integrity and AI Assistance

SymPy may solve equations symbolically, but complete human-readable derivations are not guaranteed. Numerical algorithms are implemented directly in the toolkit. AI-assisted development was used to create the source structure and documentation, and outputs should be reviewed and tested before academic submission.
