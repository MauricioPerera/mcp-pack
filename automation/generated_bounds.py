"""Combine exact numeric constraints on a single field for bounded sampling."""
from decimal import Decimal
from fractions import Fraction
from math import ceil, floor, gcd, inf, isfinite, lcm, nextafter

if __package__:
    from .tool_schemas import compact_number
else:
    from tool_schemas import compact_number

MAX_DIGITS = 4096


def _sample_bound(value):
    if isinstance(value, float):
        value = Decimal(str(value))
    if type(value) is int or isinstance(value, Decimal):
        value = compact_number(value, MAX_DIGITS)
    if isinstance(value, Decimal):
        if value.adjusted() >= MAX_DIGITS or value.as_tuple().exponent < -MAX_DIGITS:
            raise ValueError("number outside sampling budget")
        return Fraction(value)
    return value


def interval_candidates(low, high, lower, upper, full):
    """Use exact endpoints or an interior value when the schema has no step."""
    left = type(lower) in (int, Fraction) and lower >= low
    right = type(upper) in (int, Fraction) and upper <= high
    low, high = lower if left else low, upper if right else high
    if low > high or (low == high and (left or right)):
        return
    # Preserve the usual integral sample if it fits. A narrower window may
    # admit only a fractional endpoint or a value strictly between the bounds.
    first = low if low == -inf else floor(low) + 1 if left else ceil(low)
    last = high if high == inf else ceil(high) - 1 if right else floor(high)
    if first <= last:
        integer = Fraction(min(last, max(first, 2 if full else 1)))
        yield integer
    if not left and low != -inf:
        yield Fraction(low)
    if not right and high != inf:
        yield Fraction(high)
    if first <= last:
        # An integer can satisfy two oneOf alternatives, even in an open ray.
        for value in (integer + Fraction(1, 2), integer - Fraction(1, 2)):
            if low < value < high:
                yield value
    if low == -inf or high == inf or low >= high:
        return
    middle = (Fraction(low) + high) / 2
    yield middle
    # The midpoint may round to an excluded endpoint. Compare the decimal
    # spelling of each adjacent float to the original exact bounds.
    try:
        closest = float(middle)
    except OverflowError:
        return
    for value in (closest, nextafter(closest, inf), nextafter(closest, -inf)):
        if isfinite(value):
            nearby = Fraction(str(value))
            if low < nearby < high and nearby != middle:
                yield nearby


def number_candidates(schema, kind, full):
    """Produce exact candidates in a fixed order, keeping declared steps."""
    low = _sample_bound(schema["minimum"]) if "minimum" in schema else -inf
    high = _sample_bound(schema["maximum"]) if "maximum" in schema else inf
    lower = _sample_bound(schema.get("exclusiveMinimum"))
    upper = _sample_bound(schema.get("exclusiveMaximum"))
    # Draft 4 switches exclude the corresponding bound, before step rounding.
    lower, upper = low if lower is True else lower, high if upper is True else upper
    if kind == "number" and "multipleOf" not in schema:
        yield from interval_candidates(low, high, lower, upper, full)
        return
    step = Fraction(_sample_bound(schema.get("multipleOf", 1)))
    if kind == "integer":
        step = Fraction(step.numerator)
    if type(lower) in (int, Fraction):
        low = max(low, (floor(lower / step) + 1) * step)
    if type(upper) in (int, Fraction):
        high = min(high, (ceil(upper / step) - 1) * step)
    if low > high:
        return
    x = min(high, max(low, step * (2 if full else 1)))
    candidate = (ceil(x / step) if x == low else floor(x / step)) * step
    # The numerator of a reduced step is itself an exact multiple.
    for value in (candidate, Fraction(step.numerator), candidate + step, candidate - step):
        if low <= value <= high:
            yield value


def numeric_constraints(parts, kind):
    """Reduce steps and bounds only. Other keywords keep their original scope."""
    constraints = {"type": kind}
    step = None
    for rule, _, _ in parts:
        if not isinstance(rule, dict):
            continue
        if "multipleOf" in rule:
            divisor = Fraction(_sample_bound(rule["multipleOf"]))
            if step is None:
                step = divisor
            else:
                # For reduced fractions the least shared multiple is lcm(p)/gcd(q).
                numerator = lcm(step.numerator, divisor.numerator)
                if numerator >= 10 ** MAX_DIGITS:
                    raise ValueError("combined step outside sampling budget")
                step = Fraction(numerator, gcd(step.denominator, divisor.denominator))
        for limit, choose in (("minimum", max), ("maximum", min)):
            strict = "exclusive" + limit.capitalize()
            for key in (limit, strict):
                if key not in rule:
                    continue
                value = rule[key]
                if type(value) is bool:
                    if not value:
                        continue
                    # Draft 4 excludes only the bound in this same declaration.
                    value = rule[limit]
                number = _sample_bound(value)
                constraints[key] = choose(number, constraints.get(key, number))
    if step is not None:
        constraints["multipleOf"] = step
    return constraints
