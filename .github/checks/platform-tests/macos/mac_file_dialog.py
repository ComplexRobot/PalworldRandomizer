from functools import partial
from pathlib import Path

from cases.geometry import contains
from desktop.file_dialog import FileDialog, place_of
from desktop.limits import WAIT_SECONDS
from driver.clock import Clock
from driver.control_reader import ControlReader
from driver.input_device import InputDevice
from driver.key import Key
from driver.point import Point
from driver.step_failure import StepFailure
from driver.synchronizer import wait_until
from macos.accessibility import Accessibility
from macos.accessibility_attributes import VALUE
from macos.accessibility_control_reader import AccessibilityControlReader
from macos.app_window import AppWindow
from macos.core_foundation import CoreFoundation
from macos.path_entry import enter_path
from macos.sheet_window import SheetWindow

# The seconds in which the dialog opens its box for a path and goes to the file of the path.
GO_SECONDS = 1

# The notches of one turn of the wheel, which moves the columns by less than the width of one, and the most turns until
# a file shows.
TURN_NOTCHES = 10
MOST_TURNS = 12


# The dialog of macOS, a sheet over the window of the app. It has no list with types of files. It shows each folder of
# the path in a column of its own, and the column of the last one can lie beside the dialog.
class MacFileDialog(FileDialog):
    # Finds the dialog as the sheet, whose controls the reader reads, looks for the files on the screen through the
    # accessibility calls, sends the input through the device and waits on the clock.
    def __init__(self, accessibility: Accessibility, sheet: SheetWindow, reader: ControlReader, device: InputDevice,
        clock: Clock) -> None:
        super().__init__(reader, device)
        self._accessibility = accessibility
        self._sheet = sheet
        self._device = device
        self._clock = clock

    # FileDialog: whether a sheet lies over the window.
    def is_open(self) -> bool:
        try:
            with self._sheet.element():
                return True
        except StepFailure:
            return False

    # FileDialog: opens the box for a path with its shortcut, types the path, goes there and takes the file.
    def choose(self, path: Path) -> None:
        enter_path(path, self.actions.press_keys, self.actions.type_text, partial(self._clock.sleep, GO_SECONDS))

    # FileDialog: scrolls the columns until the file shows. Fails with its place after MOST_TURNS.
    def show_file(self, name: str) -> Point:
        step = f"look for {name!r} in the dialog"

        for _ in range(MOST_TURNS):
            middle, place, shows = wait_until(self._clock, step, "an answer of the dialog",
                lambda: self._look_for(name), lambda _: True, WAIT_SECONDS)

            if shows:
                return place

            self._turn_columns(middle)

        raise StepFailure(step, f"the file in the visible part of the list after {MOST_TURNS} turns of the wheel",
            f"the file at {place}")

    # The middle of the dialog, that of the file of the name, and whether a click at the second reaches the file. The
    # place alone does not tell when the columns are at rest, because the system changes the width of the names.
    def _look_for(self, name: str) -> tuple[Point, Point, bool]:
        dialog = self.read_controls()
        place = place_of(dialog, name)
        return dialog.bounds.center, place, contains(dialog.bounds, place) and self._shows(name, place)

    # Turns the wheel at the place with Shift held, which brings the columns to the right into view.
    def _turn_columns(self, place: Point) -> None:
        self._device.press_key(Key.SHIFT)

        try:
            self.actions.turn_wheel(place, TURN_NOTCHES)
        finally:
            self._device.release_key(Key.SHIFT)

    # Whether the system names the file at the place on the screen.
    def _shows(self, name: str, place: Point) -> bool:
        with (self._accessibility.element_at(place) as element,
            self._accessibility.attributes(element, (VALUE,)) as values):
            return values is not None and values[VALUE] == name


# The dialog over the window, both of which it reads through the accessibility calls and core. Sends the input through
# the device and waits on the clock.
def mac_file_dialog(accessibility: Accessibility, core: CoreFoundation, window: AppWindow, device: InputDevice,
    clock: Clock) -> MacFileDialog:
    sheet = SheetWindow(accessibility, window)
    return MacFileDialog(accessibility, sheet, AccessibilityControlReader(accessibility, core, sheet), device, clock)
