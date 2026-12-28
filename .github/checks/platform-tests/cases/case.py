from collections.abc import Callable
from dataclasses import dataclass

from cases.case_context import CaseContext


# One platform test case: its name, which the output and GitHub's error annotation show, its steps, and whether it needs
# a page that takes orders, such as one for contents or for the state of a control. The page of some targets takes none.
@dataclass(frozen=True)
class Case:
    name: str
    run: Callable[[CaseContext], None]
    needs_page_orders: bool = False
