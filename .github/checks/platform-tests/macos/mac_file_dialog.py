from pathlib import Path

from desktop.file_dialog import FileDialog
from driver.clock import Clock
from driver.input_device import InputDevice
from driver.key import Key
from driver.step_failure import StepFailure
from macos.accessibility import Accessibility
from macos.accessibility_control_reader import AccessibilityControlReader
from macos.app_window import AppWindow
from macos.core_foundation import CoreFoundation
from macos.running_owner import RunningOwner
from macos.sheet_window import SheetWindow

# The seconds in which the dialog opens its box for a path and goes to the file of the path.
GO_SECONDS = 1


# The dialog of macOS, a sheet over the window of the app. It has no list with types of files.
class MacFileDialog(FileDialog):
    # Finds the dialog over the window of the app's process, and waits on the clock.
    def __init__(self, app: RunningOwner, device: InputDevice, clock: Clock) -> None:
        core = CoreFoundation()
        accessibility = Accessibility(core, clock)
        self._sheet = SheetWindow(accessibility, AppWindow(accessibility, core, app))
        self._clock = clock
        super().__init__(AccessibilityControlReader(accessibility, core, self._sheet), device)

    # FileDialog: whether a sheet lies over the window.
    def is_open(self) -> bool:
        try:
            with self._sheet.element():
                return True
        except StepFailure:
            return False

    # FileDialog: opens the box for a path with its shortcut, types the path, goes there and takes the file.
    def choose(self, path: Path) -> None:
        self.actions.press_keys(Key.COMMAND, Key.SHIFT, "g")
        self._clock.sleep(GO_SECONDS)
        self.actions.type_text(str(path))
        self._clock.sleep(GO_SECONDS)
        self.actions.press_keys(Key.ENTER)
        self._clock.sleep(GO_SECONDS)
        self.actions.press_keys(Key.ENTER)

    # FileDialog: fails, because Setup has the switch.
    def show_all_files(self, type_name: str) -> None:
        raise StepFailure("switch the dialog to all files", f"a list with the type {type_name!r}", "a dialog of macOS")
