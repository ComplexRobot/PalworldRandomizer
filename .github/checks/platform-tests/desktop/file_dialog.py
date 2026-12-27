from abc import abstractmethod
from pathlib import Path

from driver.control import Control
from driver.control_reader import ControlReader
from driver.input_actions import InputActions
from driver.input_device import InputDevice
from driver.key import Key
from driver.show_state import ShowState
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

    # Has the dialog, which has just opened, take the path as the chosen file. The path need not be in its folder.
    @abstractmethod
    def choose(self, path: Path) -> None:
        pass

    # Switches the dialog from the type of files with the name to all files.
    @abstractmethod
    def show_all_files(self, type_name: str) -> None:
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

    # Clicks the file of the name in the list of the dialog, which must show it, and presses Enter.
    def pick(self, name: str) -> None:
        file = next(control for control in self.read_controls().walk() if name in (control.name, control.value))
        self.actions.click(file.bounds.center)
        self.actions.press_keys(Key.ENTER)

    # Closes the dialog without a file.
    def cancel(self) -> None:
        self.actions.press_keys(Key.ESCAPE)
