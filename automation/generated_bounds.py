"""Combine exact numeric constraints on a single field for bounded sampling."""
from decimal import Decimal
from fractions import Fraction
from math import ceil, floor, gcd, inf, lcm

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
        yield Fraction(min(last, max(first, 2 if full else 1)))
    if not left and low != -inf:
        yield Fraction(low)
    if not right and high != inf:
        yield Fraction(high)
    if low != -inf and high != inf and low < high:
        middle = (Fraction(low) + high) / 2
        yield middle
        # The exact midpoint may have no JSON float representation. Compare
        # the proposed decimal on the wire against both original bounds.
        try:
            nearby = Fraction(str(float(middle)))
        except (ValueError, OverflowError):
            return
        if low < nearby < high and nearby != middle:
            yield nearby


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
