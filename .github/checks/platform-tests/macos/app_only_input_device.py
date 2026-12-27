from driver.clock import Clock
from driver.driver_error import DriverError
from driver.mouse_button import MouseButton
from driver.permission_refused import PermissionRefused
from driver.point import Point
from driver.step_failure import StepFailure
from driver.synchronizer import POLL_SECONDS
from driver.window_owner import WindowOwner
from macos.accessibility import Accessibility, Element
from macos.accessibility_attributes import DESCRIPTION, ROLE, SUBROLE, TITLE
from macos.core_graphics import OWNER_ID, OWNER_NAME, CoreGraphics
from macos.quartz_input_device import EVENT_GAP_SECONDS, QuartzInputDevice

EXPECTED = "an element of the app under the pointer"
DESCRIBED = (ROLE, SUBROLE, TITLE, DESCRIPTION)
NO_WINDOW = "a process with no window on the screen"
# The seconds after a first failed question about the element under the pointer in which another one can succeed.
ANSWER_SECONDS = 1


# A QuartzInputDevice that clicks, presses a button or turns the wheel only where the element under the pointer, the one
# the accessibility interface reports a click there reaches, belongs to the app's process. Fails the step before it
# sends the input otherwise, naming that element and the process that owns it by the name of its window on the screen.
class AppOnlyInputDevice(QuartzInputDevice):
    # Posts through the graphics calls, waits on the clock for event_gap_seconds after each event, and asks the
    # accessibility interface which process owns the element under the pointer.
    def __init__(self, graphics: CoreGraphics, clock: Clock, accessibility: Accessibility, process: WindowOwner,
        event_gap_seconds: float = EVENT_GAP_SECONDS) -> None:
        super().__init__(graphics, clock, event_gap_seconds)
        self._accessibility = accessibility
        self._process = process

    # Clicks the button count times in a row where the pointer is, once an element of the app is there.
    def click(self, button: MouseButton, count: int) -> None:
        self._require_app(f"click the {button.value} button")
        super().click(button, count)

    # Presses the button where the pointer is and holds it, once an element of the app is there.
    def press_button(self, button: MouseButton) -> None:
        self._require_app(f"press the {button.value} button")
        super().press_button(button)

    # Turns the wheel where the pointer is, once an element of the app is there.
    def turn_wheel(self, notches: int) -> None:
        self._require_app("turn the wheel")
        super().turn_wheel(notches)

    # Fails the step unless the element under the pointer belongs to the app's process. Asks again after a failed call
    # until ANSWER_SECONDS passed since the first one, but not after a refused permission.
    def _require_app(self, step: str) -> None:
        point = self._where()
        deadline = None

        while True:
            try:
                self._check_owner(step, point)
                return
            except PermissionRefused:
                raise
            except DriverError:
                deadline = deadline or self._clock.now() + ANSWER_SECONDS

                if self._clock.now() >= deadline:
                    raise

            self._clock.sleep(POLL_SECONDS)

    # Asks once which process owns the element at the point, and fails the step unless it is the app's.
    def _check_owner(self, step: str, point: Point) -> None:
        with self._accessibility.element_at(point) as element:
            owner = self._accessibility.process_id(element)

            if owner == self._process.process_id:
                return

            described = self._describe(element)

        raise StepFailure(f"{step} at {point}", EXPECTED, f"{described} of {self._owner_name(owner)}, process {owner}")

    # The element's role, subrole, title and description, those it has.
    def _describe(self, element: Element) -> str:
        with self._accessibility.attributes(element, DESCRIBED) as values:
            if values is None:
                return "an element that no longer exists"

            return "the element " + ", ".join(f"{name} {values[name]!r}" for name in DESCRIBED if values[name])

    # The name of the process with the id, as the window server lists it for the process's windows on the screen.
    def _owner_name(self, process_id: int) -> str:
        return next((str(window.get(OWNER_NAME)) for window in self._graphics.windows_on_screen()
            if window.get(OWNER_ID) == process_id), NO_WINDOW)
