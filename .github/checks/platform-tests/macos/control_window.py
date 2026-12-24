from contextlib import AbstractContextManager
from typing import Protocol

from macos.accessibility import Element


# The window whose controls the accessibility interface reads.
class ControlWindow(Protocol):
    # The window's element, for the time of the block. Fails when the window is not there.
    def element(self) -> AbstractContextManager[Element]: ...

    # The element that has the keys, for the time of the block, or None when none has them.
    def focused_element(self) -> AbstractContextManager[Element | None]: ...
