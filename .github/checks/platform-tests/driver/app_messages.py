from driver.clock import Clock
from driver.control import Control
from driver.control_reader import ControlReader
from driver.driver_error import DriverError
from driver.input_device import InputDevice
from driver.mouse_button import MouseButton
from driver.no_window_error import NoWindowError
from driver.permission_refused import PermissionRefused
from driver.role import Role
from driver.step_failure import StepFailure
from driver.synchronizer import wait_until

# The seconds for which a message must stand still. A window manager can still move one that just opened, and a click
# would miss its button then.
STILL_SECONDS = 0.5


# The messages that the desktop app shows outside of its page, one at a time.
class AppMessages:
    # Reads the message with the reader, which fails with a NoWindowError while the app shows none and with another
    # DriverError when it shows several. Clicks the buttons with the device and measures time with the clock.
    def __init__(self, reader: ControlReader, device: InputDevice, clock: Clock) -> None:
        self._reader = reader
        self._device = device
        self._clock = clock

    # The controls of the message, none while the app shows no message. Fails when the message cannot be read.
    def controls(self) -> list[Control]:
        try:
            return list(self._reader.read_controls().walk())
        except NoWindowError:
            return []

    # The buttons of the message by their names once it stands still, and none before that.
    def buttons(self) -> dict[str, Control]:
        return _buttons(self._still_controls())

    # Waits until the app shows a message with a button that stands still, and returns its texts and its buttons by
    # their names. Names the last failed read when the limit ends with one.
    def wait_for_message(self, limit_seconds: float) -> tuple[str, dict[str, Control]]:
        started = self._clock.now()
        found = wait_until(self._clock, "show a message", "a message with buttons", self._still_controls,
            lambda controls: bool(_buttons(controls)), limit_seconds)
        waited = self._clock.now() - started
        print(f"The message showed {waited:.1f} s after the test began to wait for it.", flush=True)
        return " ".join(control.name for control in found), _buttons(found)

    # Clicks the button of the message.
    def click(self, button: Control) -> None:
        self._device.move_pointer(button.bounds.center)
        self._uncover(button)
        self._device.click(MouseButton.LEFT, 1)

    # Brings the message to the front while the pointer is on the button, on a system that opens messages behind other
    # windows. Does nothing on the others.
    def _uncover(self, button: Control) -> None:
        pass

    # The controls of the message once it stands still, and none before that. A read that fails for another reason than
    # a refused permission fails its step, so that a wait reads again.
    def _still_controls(self) -> list[Control]:
        try:
            before = self.controls()
            self._clock.sleep(STILL_SECONDS)
            after = self.controls()
        except PermissionRefused:
            raise
        except DriverError as failure:
            raise StepFailure("read the message", "the controls of one message", f"{failure}") from failure

        return after if after == before else []


# The buttons among the controls by their names.
def _buttons(controls: list[Control]) -> dict[str, Control]:
    return {control.name: control for control in controls if control.role is Role.BUTTON}
