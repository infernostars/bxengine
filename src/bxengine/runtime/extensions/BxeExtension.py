from __future__ import annotations

from abc import ABC
from dataclasses import dataclass
from typing import Callable, Iterator, Sequence

from bxengine.parsing.nodes import Node


def bpp_function(
    name: str | None = None,
    node_transformer: bool = False,
    aliases: list[str] | tuple[str, ...] | str | None = None,
    category: str | None = None,
):
    """
    Annotates a function as available in the runtime.
    """
    if aliases is None:
        alias_tuple: tuple[str, ...] = ()
    elif isinstance(aliases, str):
        alias_tuple = (aliases,)
    else:
        alias_tuple = tuple(str(a) for a in aliases if str(a) != "")

    def decorator(func: Callable) -> Callable:
        func._is_bpp_function = True
        func._node_transformer = node_transformer
        func._bpp_function_name = name if name is not None else func.__name__
        func._bpp_function_aliases = alias_tuple
        func._bpp_function_category = category
        return func
    return decorator


@dataclass(frozen=True)
class BppFunctionDescriptor:
    func: Callable
    primary_name: str
    aliases: tuple[str, ...]
    resolved_names: tuple[str, ...]
    is_node_transformer: bool
    category: str | None


def iter_bpp_functions(
    ext: BxeExtensionBase | type[BxeExtensionBase],
) -> Iterator[BppFunctionDescriptor]:
    """Yield metadata for each @bpp_function-decorated attribute on an extension class or instance."""
    for attr_name in dir(ext):
        if attr_name.startswith("_"):
            continue
        attr = getattr(ext, attr_name, None)
        if attr is None or not callable(attr) or not getattr(attr, "_is_bpp_function", False):
            continue

        primary = str(getattr(attr, "_bpp_function_name", attr_name)).upper()
        aliases = tuple(
            str(alias).upper()
            for alias in getattr(attr, "_bpp_function_aliases", ())
            if str(alias) != ""
        )
        seen: set[str] = set()
        resolved: list[str] = []
        for name in (primary, *aliases):
            if name not in seen:
                seen.add(name)
                resolved.append(name)

        yield BppFunctionDescriptor(
            func=attr,
            primary_name=primary,
            aliases=aliases,
            resolved_names=tuple(resolved),
            is_node_transformer=bool(getattr(attr, "_node_transformer", False)),
            category=getattr(attr, "_bpp_function_category", None),
        )


class BxeExtensionBase(ABC):
    pass


class BxeStatelessExtension(BxeExtensionBase):
    pass


class BxeStatefulExtension(BxeExtensionBase):
    def post_parse_hook(self, nodes: Sequence[Node]):
        pass
