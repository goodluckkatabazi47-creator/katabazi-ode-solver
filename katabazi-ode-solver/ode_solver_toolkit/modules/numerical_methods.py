def euler(f, x0, y0, h, x_end):
    if h <= 0:
        raise ValueError("Step size h must be greater than zero.")
    xs = [x0]
    ys = [y0]
    x, y = x0, y0
    while x < x_end - 1e-12:
        h_step = min(h, x_end - x)
        y = y + h_step * f(x, y)
        x = x + h_step
        xs.append(x)
        ys.append(y)
    return xs, ys


def rk4(f, x0, y0, h, x_end):
    if h <= 0:
        raise ValueError("Step size h must be greater than zero.")
    xs = [x0]
    ys = [y0]
    x, y = x0, y0
    while x < x_end - 1e-12:
        h_step = min(h, x_end - x)
        k1 = f(x, y)
        k2 = f(x + h_step / 2, y + h_step * k1 / 2)
        k3 = f(x + h_step / 2, y + h_step * k2 / 2)
        k4 = f(x + h_step, y + h_step * k3)
        y = y + (h_step / 6) * (k1 + 2*k2 + 2*k3 + k4)
        x = x + h_step
        xs.append(x)
        ys.append(y)
    return xs, ys


def maximum_absolute_error(numeric_x, numeric_y, analytical):
    if not numeric_x:
        return 0.0
    errors = [abs(float(y) - float(analytical(x)))
              for x, y in zip(numeric_x, numeric_y)]
    return max(errors) if errors else 0.0
