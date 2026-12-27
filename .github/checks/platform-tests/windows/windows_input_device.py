from typing import NamedTuple

from driver.clock import Clock
from driver.driver_error import DriverError
from driver.input_device import InputDevice
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from driver.repeated_event import RepeatedEvent
from driver.synchronizer import wait_until
from windows import win32
from windows.input_record import InputRecord

MOVE = 0x0001
ABSOLUTE = 0x8000
WHOLE_SCREEN = 0x4000
WHEEL = 0x0800
# The turn of the wheel by one notch toward the user.
WHEEL_NOTCH = -120
EXTENDED_KEY = 0x0001
KEY_UP = 0x0002
UNICODE = 0x0004
NORMALIZED_SPAN = 65536
POINTER_LIMIT_SECONDS = 2
# The seconds after which a move that has not brought the pointer to its place goes out again.
POINTER_REPEAT_SECONDS = 0.25
POLL_SECONDS = 0.01


# The flags of the events that press and release a button.
class _ButtonFlags(NamedTuple):
    pressed: int
    released: int


# The virtual key of a key, and whether its scan code is one of the extended ones.
class _KeyCode(NamedTuple):
    virtual_key: int
    is_extended: bool = False


BUTTON_FLAGS = {MouseButton.LEFT: _ButtonFlags(0x0002, 0x0004), MouseButton.MIDDLE: _ButtonFlags(0x0020, 0x0040),
    MouseButton.RIGHT: _ButtonFlags(0x0008, 0x0010)}
KEYS = {Key.CONTROL: _KeyCode(0x11), Key.SHIFT: _KeyCode(0x10), Key.ALT: _KeyCode(0x12),
    Key.COMMAND: _KeyCode(0x5B, is_extended=True), Key.TAB: _KeyCode(0x09),
    Key.F10: _KeyCode(0x79), Key.DOWN: _KeyCode(0x28, is_extended=True),
    Key.LEFT: _KeyCode(0x25, is_extended=True), Key.RIGHT: _KeyCode(0x27, is_extended=True),
    Key.ESCAPE: _KeyCode(0x1B), Key.ENTER: _KeyCode(0x0D)}


# Sends real input through SendInput, the system's input stream that a mouse and keyboard feed, so that it reaches
# whichever window the system routes it to. A point is in physical pixels. Command is the Windows key. Text goes in as
# Unicode characters, whatever the keyboard layout.
class WindowsInputDevice(InputDevice):
    # Waits for the pointer with the clock.
    def __init__(self, clock: Clock) -> None:
        self._clock = clock

    # Moves the pointer to the point, rounded to whole pixels, and waits until the system reports it there. Sends the
    # move again while the pointer is elsewhere, because Windows can lose one while it moves a window.
    def move_pointer(self, point: Point) -> None:
        target = (round(point.left), round(point.top))
        screen = win32.virtual_screen()
        record = InputRecord.mouse(MOVE | ABSOLUTE | WHOLE_SCREEN,
            _normalized(target[0] - screen.left, screen.width), _normalized(target[1] - screen.top, screen.height))
        move = RepeatedEvent(self._clock, lambda: win32.send_input([record]), POINTER_REPEAT_SECONDS)

        # Where the pointer is. Asks for the move again when that is not the target.
        def read_position() -> tuple[int, int]:
            position = win32.cursor_position()

            if position != target:
                move.send()

            return position

        move.send()
        wait_until(self._clock, "move the pointer", f"the pointer at {target}", read_position,
            lambda position: position == target, POINTER_LIMIT_SECONDS, pause_seconds=POLL_SECONDS)

    # Clicks the button count times in one SendInput call, so that the system counts them as one multiple click.
    def click(self, button: MouseButton, count: int) -> None:
        win32.send_input([InputRecord.mouse(flags) for _ in range(count) for flags in BUTTON_FLAGS[button]])

    # Presses the button.
    def press_button(self, button: MouseButton) -> None:
        win32.send_input([InputRecord.mouse(BUTTON_FLAGS[button].pressed)])

    # Releases the button.
    def release_button(self, button: MouseButton) -> None:
        win32.send_input([InputRecord.mouse(BUTTON_FLAGS[button].released)])

    # Turns the wheel by one notch after the other.
    def turn_wheel(self, notches: int) -> None:
        win32.send_input([InputRecord.mouse(WHEEL, turn=WHEEL_NOTCH) for _ in range(notches)])

    # Presses the key.
    def press_key(self, key: Key | str) -> None:
        win32.send_input([_key_record(key, 0)])

    # Releases the key.
    def release_key(self, key: Key | str) -> None:
        win32.send_input([_key_record(key, KEY_UP)])

    # Types each UTF-16 unit of the text as a Unicode key press and release, in one SendInput call.
    def type_text(self, text: str) -> None:
        encoded = text.encode("utf-16-le")
        units = [int.from_bytes(encoded[index:index + 2], "little") for index in range(0, len(encoded), 2)]
        win32.send_input([InputRecord.keyboard(0, unit, UNICODE | up) for unit in units for up in (0, KEY_UP)])


# The place on the normalized scale of 0 to 65535 that SendInput maps back to the pixel at the offset of the span.
def _normalized(offset: float, span: float) -> int:
    return int((offset * NORMALIZED_SPAN + span - 1) // span)


# The event of the key with the flags: a Key by its virtual key, a character by the key that types it without Shift.
def _key_record(key: Key | str, flags: int) -> InputRecord:
    if isinstance(key, Key):
        virtual_key, extended = KEYS[key]
    else:
        virtual_key, modifiers = win32.key_of_character(key)
        extended = False

        if modifiers:
            raise DriverError(f"the keyboard layout types {key!r} only with Shift, Control or Alt held")

    return InputRecord.keyboard(virtual_key, win32.scan_code(virtual_key), flags | (EXTENDED_KEY if extended else 0))
