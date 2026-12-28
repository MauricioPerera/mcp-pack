"""Exact arithmetic for generated examples and their JSON Schema validators."""
import json
import math
from decimal import Decimal
from fractions import Fraction
from functools import cache

from jsonschema import Draft202012Validator, FormatChecker, ValidationError
from jsonschema.validators import extend, validator_for
from referencing import Registry

MAX_ARGUMENT_SIZE = 4096
MAX_DIGITS = 4096


@cache
def _with_exact_multiples(cls):
    # A probe may supply a native float for a decimal schema. Mixed modulo
    # can underflow, and Decimal modulo alone is limited by context precision.
    if "multipleOf" not in cls.VALIDATORS:
        return cls

    def multiple_of(check, divisor, value, schema):
        if check.is_type(value, "number") and schema_numbers(value) % schema_numbers(divisor):
            yield ValidationError(f"{value!r} is not a multiple of {divisor}")

    return extend(cls, {"multipleOf": multiple_of})


def validator(schema, *, exact=False):
    # Probes validate ordinary JSON floats. In generated sessions, use the
    # exact representation on both sides of each comparison.
    schema = schema_numbers(schema, exact)
    cls = validator_for(schema, default=Draft202012Validator)
    cls.check_schema(schema)
    return _with_exact_multiples(cls)(schema, registry=Registry(), format_checker=FormatChecker())


def schema_numbers(value, exact=True):
    # Use exact quotients for multipleOf, even when the quotient would
    # exceed the Decimal context precision. Bound exponent expansion.
    if isinstance(value, float) and (exact or value.is_integer()):
        value = Decimal(str(value))
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError("non-finite number")
        if not value:
            return 0
        if value.adjusted() < MAX_DIGITS and value == value.to_integral_value():
            return int(value)
        if not exact:
            return value
        if value.adjusted() >= MAX_DIGITS or value.as_tuple().exponent < -MAX_DIGITS:
            raise ValueError("number outside validation budget")
        return Fraction(value)
    if isinstance(value, list):
        return [schema_numbers(item, exact) for item in value]
    if isinstance(value, dict):
        return {key: schema_numbers(item, exact) for key, item in value.items()}
    return value


def _wire_number(value):
    """Permit only decimals that survive the JSON encoder's round trip."""
    if value.denominator == 1:
        return value.numerator
    number = float(value)
    if not math.isfinite(number) or Fraction(str(number)) != value:
        raise ValueError("inexact argument")
    return number


def wire_arguments(args):
    """Return JSON-native arguments only if their encoding fits the call budget."""
    wire = json.dumps(args, default=_wire_number, allow_nan=False)
    return json.loads(wire) if len(wire) <= MAX_ARGUMENT_SIZE else None


def sample_number(schema, kind, full):
    step = Fraction(schema_numbers(schema.get("multipleOf", 1)))
    if kind == "integer":
        step = Fraction(step.numerator)
    low = schema_numbers(schema["minimum"]) if "minimum" in schema else -math.inf
    high = schema_numbers(schema["maximum"]) if "maximum" in schema else math.inf
    lower = schema_numbers(schema.get("exclusiveMinimum"))
    upper = schema_numbers(schema.get("exclusiveMaximum"))
    if type(lower) in (int, Fraction):
        low = max(low, (math.floor(lower / step) + 1) * step)
    if type(upper) in (int, Fraction):
        high = min(high, (math.ceil(upper / step) - 1) * step)
    x = min(high, max(low, step * (2 if full else 1)))
    candidate = (math.ceil(x / step) if x == low else math.floor(x / step)) * step
    if candidate.denominator == 1:
        return candidate.numerator
    # For any step p/q, p is itself a multiple. Try it when a generated
    # fraction cannot travel as JSON. Never substitute constants or examples.
    try:
        _wire_number(candidate)
    except (ValueError, OverflowError):
        if low <= step.numerator <= high:
            return step.numerator
        raise
    return candidate
