from collections.abc import Callable
from dataclasses import dataclass

from cases.case_context import CaseContext


# One platform test case: its name, which the output and GitHub's error annotation show, its steps, and whether it needs
# contents in the page or the state of the controls from it, which the drivers of some targets do not bring.
@dataclass(frozen=True)
class Case:
    name: str
    run: Callable[[CaseContext], None]
    needs_contents: bool = False
