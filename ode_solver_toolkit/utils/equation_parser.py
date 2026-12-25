import ast
import re
import sympy as sp


SYMBOLS = ("x", "t", "y", "s")
ALLOWED_NAMES = {
    "sin", "cos", "tan", "exp", "log", "ln", "sqrt",
    "asin", "acos", "atan", "sinh", "cosh", "tanh",
    "Abs", "pi", "E", "I",
}
FUNCTIONS = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan,
    "exp": sp.exp, "log": sp.log, "ln": sp.log,
    "sqrt": sp.sqrt, "asin": sp.asin, "acos": sp.acos,
    "atan": sp.atan, "sinh": sp.sinh, "cosh": sp.cosh,
    "tanh": sp.tanh, "Abs": sp.Abs, "pi": sp.pi,
    "E": sp.E, "I": sp.I,
}
MAX_EXPRESSION_LENGTH = 512
MAX_AST_NODES = 128
MAX_NUMERIC_EXPONENT = 100


def _insert_implicit_multiplication(text: str, allowed_symbols):
    """Tokenize basic mathematical notation and insert multiplication signs."""
    tokens = re.findall(r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?|"
                        r"[A-Za-z_]\w*|\*\*|[()+\-*/^]", text)
    if "".join(tokens) != re.sub(r"\s+", "", text):
        raise ValueError(
            "Invalid mathematical expression: use numbers, variables, operators, "
            "and supported functions."
        )

    expanded = []
    for token in tokens:
        if (token not in allowed_symbols and token not in ALLOWED_NAMES
                and re.fullmatch(r"[A-Za-z]+", token)
                and all(char in allowed_symbols for char in token)):
            expanded.extend(token)
        else:
            expanded.append(token)

    result = []
    for index, token in enumerate(expanded):
        if index:
            previous = expanded[index - 1]
            ends_value = (
                previous == ")" or previous in allowed_symbols or previous in ALLOWED_NAMES
                or bool(re.fullmatch(r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", previous))
            )
            starts_value = (
                token == "(" or token in allowed_symbols or token in ALLOWED_NAMES
                or bool(re.fullmatch(r"(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?", token))
            )
            is_function_call = previous in ALLOWED_NAMES and token == "("
            if ends_value and starts_value and not is_function_call:
                result.append("*")
        result.append(token)
    return "".join(result).replace("^", "**")


def _from_ast(node, symbols):
    if isinstance(node, ast.Expression):
        return _from_ast(node.body, symbols)
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        value = sp.Integer(node.value) if type(node.value) is int else sp.Float(node.value)
        if value.is_finite is False:
            raise ValueError("Numeric values must be finite.")
        return value
    if isinstance(node, ast.Name):
        if node.id in symbols:
            return symbols[node.id]
        if node.id in FUNCTIONS:
            return FUNCTIONS[node.id]
        raise ValueError(f"Unsupported symbol '{node.id}'.")
    if isinstance(node, ast.BinOp):
        left, right = _from_ast(node.left, symbols), _from_ast(node.right, symbols)
        if isinstance(node.op, ast.Pow) and right.is_number:
            if right.is_real is not True or right.is_finite is not True:
                raise ValueError("Numeric exponents must be finite real numbers.")
            if right > MAX_NUMERIC_EXPONENT or right < -MAX_NUMERIC_EXPONENT:
                raise ValueError(
                    f"Numeric exponents must be between "
                    f"-{MAX_NUMERIC_EXPONENT} and {MAX_NUMERIC_EXPONENT}."
                )
        operators = {
            ast.Add: lambda: left + right,
            ast.Sub: lambda: left - right,
            ast.Mult: lambda: left * right,
            ast.Div: lambda: left / right,
            ast.Pow: lambda: left ** right,
        }
        operation = operators.get(type(node.op))
        if operation is None:
            raise ValueError("Unsupported mathematical operator.")
        return operation()
    if isinstance(node, ast.UnaryOp):
        operand = _from_ast(node.operand, symbols)
        if isinstance(node.op, ast.UAdd):
            return operand
        if isinstance(node.op, ast.USub):
            return -operand
        raise ValueError("Unsupported unary operator.")
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        function = FUNCTIONS.get(node.func.id)
        if function is None or node.keywords:
            raise ValueError("Unsupported mathematical function.")
        return function(*[_from_ast(arg, symbols) for arg in node.args])
    raise ValueError("Unsupported expression syntax.")


def parse_expression(text: str, allowed_symbols=None):
    """Parse a mathematical expression via a restricted AST, without eval."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("The mathematical expression cannot be empty.")
    if len(text) > MAX_EXPRESSION_LENGTH:
        raise ValueError(
            f"Mathematical expressions cannot exceed {MAX_EXPRESSION_LENGTH} characters."
        )

    if allowed_symbols is None:
        allowed_symbols = SYMBOLS
    try:
        normalized = _insert_implicit_multiplication(text.strip(), allowed_symbols)
        tree = ast.parse(normalized, mode="eval")
        if sum(1 for _ in ast.walk(tree)) > MAX_AST_NODES:
            raise ValueError(
                f"Mathematical expressions cannot contain more than "
                f"{MAX_AST_NODES} syntax elements."
            )
        symbols = {name: sp.Symbol(name) for name in allowed_symbols}
        symbols.update({name: value for name, value in FUNCTIONS.items()
                        if name in ALLOWED_NAMES})
        return _from_ast(tree, symbols)
    except (SyntaxError, TypeError, ValueError, ZeroDivisionError) as exc:
        if isinstance(exc, ValueError) and str(exc).startswith(("Invalid equation:", "Unsupported", "Invalid")):
            raise
        raise ValueError(f"Invalid mathematical expression: {exc}") from exc
    except Exception as exc:
        raise ValueError(f"Invalid mathematical expression: {exc}") from exc


def parse_constant(value, name="Value"):
    """Parse a finite real numeric value without evaluating Python input."""
    expression = parse_expression(str(value), allowed_symbols=())
    if (
        expression.is_number is not True
        or expression.is_real is not True
        or expression.is_finite is not True
    ):
        raise ValueError(f"{name} must be a finite real number.")
    return expression


def parse_first_order(text: str):
    if not isinstance(text, str) or len(text) > MAX_EXPRESSION_LENGTH:
        raise ValueError(
            f"Equations must be text no longer than {MAX_EXPRESSION_LENGTH} characters."
        )
    x = sp.Symbol("x")
    y = sp.Function("y")(x)
    cleaned = text.strip()
    if "=" in cleaned:
        left_text, cleaned = cleaned.split("=", 1)
        if left_text.strip().replace(" ", "") not in ("dy/dx", "y'", "Derivative(y,x)"):
            raise ValueError("For first-order equations, use y' = f(x, y).")
    rhs = parse_expression(cleaned, ("x", "y")).subs(sp.Symbol("y"), y)
    return x, y, rhs
