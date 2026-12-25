from collections.abc import Callable
from dataclasses import dataclass

from cases.case_context import CaseContext


# What a shortcut must do, as a case checks it: what it does in words, how the case prepares the app for it, and how the
# case requires its effect after the press.
@dataclass(frozen=True)
class ShortcutCheck:
    description: str
    prepare: Callable[[CaseContext], None]
    require_effect: Callable[[CaseContext], None]
