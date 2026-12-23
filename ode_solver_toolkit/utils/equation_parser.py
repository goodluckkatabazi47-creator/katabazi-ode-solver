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
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return sp.Integer(node.value) if isinstance(node.value, int) else sp.Float(node.value)
    if isinstance(node, ast.Name):
        if node.id in symbols:
            return symbols[node.id]
        if node.id in FUNCTIONS:
            return FUNCTIONS[node.id]
        raise ValueError(f"Unsupported symbol '{node.id}'.")
    if isinstance(node, ast.BinOp):
        left, right = _from_ast(node.left, symbols), _from_ast(node.right, symbols)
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

    allowed_symbols = allowed_symbols or SYMBOLS
    try:
        normalized = _insert_implicit_multiplication(text.strip(), allowed_symbols)
        tree = ast.parse(normalized, mode="eval")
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


def parse_first_order(text: str):
    x = sp.Symbol("x")
    y = sp.Function("y")(x)
    cleaned = text.strip()
    if "=" in cleaned:
        left_text, cleaned = cleaned.split("=", 1)
        if left_text.strip().replace(" ", "") not in ("dy/dx", "y'", "Derivative(y,x)"):
            raise ValueError("For first-order equations, use y' = f(x, y).")
    rhs = parse_expression(cleaned, ("x", "y")).subs(sp.Symbol("y"), y)
    return x, y, rhs
