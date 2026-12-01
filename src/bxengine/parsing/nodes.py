from dataclasses import dataclass, field
from typing import List
from bxengine.spans import SpanData

class Node:
    pass

class Nodes:
    @dataclass(frozen=True)
    class Error(Node):
        message: str
        range: SpanData

    """
    This is only used internally, package users do not need to handle _Complete.
    """
    @dataclass(frozen=True)
    class _Complete(Node):
        range: SpanData

    @dataclass(frozen=True)
    class OuterText(Node):
        value: str
        range: SpanData

    @dataclass(frozen=True)
    class Function(Node):
        name: str
        arguments: List[Node]
        range: SpanData
        upper_name: str = field(init=False, repr=False, compare=False)
        is_macro_call: bool = field(init=False, repr=False, compare=False)

        def __post_init__(self) -> None:
            upper = self.name.upper()
            object.__setattr__(self, "upper_name", upper)
            object.__setattr__(self, "is_macro_call", upper.startswith("@"))

    @dataclass(frozen=True)
    class Number(Node):
        value: str
        range: SpanData

    @dataclass(frozen=True)
    class StringNode(Node):
        value: str
        range: SpanData
