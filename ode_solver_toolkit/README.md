# ODE Solver Toolkit

ODE Solver Toolkit is a Streamlit application for solving ordinary differential equations in an academic engineering context. It includes symbolic first- and second-order solvers, Laplace transforms, practical dynamics models, custom Euler and RK4 implementations, verification tools, plotting, test cases, and documentation.

## Features

- First-order differential equations: general and initial-value solutions, classification, residual verification, and graphs
- First-order inputs accept implicit multiplication (`2x`, `xy`, `2(x+1)`) and either `^` or `**` for powers
- Supported mathematical functions include `sin`, `cos`, `exp`, and `ln`; the interpreted equation is previewed before solving
- Second-order constant-coefficient equations: characteristic equation, roots, root classification, and symbolic solution
- Practical models: cooling, mixtures, logistic population dynamics, and mass-spring-damper vibration
- Custom Euler and fourth-order Runge-Kutta numerical methods
- Laplace assignment problem and general Laplace interface
- Safe expression parsing and understandable validation errors
- Built-in test case module and pytest unit tests
- Downloadable solution text and numerical comparison tables

## Requirements

- Python 3.10 or later
- Windows, macOS, or Linux
- Packages listed in `requirements.txt`

## Installation

Open a terminal in the project directory:

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Run the Application

In VS Code, open the project directory and run:

```powershell
streamlit run app.py
```

The application will open in the default browser, normally at `http://localhost:8501`.

## Example Inputs

### First order

- `y' = y`
- `y' = y + x`
- `y' = x*y`

### Second order

- Coefficients: `a = 1`, `b = 3`, `c = 2`
- Forcing: `2`
- Initial conditions: `y(0) = 0`, `y'(0) = 0`

### Laplace assignment

The built-in Assignment Equation tab automatically solves:

`y'' + 3y' + 2y = 2`, with `y(0) = 0` and `y'(0) = 0`.

## Testing

Run automated tests:

```powershell
pytest -q
```

Run all test cases from the app:

1. Open the `8. Test Cases` page.
2. Select `Run test cases`.
3. Review Pass/Fail and verification results.

Tests should be interpreted honestly. A test is marked Pass only if the measured condition or symbolic residual satisfies its expected result.

## Academic Use

SymPy performs symbolic computation and, where available, solves differential equations automatically. Human-readable derivations may require the method-specific explanations shown in the interface. The toolkit does not claim to derive every supported equation manually.

The project acknowledges:

- SymPy for symbolic mathematics
- NumPy and SciPy for numerical support
- Matplotlib for plotting
- Streamlit for the graphical interface
- AI-assisted software development
