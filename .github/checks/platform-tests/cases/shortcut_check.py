from collections.abc import Callable
from dataclasses import dataclass

from cases.case_context import CaseContext

# Presses a shortcut and returns whether the app received it, as CaseContext.press_shortcut does.
type Press = Callable[[], bool]

# How a check presses its shortcut, through the press it is given, and requires its effect after each press the app
# received.
type Expectation = Callable[[CaseContext, Press], None]


# What a shortcut must do, as a case checks it: what it does in words, how the case prepares the app for it, and how
# the case presses it, through the press it is given, and requires its effect.
@dataclass(frozen=True)
class ShortcutCheck:
    description: str
    prepare: Callable[[CaseContext], None]
    expect: Expectation
