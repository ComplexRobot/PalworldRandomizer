from driver.clock import Clock
from driver.driver_error import DriverError
from driver.input_device import InputDevice
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from windows import win32
from windows.input_record import InputRecord

MOVE = 0x0001
ABSOLUTE = 0x8000
WHOLE_SCREEN = 0x4000
EXTENDED_KEY = 0x0001
KEY_UP = 0x0002
UNICODE = 0x0004
NORMALIZED_SPAN = 65536
POINTER_LIMIT_SECONDS = 2
POLL_SECONDS = 0.01
BUTTON_FLAGS = {MouseButton.LEFT: (0x0002, 0x0004), MouseButton.MIDDLE: (0x0020, 0x0040)}
KEYS = {Key.CONTROL: (0x11, False), Key.SHIFT: (0x10, False), Key.ALT: (0x12, False), Key.COMMAND: (0x5B, True),
    Key.TAB: (0x09, False), Key.LEFT: (0x25, True), Key.RIGHT: (0x27, True), Key.UP: (0x26, True),
    Key.DOWN: (0x28, True), Key.ENTER: (0x0D, False), Key.ESCAPE: (0x1B, False), Key.HOME: (0x24, True),
    Key.END: (0x23, True), Key.F6: (0x75, False), Key.F8: (0x77, False), Key.F10: (0x79, False)}


# Sends real input through SendInput, the system's input stream that a mouse and keyboard feed, so that it reaches
# whichever window the system routes it to. A point is in physical pixels. Command is the Windows key. Text goes in as
# Unicode characters, whatever the keyboard layout.
class WindowsInputDevice(InputDevice):
    # Waits for the pointer with the clock.
    def __init__(self, clock: Clock) -> None:
        self._clock = clock

    # Moves the pointer to the point, rounded to whole pixels, and waits until the system reports it there.
    def move_pointer(self, point: Point) -> None:
        target = (round(point.left), round(point.top))
        screen = win32.virtual_screen()
        win32.send_input([InputRecord.mouse(MOVE | ABSOLUTE | WHOLE_SCREEN,
            _normalized(target[0] - screen.left, screen.width), _normalized(target[1] - screen.top, screen.height))])
        deadline = self._clock.now() + POINTER_LIMIT_SECONDS

        while (position := win32.cursor_position()) != target:
            if self._clock.now() >= deadline:
                raise DriverError(f"the pointer is at {position}, not at {target}, {POINTER_LIMIT_SECONDS} seconds "
                    "after the move")

            self._clock.sleep(POLL_SECONDS)

    # Clicks the button count times in one SendInput call, so that the system counts them as one multiple click.
    def click(self, button: MouseButton, count: int) -> None:
        win32.send_input([InputRecord.mouse(flags) for _ in range(count) for flags in BUTTON_FLAGS[button]])

    # Presses the button.
    def press_button(self, button: MouseButton) -> None:
        win32.send_input([InputRecord.mouse(BUTTON_FLAGS[button][0])])

    # Releases the button.
    def release_button(self, button: MouseButton) -> None:
        win32.send_input([InputRecord.mouse(BUTTON_FLAGS[button][1])])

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
