from abc import ABC, abstractmethod

from driver.key import Key
from driver.mouse_button import MouseButton
from driver.point import Point


# Sends real input through the system's own input path, as a user's mouse and keyboard would, to whichever window the
# system routes it to. A driver implements it for each way in which its system takes input.
class InputDevice(ABC):
    # What lies at the point according to the system, in words, for the evidence of a failed case. Empty on a system
    # whose driver does not ask.
    def describe_place(self, point: Point) -> str:
        return ""

    # Moves the pointer to the point.
    @abstractmethod
    def move_pointer(self, point: Point) -> None:
        pass

    # Clicks the button count times in a row where the pointer is, so that the system reports a double-click for 2.
    @abstractmethod
    def click(self, button: MouseButton, count: int) -> None:
        pass

    # Presses the button where the pointer is and holds it.
    @abstractmethod
    def press_button(self, button: MouseButton) -> None:
        pass

    # Releases the held button where the pointer is.
    @abstractmethod
    def release_button(self, button: MouseButton) -> None:
        pass

    # Turns the wheel where the pointer is by the notches toward the user, which scrolls down.
    @abstractmethod
    def turn_wheel(self, notches: int) -> None:
        pass

    # Presses the key, a Key or one character, and holds it.
    @abstractmethod
    def press_key(self, key: Key | str) -> None:
        pass

    # Releases the held key, a Key or one character.
    @abstractmethod
    def release_key(self, key: Key | str) -> None:
        pass

    # Types the text as the system's text input, whatever keys the keyboard layout needs for it.
    @abstractmethod
    def type_text(self, text: str) -> None:
        pass
