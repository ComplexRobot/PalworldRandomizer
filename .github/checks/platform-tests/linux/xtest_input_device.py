from Xlib import X, XK

from driver.clock import Clock
from driver.driver_error import DriverError
from driver.input_device import InputDevice
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from linux.x_server import XServer

BUTTONS = {MouseButton.LEFT: 1, MouseButton.MIDDLE: 2, MouseButton.RIGHT: 3}
# The button that X11 takes for a notch of the wheel toward the user.
WHEEL_BUTTON = 5
# The names of the keysyms. A key that is missing here has the name that Key gives it.
KEYSYM_NAMES = {Key.CONTROL: "Control_L", Key.SHIFT: "Shift_L", Key.ALT: "Alt_L", Key.COMMAND: "Super_L",
    Key.TAB: "Tab", Key.LEFT: "Left", Key.RIGHT: "Right", Key.ESCAPE: "Escape",
    Key.ENTER: "Return"}
LATIN_1 = (range(0x20, 0x7F), range(0xA0, 0x100))
UNICODE_KEYSYM = 0x01000000

# The seconds between two clicks of a series. Under xfwm4, a click a millisecond after another one sometimes does not
# reach the page. No hand clicks that fast.
CLICK_PAUSE_SECONDS = 0.05


# Sends input through the X server's XTEST extension, which the X server handles as input of its own keyboard and
# pointer and sends to the window that has the focus or lies under the pointer. COMMAND is the Super key.
class XTestInputDevice(InputDevice):
    # Sends through the X server and pauses with the clock.
    def __init__(self, server: XServer, clock: Clock) -> None:
        self._server = server
        self._clock = clock

    # Moves the pointer to the point, rounded to whole pixels.
    def move_pointer(self, point: Point) -> None:
        self._server.fake_input(X.MotionNotify, left=round(point.left), top=round(point.top))

    # Presses and releases the button count times, with a pause before each time but the first.
    def click(self, button: MouseButton, count: int) -> None:
        for index in range(count):
            if index > 0:
                self._clock.sleep(CLICK_PAUSE_SECONDS)

            self.press_button(button)
            self.release_button(button)

    # Presses the button.
    def press_button(self, button: MouseButton) -> None:
        self._server.fake_input(X.ButtonPress, BUTTONS[button])

    # Releases the button.
    def release_button(self, button: MouseButton) -> None:
        self._server.fake_input(X.ButtonRelease, BUTTONS[button])

    # Presses and releases the button of the wheel for each notch.
    def turn_wheel(self, notches: int) -> None:
        for _ in range(notches):
            self._server.fake_input(X.ButtonPress, WHEEL_BUTTON)
            self._server.fake_input(X.ButtonRelease, WHEEL_BUTTON)

    # Presses the key.
    def press_key(self, key: Key | str) -> None:
        self._server.fake_input(X.KeyPress, self._keycode(key))

    # Releases the key.
    def release_key(self, key: Key | str) -> None:
        self._server.fake_input(X.KeyRelease, self._keycode(key))

    # Types each character with the key that types it, with Shift held for a character on a key's shifted level.
    def type_text(self, text: str) -> None:
        for character in text:
            keycode, shifted = self._server.key(_keysym(character))

            if shifted:
                self.press_key(Key.SHIFT)

            try:
                self._server.fake_input(X.KeyPress, keycode)
                self._server.fake_input(X.KeyRelease, keycode)
            finally:
                if shifted:
                    self.release_key(Key.SHIFT)

    # The keycode of the key. Fails for a character that its key types only with Shift.
    def _keycode(self, key: Key | str) -> int:
        if isinstance(key, Key):
            return self._server.key(XK.string_to_keysym(KEYSYM_NAMES.get(key, key.value)))[0]

        keycode, shifted = self._server.key(_keysym(key))

        if shifted:
            raise DriverError(f"the keyboard layout types {key!r} only with Shift held")

        return keycode


# The keysym of the character: its code for Latin-1, else its code in the keysym range for Unicode.
def _keysym(character: str) -> int:
    code = ord(character)
    return code if any(code in codes for codes in LATIN_1) else UNICODE_KEYSYM | code
