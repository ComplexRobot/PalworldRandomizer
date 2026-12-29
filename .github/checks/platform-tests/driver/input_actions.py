from collections.abc import Iterator
from contextlib import ExitStack, contextmanager

from driver.clock import Clock
from driver.input_device import InputDevice
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point
from driver.step_failure import StepFailure
from driver.window_reader import WindowReader

type Held = MouseButton | Key | str


# The input a case sends, built on a driver's InputDevice. Sends keys and text only while the app window is in the
# foreground, and keeps track of every held button and key so that release_held can let go of them. Remembers the last
# press of the mouse, so that the evidence of a failed case tells where it went.
class InputActions:
    # Sends through the device, reads the foreground from the window reader and measures time with the clock.
    def __init__(self, device: InputDevice, window_reader: WindowReader, clock: Clock | None = None) -> None:
        self._device = device
        self._window_reader = window_reader
        self._clock = clock or Clock()
        self._held: list[Held] = []
        self._last_press = ""
        self._last_press_time = 0.0

    # Moves the pointer to the point and clicks the button count times in a row there.
    def click(self, point: Point, button: MouseButton = MouseButton.LEFT, count: int = 1) -> None:
        self._device.move_pointer(point)
        self._note_press(point, button)
        self._device.click(button, count)

    # Holds Control, moves the pointer to the point and clicks the left button once there.
    def control_click(self, point: Point) -> None:
        self.require_foreground(f"click with {Key.CONTROL.value} held")

        with self._holding(Key.CONTROL):
            self.click(point)

    # Moves the pointer to the point and presses the button there, holding it.
    def press(self, point: Point, button: MouseButton = MouseButton.LEFT) -> None:
        self._device.move_pointer(point)
        self._note_press(point, button)
        self._device.press_button(button)
        self._held.append(button)

    # Remembers the press of the button at the point, which follows, and what lies there right before it.
    def _note_press(self, point: Point, button: MouseButton) -> None:
        place = self._device.describe_place(point)
        self._last_press = f"{button.value} at {point.left:g},{point.top:g}" + (f" on {place}" if place else "")
        self._last_press_time = self._clock.now()

    # The last press of the mouse that the case sent, with what lay at its place and the seconds since then.
    def describe_last_press(self) -> str:
        if not self._last_press:
            return "None."

        return f"{self._clock.now() - self._last_press_time:.1f} seconds ago, {self._last_press}"

    # Moves the pointer to the point.
    def move(self, point: Point) -> None:
        self._device.move_pointer(point)

    # Releases the held button where the pointer is.
    def release(self, button: MouseButton = MouseButton.LEFT) -> None:
        self._release(button)

    # Moves the pointer to the point and turns the wheel there by the notches toward the user, which scrolls down.
    def turn_wheel(self, point: Point, notches: int) -> None:
        self._device.move_pointer(point)
        self._device.turn_wheel(notches)

    # Presses the keys in order and releases them in reverse order, also when a press fails.
    def press_keys(self, *keys: Key | str) -> None:
        self._check_keys("+", keys)

        with self._holding(*keys):
            pass

    # Presses and releases one key after the other, after a single check of the foreground, for a test that measures how
    # quickly the app answers.
    def press_in_turn(self, *keys: Key | str) -> None:
        self._check_keys(", ", keys)

        for key in keys:
            with self._holding(key):
                pass

    # Fails for a key given as text of more than one character, and fails the step unless the app window is in the
    # foreground. The step names the keys with the separator between them.
    def _check_keys(self, separator: str, keys: tuple[Key | str, ...]) -> None:
        for key in keys:
            if isinstance(key, str) and len(key) != 1:
                raise ValueError(f"A key given as text is one character, not {key!r}.")

        names = separator.join(key.value if isinstance(key, Key) else key for key in keys)
        self.require_foreground(f"press {names}")

    # Presses the keys in order, holds them for the time of the block and releases them in reverse order, also when a
    # press or the release of another one fails.
    @contextmanager
    def _holding(self, *keys: Key | str) -> Iterator[None]:
        with ExitStack() as releases:
            for key in keys:
                self._device.press_key(key)
                self._held.append(key)
                releases.callback(self._release, key)

            yield

    # Types the text.
    def type_text(self, text: str) -> None:
        self.require_foreground(f"type {text!r}")
        self._device.type_text(text)

    # The names of the buttons and keys still held.
    def describe_held(self) -> str:
        return ", ".join(held if isinstance(held, str) else held.value for held in self._held) or "None."

    # Releases every button and key still held, the last pressed first, also when the release of another one fails.
    def release_held(self) -> None:
        with ExitStack() as releases:
            for held in self._held:
                releases.callback(self._release, held)

    # Releases the held button or key and stops tracking it.
    def _release(self, held: Held) -> None:
        if isinstance(held, MouseButton):
            self._device.release_button(held)
        else:
            self._device.release_key(held)

        self._held.remove(held)

    # Fails the step unless the app window is in the foreground.
    def require_foreground(self, step: str) -> None:
        window = self._window_reader.read_window()

        if not window.foreground:
            raise StepFailure(step, "the app window in the foreground", f"{window}")
