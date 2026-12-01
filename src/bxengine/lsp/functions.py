from __future__ import annotations

from functools import lru_cache

from bxengine.docs import FunctionDoc, get_docs
from bxengine.runtime.extensions.BxeExtension import BxeExtensionBase
from bxengine.runtime.extensions.builtin import create_default_builtin_extensions
from bxengine.runtime.extensions.discord_stub import (
    BrainGlobalExtension,
    BrainUserExtension,
    DiscordStubExtension,
)

FunctionInfo = FunctionDoc


@lru_cache(maxsize=1)
def get_function_catalog() -> tuple[FunctionDoc, ...]:
    providers: list[BxeExtensionBase] = [
        *create_default_builtin_extensions(),
        BrainGlobalExtension(),
        BrainUserExtension(),
        DiscordStubExtension(),
    ]

    all_infos: dict[str, FunctionDoc] = {}
    for provider in providers:
        all_infos.update(get_docs(type(provider)))

    return tuple(sorted(all_infos.values(), key=lambda i: (i.category, i.is_alias, i.name)))
