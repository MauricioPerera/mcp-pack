"""Exact arithmetic for generated examples and their JSON Schema validators."""
import json
import math
import re
from decimal import Decimal
from fractions import Fraction
from functools import cache

from jsonschema import (Draft7Validator, Draft201909Validator, Draft202012Validator,
                        FormatChecker, SchemaError, ValidationError)
from jsonschema.validators import extend
from referencing import Registry

if __package__:
    from .generated_bounds import MAX_DIGITS, _sample_bound, interval_candidates
    from .generated_resources import SchemaObject, check_references, dialect_of, validate_resources
    from .generated_references import Scope, reference_handlers
    from .tool_schemas import compact_number
else:
    from generated_bounds import MAX_DIGITS, _sample_bound, interval_candidates
    from generated_resources import SchemaObject, check_references, dialect_of, validate_resources
    from generated_references import Scope, reference_handlers
    from tool_schemas import compact_number

MAX_ARGUMENT_SIZE = 4096


def _full_time(value):
    if not isinstance(value, str):
        return True
    hm = r"(?:[01][0-9]|2[0-3]):[0-5][0-9]"
    return re.fullmatch(rf"{hm}:[0-5][0-9](?:\.[0-9]+)?(?:[Zz]|[+-]{hm})", value) is not None


class _Formats(FormatChecker):
    def __init__(self, dialect):
        super().__init__()
        # The global checker uses Draft 3 clock times. Draft 7 onward require
        # a zone, even in the offline build without the optional RFC 3339 extra.
        if dialect in (Draft7Validator, Draft201909Validator, Draft202012Validator):
            # Check the entire string even if an optional rule accepts a final newline.
            rule, raises = dialect.FORMAT_CHECKER.checkers.get("time", (None, ()))
            self.checkers["time"] = (lambda v: _full_time(v) and (rule is None or rule(v)), raises)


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

    keywords = reference_handlers(cls)
    if "multipleOf" in cls.VALIDATORS:
        keywords["multipleOf"] = multiple_of
    exact = extend(cls, keywords, type_checker=cls.TYPE_CHECKER.redefine("integer", integer))
    evolve, descend, iter_errors = exact.evolve, exact.descend, exact.iter_errors

    def evolve_exact(self, **changes):
        if "_resolver" not in changes and isinstance(self._resolver, Scope):
            changes["_resolver"] = self._resolver.at(changes.get("schema"))
        child = evolve(self, **changes)
        target = dialect_of(child.schema, cls)
        if target is cls and type(child) is exact:
            return child
        formats = _Formats(target) if isinstance(child.format_checker, _Formats) else child.format_checker
        return _exact_validator(target)(child.schema, format_checker=formats,
                                        registry=child._registry, _resolver=child._resolver)

    def descend_exact(self, instance, schema, *args, **kwargs):
        # jsonschema 4.23 selects $ref siblings in descend using the caller's
        # dialect. Enter the destination dialect before it selects keywords.
        target = dialect_of(schema, cls)
        if target is not cls:
            child = self.evolve(schema=schema)
            return child.descend(instance, schema, *args, **kwargs)
        return descend(self, instance, schema, *args, **kwargs)

    def iter_exact(self, instance, *args, **kwargs):
        # Failed alternatives may format the entire value, even before a match.
        if isinstance(self._resolver, Scope):
            instance = schema_numbers(instance, exact=False)
        return iter_errors(self, instance, *args, **kwargs)

    exact.evolve, exact.descend, exact.iter_errors = evolve_exact, descend_exact, iter_exact
    return exact


def _check_meta(dialect, view):
    # Use exact integers inside alternatives and referenced meta-schemas too.
    meta = _exact_validator(dialect)(dialect.META_SCHEMA, registry=Registry(),
                                     format_checker=dialect.FORMAT_CHECKER)
    for error in meta.iter_errors(view):
        raise SchemaError.create_from(error)


def _validator(schema, exact):
    schema = _numbers(schema, exact, SchemaObject)
    cls = dialect_of(schema, Draft202012Validator)
    scope = Scope(validate_resources(schema, cls, _check_meta), getattr(schema, "base", ""))
    return _exact_validator(cls)(schema, registry=Registry(), _resolver=scope, format_checker=_Formats(cls))


def validator(schema, *, exact=False):
    check = _validator(schema, exact)
    check._resolver.check_input_uris(check.schema)
    return check


def output_validator(schema, *, exact=False):
    check = _validator(schema, exact)
    check_references(check, dialect_of(check.schema, Draft202012Validator))
    return check


def schema_numbers(value, exact=True):
    """Keep large exponents compact during validation, even in const and enum."""
    return _numbers(value, exact, dict)


def _numbers(value, exact, mapping):
    if isinstance(value, float) and (exact or value.is_integer()):
        value = Decimal(str(value))
    if type(value) is int or isinstance(value, Decimal):
        return compact_number(value, MAX_DIGITS)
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


def sample_number(schema, kind, full):
    low = _sample_bound(schema["minimum"]) if "minimum" in schema else -math.inf
    high = _sample_bound(schema["maximum"]) if "maximum" in schema else math.inf
    lower = _sample_bound(schema.get("exclusiveMinimum"))
    upper = _sample_bound(schema.get("exclusiveMaximum"))
    # Draft 4 switches exclude the corresponding bound, before step rounding.
    lower, upper = low if lower is True else lower, high if upper is True else upper
    if kind == "number" and "multipleOf" not in schema:
        for candidate in interval_candidates(low, high, lower, upper, full):
            try:
                return _wire_number(candidate)
            except (ValueError, OverflowError):
                continue
        raise ValueError("no exact argument in interval")
    step = Fraction(_sample_bound(schema.get("multipleOf", 1)))
    if kind == "integer":
        step = Fraction(step.numerator)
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
