from abc import abstractmethod
from pathlib import Path

from cases.geometry import contains
from driver.control import Control
from driver.control_reader import ControlReader
from driver.input_actions import InputActions
from driver.input_device import InputDevice
from driver.key import Key
from driver.point import Point
from driver.show_state import ShowState
from driver.step_failure import StepFailure
from driver.window_reader import WindowReader
from driver.window_state import WindowState


# The dialog of the system in which the user chooses a file for the app, as the system shows it over the app's window.
class FileDialog(WindowReader):
    # Finds the dialog through the reader, and sends the input through the device, which must also reach a window that
    # is not the app's own.
    def __init__(self, reader: ControlReader, device: InputDevice) -> None:
        self._reader = reader
        self.actions = InputActions(device, self)

    # Whether the app shows a dialog that belongs to its window.
    @abstractmethod
    def is_open(self) -> bool:
        pass

    # The windows among which is_open looks for the dialog, in words for the failure of a wait. Empty unless the system
    # overrides this.
    def describe_windows(self) -> str:
        return ""

    # The window that has the keys, whichever program it belongs to, in words for the failure of a wait. Empty unless
    # the system overrides this.
    def describe_key_window(self) -> str:
        return ""

    # Has the dialog, which has just opened, take the path as the chosen file. The path need not be in its folder.
    @abstractmethod
    def choose(self, path: Path) -> None:
        pass

    # WindowReader: the dialog, which has the keys when one of its controls does.
    def read_window(self) -> WindowState:
        controls = self.read_controls()
        has_keys = any(control.focused for control in controls.walk())
        return WindowState(controls.name, controls.bounds, True, has_keys, ShowState.NORMAL)

    # The controls of the dialog, which must be open.
    def read_controls(self) -> Control:
        return self._reader.read_controls()

    # The names and values of the controls of the dialog, among which are the names of the files that it lists. A list
    # of macOS can hold a name as the value of a text box.
    def names(self) -> set[str]:
        return {text for control in self.read_controls().walk() for text in (control.name, control.value)}

    # Clicks the file of the name, which the dialog must hold, in its list and presses Enter. Fails when the list does
    # not show the file.
    def pick(self, name: str) -> None:
        self.actions.click(self.show_file(name))
        self.actions.press_keys(Key.ENTER)

    # Brings the file of the name into the visible part of the list and returns its middle. Fails with its place when
    # the dialog does not show it.
    def show_file(self, name: str) -> Point:
        dialog = self.read_controls()
        place = place_of(dialog, name)

        if not contains(dialog.bounds, place):
            raise StepFailure(f"look for {name!r} in the dialog", f"the file within {dialog.bounds}", f"{place}")

        return place

    # Closes the dialog without a file.
    def cancel(self) -> None:
        self.actions.press_keys(Key.ESCAPE)


# The middle of the file of the name in the list of the dialog, which can lie beside the part that shows.
def place_of(dialog: Control, name: str) -> Point:
    return next(control for control in dialog.walk() if name in (control.name, control.value)).bounds.center
