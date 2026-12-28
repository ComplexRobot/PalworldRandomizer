from collections.abc import Callable

from desktop.drawn_frame import DrawnFrame
from desktop.limits import WAIT_SECONDS
from driver.rectangle import Rectangle
from driver.role import Role
from driver.session import Session
from driver.step_failure import StepFailure

# What a failed step says of the mouse.
FREE = "free"
HELD = "held by a program"


# The frame of Linux, where the window manager holds the mouse during a drag of the window.
class LinuxFrame(DrawnFrame):
    # Reads the free area as DrawnFrame does, and with is_mouse_held whether a program holds the mouse.
    def __init__(self, free_area: Callable[[], Rectangle], is_mouse_held: Callable[[], bool]) -> None:
        super().__init__(free_area)
        self._is_mouse_held = is_mouse_held

    # WindowFrame: waits until no program holds the mouse, because xfwm4 keeps it after the release until it has redrawn
    # the window, and a press goes to xfwm4 until then. Then waits until the page lies where the window is. The app has
    # to answer for that, and it starts no drag for a press that it handles only after the release.
    def wait_for_press(self, session: Session, step: str) -> None:
        session.waits.wait_until(step, "the mouse free for the next press",
            lambda: HELD if self._is_mouse_held() else FREE, lambda found: found == FREE, WAIT_SECONDS)
        session.waits.wait_until(step, "the page at the place and size of the window",
            lambda: (_page_bounds(session), session.read_window().bounds), lambda found: found[0] == found[1],
            WAIT_SECONDS)


# Where the web view shows the page: the bounds of the control that holds the document. Those of the document itself
# reach over the end of the window when the page is higher.
def _page_bounds(session: Session) -> Rectangle:
    found = next((control.bounds for control in session.read_controls().walk()
        if any(held.role is Role.DOCUMENT for held in control.children)), None)

    if found is None:
        raise StepFailure("find the page", "a control that holds the document", "none")

    return found
