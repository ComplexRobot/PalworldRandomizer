from driver.driver_error import DriverError
from driver.input_device import InputDevice
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point


# Notes each input it is sent in the events. Fails a press of failing_key and a release of failing_release.
class FakeInputDevice(InputDevice):
    # Notes in the events.
    def __init__(self, events: list[str]) -> None:
        self._events = events
        self.failing_key: Key | str | None = None
        self.failing_release: Key | str | None = None

    # Notes the move.
    def move_pointer(self, point: Point) -> None:
        self._events.append(f"move {point.left:g},{point.top:g}")

    # Notes the click.
    def click(self, button: MouseButton, count: int) -> None:
        self._events.append(f"click {button.value} {count}")

    # Notes the press.
    def press_button(self, button: MouseButton) -> None:
        self._events.append(f"press {button.value}")

    # Notes the release.
    def release_button(self, button: MouseButton) -> None:
        self._events.append(f"release {button.value}")

    # Notes the turn of the wheel.
    def turn_wheel(self, notches: int) -> None:
        self._events.append(f"turn wheel {notches}")

    # Notes the press, or fails for failing_key.
    def press_key(self, key: Key | str) -> None:
        if key == self.failing_key:
            raise DriverError(f"the system took no press of {_name(key)}")

        self._events.append(f"press {_name(key)}")

    # Notes the release, or fails for failing_release once.
    def release_key(self, key: Key | str) -> None:
        if key == self.failing_release:
            self.failing_release = None
            raise DriverError(f"the system took no release of {_name(key)}")

        self._events.append(f"release {_name(key)}")

    # Notes the text.
    def type_text(self, text: str) -> None:
        self._events.append(f"type {text}")


# The name of the key in the events.
def _name(key: Key | str) -> str:
    return key.value if isinstance(key, Key) else key
