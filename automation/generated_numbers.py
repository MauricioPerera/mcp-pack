"""Exact arithmetic for generated examples and their JSON Schema validators."""
import json
import math
from decimal import Decimal
from fractions import Fraction
from functools import cache

from jsonschema import Draft202012Validator, FormatChecker, SchemaError, ValidationError
from jsonschema.validators import extend
from referencing import Registry

if __package__:
    from .generated_resources import SchemaObject, check_references, dialect_of, resource_views
else:
    from generated_resources import SchemaObject, check_references, dialect_of, resource_views

MAX_ARGUMENT_SIZE = 4096
MAX_DIGITS = 4096


def _decimal_integer(value):
    return isinstance(value, Decimal) and value == value.to_integral_value()


def _multiple(value, divisor):
    """Work with coefficients so a large exponent cannot force large allocations."""
    if not value:
        return True
    left, right = (Decimal(str(x)) if isinstance(x, float) else Decimal(x)
                   for x in (value, divisor))
    a, b = left.as_tuple(), right.as_tuple()
    shift = a.exponent - b.exponent
    if shift < 0 and -shift >= len(a.digits):
        return False
    numerator = int(Decimal((0, a.digits, 0)))
    denominator = int(Decimal((0, b.digits, 0)))
    if shift < 0:  # The power is bounded by the supplied coefficient length.
        return numerator % (denominator * 10 ** -shift) == 0
    return (numerator * pow(10, shift, denominator)) % denominator == 0


@cache
def _exact_validator(cls):
    def integer(check, value):
        return cls.TYPE_CHECKER.is_type(value, "integer") or _decimal_integer(value)

    def multiple_of(check, divisor, value, schema):
        if check.is_type(value, "number") and not _multiple(value, divisor):
            yield ValidationError(f"{value!r} is not a multiple of {divisor}")

    keywords = {"multipleOf": multiple_of} if "multipleOf" in cls.VALIDATORS else {}
    exact = extend(cls, keywords, type_checker=cls.TYPE_CHECKER.redefine("integer", integer))
    evolve = exact.evolve
    descend = exact.descend

    def evolve_exact(self, **changes):
        # A nested $schema switches back to the stock class. Preserve the
        # chosen dialect and reference scope while restoring our local rules.
        child = evolve(self, **changes)
        if type(child) is exact:
            return child
        return _exact_validator(type(child))(child.schema, format_checker=child.format_checker,
                                             registry=child._registry, _resolver=child._resolver)

    def descend_exact(self, instance, schema, *args, **kwargs):
        # jsonschema 4.23 selects $ref siblings in descend using the caller's
        # dialect. Enter the destination dialect before it selects keywords.
        target = dialect_of(schema, cls)
        if target is not cls:
            child = _exact_validator(target)(schema, format_checker=self.format_checker,
                                              registry=self._registry, _resolver=self._resolver)
            return child.descend(instance, schema, *args, **kwargs)
        return descend(self, instance, schema, *args, **kwargs)

    exact.evolve = evolve_exact
    exact.descend = descend_exact
    return exact


def validator(schema, *, exact=False):
    schema = _numbers(schema, exact, SchemaObject)
    cls = dialect_of(schema, Draft202012Validator)
    for dialect, view in resource_views(schema, cls):
        # Use exact integers inside alternatives and referenced meta-schemas too.
        meta = _exact_validator(dialect)(dialect.META_SCHEMA, registry=Registry(),
                                         format_checker=dialect.FORMAT_CHECKER)
        for error in meta.iter_errors(view):
            raise SchemaError.create_from(error)
    return _exact_validator(cls)(schema, registry=Registry(), format_checker=FormatChecker())


def output_validator(schema, *, exact=False):
    check = validator(schema, exact=exact)
    check_references(check, dialect_of(check.schema, Draft202012Validator))
    return check


def schema_numbers(value, exact=True):
    """Keep large exponents compact during validation, even in const and enum."""
    return _numbers(value, exact, dict)


def _numbers(value, exact, mapping):
    if isinstance(value, float) and (exact or value.is_integer()):
        value = Decimal(str(value))
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError("non-finite number")
        if not value:
            return 0
        if value.adjusted() < MAX_DIGITS and _decimal_integer(value):
            return int(value)
        return value
    if isinstance(value, list):
        return [_numbers(item, exact, mapping) for item in value]
    if isinstance(value, dict):
        return mapping((key, _numbers(item, exact, mapping)) for key, item in value.items())
    return value


def _wire_number(value):
    """Permit only decimals that survive the JSON encoder's round trip."""
    if isinstance(value, Decimal):
        value = schema_numbers(value)
        if isinstance(value, int):
            return value
    elif isinstance(value, Fraction) and value.denominator == 1:
        return value.numerator
    number = float(value)
    if not math.isfinite(number) or type(value)(str(number)) != value:
        raise ValueError("inexact argument")
    return number


def wire_arguments(args):
    """Return JSON-native arguments only if their encoding fits the call budget."""
    wire = json.dumps(args, default=_wire_number, allow_nan=False)
    return json.loads(wire) if len(wire) <= MAX_ARGUMENT_SIZE else None


def _sample_bound(value):
    value = schema_numbers(value)
    if isinstance(value, Decimal):
        if value.adjusted() >= MAX_DIGITS or value.as_tuple().exponent < -MAX_DIGITS:
            raise ValueError("number outside sampling budget")
        return Fraction(value)
    return value


def sample_number(schema, kind, full):
    step = Fraction(_sample_bound(schema.get("multipleOf", 1)))
    if kind == "integer":
        step = Fraction(step.numerator)
    low = _sample_bound(schema["minimum"]) if "minimum" in schema else -math.inf
    high = _sample_bound(schema["maximum"]) if "maximum" in schema else math.inf
    lower = _sample_bound(schema.get("exclusiveMinimum"))
    upper = _sample_bound(schema.get("exclusiveMaximum"))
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
