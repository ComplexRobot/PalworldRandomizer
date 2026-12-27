from collections.abc import Iterator
from contextlib import AbstractContextManager, contextmanager

from driver.step_failure import StepFailure
from macos.accessibility import Accessibility, Element
from macos.accessibility_attributes import CHILDREN, ROLE
from macos.app_window import AppWindow

SHEET_ROLE = "AXSheet"


# The sheet that lies over the app's window, such as the dialog for a file.
class SheetWindow:
    # Finds the sheet of the window through the accessibility calls.
    def __init__(self, accessibility: Accessibility, window: AppWindow) -> None:
        self._accessibility = accessibility
        self._window = window

    # ControlWindow: the element of the sheet. Fails the step when the window has none.
    @contextmanager
    def element(self) -> Iterator[Element]:
        with (self._window.element() as window,
            self._accessibility.attributes(window, (CHILDREN,)) as values):
            children = values[CHILDREN] if values else None
            sheet = next(filter(self._is_sheet, children if isinstance(children, list) else []), None)

            if sheet is None:
                raise StepFailure("find the dialog", "a sheet of the app's window", "no sheet")

            yield sheet

    # ControlWindow: the element that has the keys within the app.
    def focused_element(self) -> AbstractContextManager[Element | None]:
        return self._window.focused_element()

    # Whether the element is a sheet.
    def _is_sheet(self, element: Element) -> bool:
        with self._accessibility.attributes(element, (ROLE,)) as values:
            return values is not None and values[ROLE] == SHEET_ROLE
