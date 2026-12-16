from collections.abc import Callable
from dataclasses import dataclass

from cases.case_context import CaseContext


# One platform test case: its name, which the output and GitHub's error annotation show, and its steps.
@dataclass(frozen=True)
class Case:
    name: str
    run: Callable[[CaseContext], None]
