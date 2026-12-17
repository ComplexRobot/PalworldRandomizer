from collections.abc import Iterator
from contextlib import ExitStack, contextmanager

from driver.driver_error import DriverError
from driver.step_failure import StepFailure
from macos.accessibility import Accessibility, Element
from macos.core_foundation import CoreFoundation
from macos.launched_process import LaunchedProcess
from macos.no_answer import NoAnswer

WINDOWS = "AXWindows"
ROLE = "AXRole"
SUBROLE = "AXSubrole"
WINDOW_ROLE = "AXWindow"
STANDARD_WINDOW = "AXStandardWindow"
FOCUSED_WINDOW = "AXFocusedWindow"
FRONTMOST = "AXFrontmost"
FOCUSED_ELEMENT = "AXFocusedUIElement"
MINIMIZED = "AXMinimized"
FIND_STEP = "find the app window"
EXPECTED_WINDOW = "a standard window of the app"


# The app's window as the accessibility interface reports it: the first standard window of the app's process.
class AppWindow:
    # Finds the window of the process through the accessibility calls.
    def __init__(self, accessibility: Accessibility, core: CoreFoundation, process: LaunchedProcess) -> None:
        self._accessibility = accessibility
        self._core = core
        self._process = process

    # The window's element for the time of the block. Fails the step when the app has no standard window or gives no
    # answer to the read of its windows or of a window's role, as while it starts, so that a wait reads again. Fails
    # with DriverError once the app exited.
    @contextmanager
    def element(self) -> Iterator[Element]:
        self._accessibility.require_trust()
        self._require_running()

        with self._accessibility.application(self._process.process_id) as application, ExitStack() as read:
            try:
                values = read.enter_context(self._accessibility.attributes(application, (WINDOWS,)))
            except NoAnswer as silence:
                raise _unanswered(silence) from silence

            found = values[WINDOWS] if values else None

            for window in found if isinstance(found, list) else []:
                try:
                    standard = self._is_standard_window(window)
                except NoAnswer as silence:
                    raise _unanswered(silence) from silence

                if standard:
                    yield window
                    return

        raise StepFailure(FIND_STEP, EXPECTED_WINDOW, "no standard window")

    # Whether the system sends keys to the window: its app is the frontmost app, and the window is the app's focused
    # window.
    def is_foreground(self, window: Element) -> bool:
        return all(self._focus(window))

    # What the app reports about its focus: whether it is the frontmost app and whether the window is its focused
    # window, or the error of the call that failed.
    def describe_focus(self, window: Element) -> str:
        try:
            frontmost, focused_here = self._focus(window)
        except DriverError as error:
            return f"the focus could not be read: {error}"

        return (f"the app is {'' if frontmost else 'not '}the frontmost app, and the window is "
            f"{'' if focused_here else 'not '}its focused window")

    # Whether the app is the frontmost app, and whether the window is its focused window, as the app reports them.
    def _focus(self, window: Element) -> tuple[bool, bool]:
        with self._accessibility.application(self._process.process_id) as application:
            with self._accessibility.attributes(application, (FRONTMOST, FOCUSED_WINDOW)) as values:
                if values is None:
                    return False, False

                focused = values[FOCUSED_WINDOW]
                focused_here = isinstance(focused, int) and self._core.equal(focused, window)
                return values[FRONTMOST] is True, focused_here

    # The element that has the keys within the app, for the time of the block, or None when none has them.
    @contextmanager
    def focused_element(self) -> Iterator[Element | None]:
        with self._accessibility.application(self._process.process_id) as application:
            with self._accessibility.attributes(application, (FOCUSED_ELEMENT,)) as values:
                focused = values[FOCUSED_ELEMENT] if values else None
                yield focused if isinstance(focused, int) else None

    # Asks the system to bring the app to the front, as a click on its Dock icon would.
    def activate(self) -> None:
        with self._accessibility.application(self._process.process_id) as application:
            self._accessibility.set_boolean(application, FRONTMOST, True)

    # Asks the system to minimize the window to the Dock, or to show it again.
    def set_minimized(self, minimized: bool) -> None:
        with self.element() as window:
            self._accessibility.set_boolean(window, MINIMIZED, minimized)

    # Fails with DriverError once the app exited.
    def _require_running(self) -> None:
        exit_code = self._process.exit_code()

        if exit_code is not None:
            raise DriverError(f"the app exited with code {exit_code}")

    # Whether the element is a standard window.
    def _is_standard_window(self, element: Element) -> bool:
        with self._accessibility.attributes(element, (ROLE, SUBROLE)) as values:
            return values is not None and values[ROLE] == WINDOW_ROLE and values[SUBROLE] == STANDARD_WINDOW


# The failure of the step that finds the app window, when the app gave no answer to a read the step needs.
def _unanswered(silence: NoAnswer) -> StepFailure:
    return StepFailure(FIND_STEP, EXPECTED_WINDOW, f"{silence}")
