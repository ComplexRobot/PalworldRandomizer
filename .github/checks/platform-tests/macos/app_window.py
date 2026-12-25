from collections.abc import Iterator
from contextlib import ExitStack, contextmanager

from driver.driver_error import DriverError
from driver.point import Point
from driver.rectangle import Rectangle
from driver.step_failure import StepFailure
from macos.accessibility import VALUE_POINT, VALUE_SIZE, Accessibility, Element
from macos.accessibility_attributes import (FOCUSED_ELEMENT, FOCUSED_WINDOW, FRONTMOST, MINIMIZED, POSITION, ROLE, SIZE,
    SUBROLE, WINDOW_ROLE, WINDOWS)
from macos.core_foundation import CoreFoundation
from macos.front_app import describe_front_app
from macos.no_answer import NoAnswer
from macos.running_owner import RunningOwner

STANDARD_WINDOW = "AXStandardWindow"
FIND_STEP = "find the app window"
EXPECTED_WINDOW = "a standard window of the app"


# The app's window as the accessibility interface reports it: the first standard window of the app's process.
class AppWindow:
    # Finds the window of the process through the accessibility calls.
    def __init__(self, accessibility: Accessibility, core: CoreFoundation, process: RunningOwner) -> None:
        self._accessibility = accessibility
        self._core = core
        self._process = process

    # The window's element for the time of the block. Fails the step when the app has no standard window or gives no
    # answer to the read of its windows or of a window's role, as while it starts, so that a wait reads again. The
    # failure of a role read without answer carries a note of that read. Fails with DriverError once the app exited.
    @contextmanager
    def element(self) -> Iterator[Element]:
        self._accessibility.require_trust()
        self._process.require_running()

        with self._accessibility.application(self._process.process_id) as application, ExitStack() as read:
            try:
                values = read.enter_context(self._accessibility.attributes(application, (WINDOWS,)))
            except NoAnswer as silence:
                raise _unanswered(silence) from silence

            found = values[WINDOWS] if values else None
            windows = found if isinstance(found, list) else []

            for index, window in enumerate(windows):
                try:
                    standard = self._is_standard_window(window)
                except NoAnswer as silence:
                    failure = _unanswered(silence)
                    failure.add_note(self._describe_silence(window, index, len(windows)))
                    raise failure from silence

                if standard:
                    yield window
                    return

        raise StepFailure(FIND_STEP, EXPECTED_WINDOW, "no standard window")

    # Whether the system sends keys to the window, and the reason: whether the app reports that it is the frontmost app,
    # else which app the system has in front, and whether the window is the app's focused window.
    def read_focus(self, window: Element) -> tuple[bool, str]:
        with (self._accessibility.application(self._process.process_id) as application,
            self._accessibility.attributes(application, (FRONTMOST, FOCUSED_WINDOW)) as found):
            values = found or {}
            frontmost = values.get(FRONTMOST) is True
            focused = values.get(FOCUSED_WINDOW)
            focused_here = isinstance(focused, int) and self._core.equal(focused, window)

        app = "the app is the frontmost app"

        if not frontmost:
            app = f"the app is not the frontmost app, which is {describe_front_app()}"

        window_part = f"the window is {'' if focused_here else 'not '}its focused window"
        return frontmost and focused_here, f"{app}, and {window_part}"

    # The element that has the keys within the app, for the time of the block, or None when none has them.
    @contextmanager
    def focused_element(self) -> Iterator[Element | None]:
        with self._accessibility.application(self._process.process_id) as application:
            with self._accessibility.attributes(application, (FOCUSED_ELEMENT,)) as values:
                focused = values[FOCUSED_ELEMENT] if values else None
                yield focused if isinstance(focused, int) else None

    # The subrole of the element that a click at the point on the screen reaches, or None for one that has none. The
    # title bar of a window in full screen is no part of the window's element, so only its place leads to its buttons.
    def subrole_at(self, point: Point) -> object:
        with self._accessibility.element_at(point) as element:
            with self._accessibility.attributes(element, (SUBROLE,)) as values:
                return values[SUBROLE] if values else None

    # Asks the system to bring the app to the front, as a click on its Dock icon would.
    def activate(self) -> None:
        with self._accessibility.application(self._process.process_id) as application:
            self._accessibility.set_boolean(application, FRONTMOST, True)

    # Asks the system to minimize the window to the Dock, or to show it again.
    def set_minimized(self, minimized: bool) -> None:
        with self.element() as window:
            self._accessibility.set_boolean(window, MINIMIZED, minimized)

    # Asks the system to give the window the bounds, which it does without the hold that a drag meets at the Dock and at
    # the edges of the screen.
    def set_bounds(self, bounds: Rectangle) -> None:
        with self.element() as window:
            self._accessibility.set_numbers(window, SIZE, VALUE_SIZE, (bounds.width, bounds.height))
            self._accessibility.set_numbers(window, POSITION, VALUE_POINT, (bounds.left, bounds.top))

    # The note of a role read of the window without answer: how many windows the app listed, the window's index among
    # them and the result of one more read of the window's role, which only the note holds.
    def _describe_silence(self, window: Element, index: int, count: int) -> str:
        try:
            again = "a standard window" if self._is_standard_window(window) else "not a standard window"
        except DriverError as error:
            again = f"{type(error).__name__}: {error}"

        return (f"The role read without answer was on window {index} of the {count} that {WINDOWS} listed; one more "
            f"read of that window right after: {again}")

    # Whether the element is a standard window.
    def _is_standard_window(self, element: Element) -> bool:
        with self._accessibility.attributes(element, (ROLE, SUBROLE)) as values:
            return values is not None and values[ROLE] == WINDOW_ROLE and values[SUBROLE] == STANDARD_WINDOW


# The failure of the step that finds the app window, when the app gave no answer to a read the step needs.
def _unanswered(silence: NoAnswer) -> StepFailure:
    return StepFailure(FIND_STEP, EXPECTED_WINDOW, f"{silence}")
