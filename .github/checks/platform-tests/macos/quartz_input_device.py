from driver.clock import Clock
from driver.driver_error import DriverError
from driver.input_device import InputDevice
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from macos.core_graphics import CoreGraphics

EVENT_GAP_SECONDS = 0.05
FLAGS_CHANGED = 12
MOUSE_MOVED = 5
CHARACTER_CODE = 0
# The event kinds of each button: press, release and move while held, and the button's number.
BUTTON_EVENTS = {
    MouseButton.LEFT: (1, 2, 6, 0),
    MouseButton.MIDDLE: (25, 26, 27, 2),
}
# The key code of each key that types no character, and the modifier flag it holds down for a modifier.
KEY_CODES = {
    Key.CONTROL: (59, 1 << 18),
    Key.SHIFT: (56, 1 << 17),
    Key.ALT: (58, 1 << 19),
    Key.COMMAND: (55, 1 << 20),
    Key.TAB: (48, 0),
    Key.LEFT: (123, 0),
    Key.RIGHT: (124, 0),
    Key.UP: (126, 0),
    Key.DOWN: (125, 0),
    Key.ENTER: (36, 0),
    Key.ESCAPE: (53, 0),
    Key.HOME: (115, 0),
    Key.END: (119, 0),
    Key.F6: (97, 0),
    Key.F8: (100, 0),
    Key.F10: (109, 0),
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
    # Posts through the graphics calls and waits on the clock between events.
    def __init__(self, graphics: CoreGraphics, clock: Clock) -> None:
        self._graphics = graphics
        self._clock = clock
        self._held_buttons: list[MouseButton] = []
        self._held_modifiers: list[Key] = []
        self._pointer: Point | None = None

    # Moves the pointer to the point, dragging the button held last.
    def move_pointer(self, point: Point) -> None:
        if self._held_buttons:
            _, _, dragged, number = BUTTON_EVENTS[self._held_buttons[-1]]
            self._post_mouse(dragged, point, number, 1)
        else:
            self._post_mouse(MOUSE_MOVED, point, 0, 0)

        self._pointer = point

    # Clicks the button count times in a row where the pointer is, each click numbered so that the system counts
    # them as one multiple click.
    def click(self, button: MouseButton, count: int) -> None:
        pressed, released, _, number = BUTTON_EVENTS[button]
        point = self._where()

        for click_count in range(1, count + 1):
            self._post_mouse(pressed, point, number, click_count)
            self._post_mouse(released, point, number, click_count)

    # Presses the button where the pointer is and holds it.
    def press_button(self, button: MouseButton) -> None:
        pressed, _, _, number = BUTTON_EVENTS[button]
        self._post_mouse(pressed, self._where(), number, 1)
        self._held_buttons.append(button)

    # Releases the held button where the pointer is.
    def release_button(self, button: MouseButton) -> None:
        _, released, _, number = BUTTON_EVENTS[button]
        self._post_mouse(released, self._where(), number, 1)

        if button in self._held_buttons:
            self._held_buttons.remove(button)

    # Presses the key and holds it. A modifier key changes the flags of the events that follow.
    def press_key(self, key: Key | str) -> None:
        code, modifier = _code(key)

        if isinstance(key, Key) and modifier:
            self._held_modifiers.append(key)

        self._post_key(code, True, FLAGS_CHANGED if modifier else None)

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

    # Whether the system has the button or key down, read from the session's input state rather than from what this
    # device sent.
    def system_holds(self, held: MouseButton | Key | str) -> bool:
        if isinstance(held, MouseButton):
            return self._graphics.button_down(BUTTON_EVENTS[held][3])

        code, modifier = _code(held)
        return bool(self._graphics.modifier_flags() & modifier) if modifier else self._graphics.key_down(code)

    # Posts a mouse event with the held modifiers and waits a moment for the system to route it.
    def _post_mouse(self, kind: int, point: Point, number: int, click_count: int) -> None:
        self._graphics.post_mouse(kind, point, number, click_count, self._flags())
        self._clock.sleep(EVENT_GAP_SECONDS)

    # Posts a key event with the held modifiers and waits a moment for the system to route it.
    def _post_key(self, code: int, down: bool, kind: int | None = None, text: str = "") -> None:
        self._graphics.post_key(code, down, self._flags(), kind, text)
        self._clock.sleep(EVENT_GAP_SECONDS)

    # Where this device last moved the pointer, or where the system has it before the first move.
    def _where(self) -> Point:
        return self._pointer if self._pointer is not None else self._graphics.pointer()

    # The flags of the modifier keys held down.
    def _flags(self) -> int:
        flags = 0

        for key in self._held_modifiers:
            flags |= KEY_CODES[key][1]

        return flags


# The key code of the key and its modifier flag, 0 for a key that is no modifier.
def _code(key: Key | str) -> tuple[int, int]:
    if isinstance(key, Key):
        return KEY_CODES[key]

    if key not in CHARACTER_CODES:
        raise DriverError(f"no key types {key!r} without Shift on the runner's keyboard layout")

    return CHARACTER_CODES[key], 0
