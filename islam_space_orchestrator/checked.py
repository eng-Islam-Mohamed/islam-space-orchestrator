"""Check outside data against a declared shape, in plain Python.

Windows can refuse to load unsigned compiled libraries (Smart App Control), so the parts
that the app cannot work without must not need one.
"""

import copy
import re
from types import NoneType, UnionType
from typing import Literal, Union, get_args, get_origin, get_type_hints

MISSING = object()


class Invalid(ValueError):
    def __init__(self, loc: tuple, message: str):
        self.loc, self.message = loc, message
        super().__init__(f"{'.'.join(map(str, loc))}: {message}")


class Field:
    def __init__(self, default=MISSING, *, min_length=None, max_length=None, pattern=None, ge=None, le=None):
        self.default, self.pattern = default, pattern
        self.min_length, self.max_length, self.ge, self.le = min_length, max_length, ge, le

    def check(self, value, loc):
        if value is None:
            return
        if self.min_length is not None and len(value) < self.min_length:
            raise Invalid(loc, f"Use at least {self.min_length}.")
        if self.max_length is not None and len(value) > self.max_length:
            raise Invalid(loc, f"Use at most {self.max_length}.")
        if self.pattern is not None and not re.fullmatch(self.pattern, value):
            raise Invalid(loc, "This value has the wrong form.")
        if self.ge is not None and value < self.ge or self.le is not None and value > self.le:
            raise Invalid(loc, "This number is outside the limits.")


def convert(kind, value, strict, loc):
    """Return the value as the declared type. Text becomes a number or a yes/no only when not strict."""
    origin, inside = get_origin(kind), get_args(kind)
    if origin in (Union, UnionType):
        if value is None and NoneType in inside:
            return None
        return convert(next(item for item in inside if item is not NoneType), value, strict, loc)
    if origin is Literal:
        if any(type(value) is type(option) and value == option for option in inside):
            return value
        raise Invalid(loc, "Use one of: " + ", ".join(map(str, inside)) + ".")
    if origin is list and type(value) is list:
        return [convert(inside[0], item, strict, (*loc, number)) for number, item in enumerate(value)]
    if origin is dict and type(value) is dict:
        return {convert(inside[0], key, strict, (*loc, key)): convert(inside[1], item, strict, (*loc, key))
                for key, item in value.items()}
    if isinstance(kind, type) and issubclass(kind, Model):
        return kind.check(value, loc)
    if type(value) is kind:
        return value
    if not strict and kind is int:
        if isinstance(value, str) and re.fullmatch(r"\s*[+-]?[0-9]{1,18}\s*", value) or isinstance(value, float) and value.is_integer():
            return int(value)
    if not strict and kind is bool and str(value).lower() in {"true", "false", "1", "0"}:
        return str(value).lower() in {"true", "1"}
    raise Invalid(loc, f"Expected {getattr(kind, '__name__', getattr(origin, '__name__', kind))}.")


class Model:
    """Declare fields as annotations. A strict model takes exact types and refuses unknown names."""

    _strict = False
    _fields: dict = {}

    def __init_subclass__(cls, strict=None, **kwargs):
        super().__init_subclass__(**kwargs)
        if strict is not None:
            cls._strict = strict
        cls._fields = {}
        for name, kind in get_type_hints(cls).items():
            if not name.startswith("_"):
                rule = getattr(cls, name, MISSING)
                cls._fields[name] = kind, rule if isinstance(rule, Field) else Field(rule)

    @classmethod
    def check(cls, raw, loc=()):
        if type(raw) is not dict:
            raise Invalid(loc, "Expected an object.")
        item = cls()
        item._given = set(raw) & set(cls._fields)
        for name, (kind, rule) in cls._fields.items():
            if name in raw:
                value = convert(kind, raw[name], cls._strict, (*loc, name))
                rule.check(value, (*loc, name))
            elif rule.default is MISSING:
                raise Invalid((*loc, name), "This value is required.")
            else:
                value = copy.deepcopy(rule.default)
            setattr(item, name, value)
        if cls._strict and (unknown := next((name for name in raw if name not in cls._fields), None)) is not None:
            raise Invalid((*loc, unknown), "This name is not known.")
        return item

    def dump(self, given_only=False):
        def plain(value):
            if isinstance(value, Model):
                return value.dump(given_only)
            return [plain(item) for item in value] if isinstance(value, list) else value
        return {name: plain(getattr(self, name)) for name in self._fields if not given_only or name in self._given}
