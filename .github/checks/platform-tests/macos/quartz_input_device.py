from typing import NamedTuple

from cases.geometry import contains
from driver.clock import Clock
from driver.driver_error import DriverError
from driver.input_device import InputDevice
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from macos.core_graphics import BOUNDS, LAYER, OWNER_ID, OWNER_NAME, CoreGraphics
from macos.places import window_area

# The seconds after each key and mouse event.
EVENT_GAP_SECONDS = 0.05

# The same in Safari and in a test that measures how quickly the desktop app answers. Both apps take the events in their
# order without the longer pause.
SHORT_EVENT_GAP_SECONDS = 0.01

FLAGS_CHANGED = 12
MOUSE_MOVED = 5
# The lines by which a notch of the wheel toward the user turns.
WHEEL_NOTCH = -1
CHARACTER_CODE = 0


# The kinds of the events of a button, press, release and move while held, and the button's number.
class _ButtonEvents(NamedTuple):
    pressed: int
    released: int
    dragged: int
    number: int


# The code of a key and the flag that it holds down as a modifier, 0 for a key that is none.
class _KeyCode(NamedTuple):
    code: int
    modifier: int = 0


BUTTON_EVENTS = {
    MouseButton.LEFT: _ButtonEvents(pressed=1, released=2, dragged=6, number=0),
    MouseButton.MIDDLE: _ButtonEvents(pressed=25, released=26, dragged=27, number=2),
    MouseButton.RIGHT: _ButtonEvents(pressed=3, released=4, dragged=7, number=1),
}
KEY_CODES = {
    Key.CONTROL: _KeyCode(59, 1 << 18),
    Key.SHIFT: _KeyCode(56, 1 << 17),
    Key.ALT: _KeyCode(58, 1 << 19),
    Key.COMMAND: _KeyCode(55, 1 << 20),
    Key.F10: _KeyCode(109),
    Key.TAB: _KeyCode(48),
    Key.LEFT: _KeyCode(123),
    Key.RIGHT: _KeyCode(124),
    Key.UP: _KeyCode(126),
    Key.DOWN: _KeyCode(125),
    Key.ESCAPE: _KeyCode(53),
    Key.ENTER: _KeyCode(36),
}
# The key code of the key that types each character without Shift on the US keyboard layout the runner uses.
CHARACTER_CODES = {
    "a": 0, "s": 1, "d": 2, "f": 3, "h": 4, "g": 5, "z": 6, "x": 7, "c": 8, "v": 9, "b": 11, "q": 12, "w": 13,
    "e": 14, "r": 15, "y": 16, "t": 17, "1": 18, "2": 19, "3": 20, "4": 21, "6": 22, "5": 23, "=": 24, "9": 25,
    "7": 26, "-": 27, "8": 28, "0": 29, "]": 30, "o": 31, "u": 32, "[": 33, "i": 34, "p": 35, "l": 37, "j": 38,
    "'": 39, "k": 40, ";": 41, "\\": 42, ",": 43, "/": 44, "n": 45, "m": 46, ".": 47, " ": 49, "`": 50,
}


# Sends input as Quartz events posted into the system's input path at the HID level, where a user's mouse and
# keyboard events enter it, so that the window server routes each to the window under the pointer or the key window.
# Each event carries the flags of the modifier keys held down, and a move while a button is held is a drag.
class QuartzInputDevice(InputDevice):
    # Posts through the graphics calls and waits on the clock for event_gap_seconds after each event.
    def __init__(self, graphics: CoreGraphics, clock: Clock, event_gap_seconds: float = EVENT_GAP_SECONDS) -> None:
        self._graphics = graphics
        self._clock = clock
        self._event_gap_seconds = event_gap_seconds
        self._held_buttons: list[MouseButton] = []
        self._held_modifiers: list[Key] = []
        self._pointer: Point | None = None

    # InputDevice: the windows on the screen that cover the point, the front one first, each by its process and layer.
    # They include a window that the accessibility interface does not know, which can take a click unseen. The Dock
    # always has a clear one over the whole screen, which lets every click through.
    def describe_place(self, point: Point) -> str:
        windows = [f"{window.get(OWNER_NAME)} (process {window.get(OWNER_ID)}, layer {window.get(LAYER)})"
            for window in self._graphics.windows_on_screen() if contains(window_area(window.get(BOUNDS)), point)]
        return f"the window of {' over that of '.join(windows)}" if windows else "no window"

    # Moves the pointer to the point, dragging the button held last.
    def move_pointer(self, point: Point) -> None:
        if self._held_buttons:
            events = BUTTON_EVENTS[self._held_buttons[-1]]
            self._post_mouse(events.dragged, point, events.number, 1)
        else:
            self._post_mouse(MOUSE_MOVED, point, 0, 0)

        self._pointer = point

    # Clicks the button count times in a row where the pointer is, each click numbered so that the system counts
    # them as one multiple click.
    def click(self, button: MouseButton, count: int) -> None:
        events = BUTTON_EVENTS[button]
        point = self._where()

        for click_count in range(1, count + 1):
            self._post_mouse(events.pressed, point, events.number, click_count)
            self._post_mouse(events.released, point, events.number, click_count)

    # Presses the button where the pointer is and holds it.
    def press_button(self, button: MouseButton) -> None:
        events = BUTTON_EVENTS[button]
        self._post_mouse(events.pressed, self._where(), events.number, 1)
        self._held_buttons.append(button)

    # Releases the held button where the pointer is.
    def release_button(self, button: MouseButton) -> None:
        events = BUTTON_EVENTS[button]
        self._post_mouse(events.released, self._where(), events.number, 1)

        if button in self._held_buttons:
            self._held_buttons.remove(button)

    # Turns the wheel by one notch after the other.
    def turn_wheel(self, notches: int) -> None:
        for _ in range(notches):
            self._graphics.post_wheel(WHEEL_NOTCH, self._flags())
            self._clock.sleep(self._event_gap_seconds)

    # Presses the key and holds it. A modifier key changes the flags of its own event and of those that follow, unless
    # its event could not be sent.
    def press_key(self, key: Key | str) -> None:
        code, modifier = _code(key)

        if not modifier:
            self._post_key(code, True)
            return

        self._held_modifiers.append(key)

        try:
            self._post_key(code, True, FLAGS_CHANGED)
        except DriverError:
            self._held_modifiers.remove(key)
            raise

    # Releases the held key.
    def release_key(self, key: Key | str) -> None:
        code, modifier = _code(key)

        if key in self._held_modifiers:
            self._held_modifiers.remove(key)

        self._post_key(code, False, FLAGS_CHANGED if modifier else None)

    # Types each character of the text as a key press and release that carries the character.
    def type_text(self, text: str) -> None:
        for character in text:
            code = CHARACTER_CODES.get(character.lower(), CHARACTER_CODE)
            self._post_key(code, True, text=character)
            self._post_key(code, False, text=character)

    # Posts a mouse event with the held modifiers and waits a moment for the system to route it.
    def _post_mouse(self, kind: int, point: Point, number: int, click_count: int) -> None:
        self._graphics.post_mouse(kind, point, number, click_count, self._flags())
        self._clock.sleep(self._event_gap_seconds)

    # Posts a key event with the held modifiers and waits a moment for the system to route it.
    def _post_key(self, code: int, down: bool, kind: int | None = None, text: str = "") -> None:
        self._graphics.post_key(code, down, self._flags(), kind, text)
        self._clock.sleep(self._event_gap_seconds)

    # Where this device last moved the pointer, or where the system has it before the first move.
    def _where(self) -> Point:
        return self._pointer if self._pointer is not None else self._graphics.pointer()

    # The flags of the modifier keys held down.
    def _flags(self) -> int:
        flags = 0

        for key in self._held_modifiers:
            flags |= KEY_CODES[key].modifier

        return flags


# The code of the key.
def _code(key: Key | str) -> _KeyCode:
    if isinstance(key, Key):
        return KEY_CODES[key]

    if key not in CHARACTER_CODES:
        raise DriverError(f"no key types {key!r} without Shift on the runner's keyboard layout")

    return _KeyCode(CHARACTER_CODES[key])
