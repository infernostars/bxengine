import re
from typing import Any


_ITERATION_LIMIT = 131072
_INVALID_MACRO_NAME_RE = re.compile(r'[\\\s\[\]"“”]')


def _safe_cut(s: Any, num: int = 15) -> str:
    text = s if type(s) is str else str(s)
    return text[:num] + ("..." if len(text) > num else "")


def _is_number(v: Any) -> bool:
    t = type(v)
    if t is int or t is float:
        return True
    try:
        float(v)
        return True
    except (ValueError, TypeError):
        return False


def _is_whole(v: Any) -> bool:
    t = type(v)
    if t is int:
        return True
    if t is bool:
        return False
    if t is float:
        return v.is_integer()
    if isinstance(v, bool):
        return False
    try:
        i = int(v)
        f = float(v)
        return f - i == 0
    except (ValueError, TypeError, OverflowError):
        return False


def _equal_repr(v: Any) -> int | str | list:
    if _is_number(v):
        return str(float(v))
    return v


def _validate_variable_name(name: str) -> None:
    if type(name) is str:
        if name.isascii() and name.isidentifier():
            return
    elif not isinstance(name, str):
        raise NameError(f"Variable name must be a string: {_safe_cut(name)}")
    elif name.isascii() and name.isidentifier():
        return
    raise NameError(
        f"Variable name must be only letters, underscores and numbers, "
        f"and cannot start with a number: {_safe_cut(name)}"
    )


def _validate_macro_name(name: str) -> None:
    if not isinstance(name, str):
        raise NameError(f"Macro name must be a string: {_safe_cut(name)}")
    if name == "":
        raise NameError("Macro name cannot be empty")
    if _INVALID_MACRO_NAME_RE.search(name):
        raise NameError(
            "Macro name cannot contain spaces, brackets, quotes, or backslashes: "
            f"{_safe_cut(name)}"
        )

