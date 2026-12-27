from driver.input_device import InputDevice
from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point


# Passes all input on to another device. A subclass overrides the input that it acts on itself.
class PassingInputDevice(InputDevice):
    # Passes the input on to the device.
    def __init__(self, device: InputDevice) -> None:
        self._device = device

    # InputDevice: passes the move on.
    def move_pointer(self, point: Point) -> None:
        self._device.move_pointer(point)

    # InputDevice: passes the click on.
    def click(self, button: MouseButton, count: int) -> None:
        self._device.click(button, count)

    # InputDevice: passes the press on.
    def press_button(self, button: MouseButton) -> None:
        self._device.press_button(button)

    # InputDevice: passes the release on.
    def release_button(self, button: MouseButton) -> None:
        self._device.release_button(button)

    # InputDevice: passes the turn of the wheel on.
    def turn_wheel(self, notches: int) -> None:
        self._device.turn_wheel(notches)

    # InputDevice: passes the press on.
    def press_key(self, key: Key | str) -> None:
        self._device.press_key(key)

    # InputDevice: passes the release on.
    def release_key(self, key: Key | str) -> None:
        self._device.release_key(key)

    # InputDevice: passes the text on.
    def type_text(self, text: str) -> None:
        self._device.type_text(text)
